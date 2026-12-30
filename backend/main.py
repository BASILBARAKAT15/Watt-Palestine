from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from swagger_ui_bundle import swagger_ui_path

from backend import database as db
from backend.config import WEB
from backend.schemas import Request, Result, Record
from backend.services.data_loader import directory, normalize
from backend.services.consumption_service import CATALOG, calculate
from ml.predict import status


@asynccontextmanager
async def lifespan(app):
    db.init()
    yield


app = FastAPI(title="واط فلسطين", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
app.mount("/ui", StaticFiles(directory=WEB))
app.mount("/swagger", StaticFiles(directory=swagger_ui_path))


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB / "index.html")


@app.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Watt API",
        swagger_js_url="/swagger/swagger-ui-bundle.js",
        swagger_css_url="/swagger/swagger-ui.css",
        swagger_favicon_url="/ui/assets/logo.svg",
        swagger_ui_parameters={"validatorUrl": None},
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    key = str(exc.errors()[0]["loc"][-1])
    message = {
        "hours": "لا يمكن أن تتجاوز ساعات التشغيل 24 ساعة يوميًا",
        "price": "يرجى إدخال سعر الكهرباء الصحيح",
        "vat": "أدخل نسبة ضريبة بين صفر و100",
        "period_days": "مدة الفاتورة من 28 إلى 31 يومًا",
        "elapsed": "تحقق من عدد الأيام المنقضية",
        "kwh": "أدخل استهلاكًا صحيحًا غير سالب",
        "power": "أدخل قدرة موجبة بالواط",
        "quantity": "أدخل عددًا صحيحًا موجبًا",
        "days": "تحقق من عدد أيام التشغيل",
        "duty": "أدخل نسبة تشغيل بين صفر و100",
        "year": "أدخل سنة بين 1900 و2200",
    }
    return JSONResponse(
        {"field": key, "detail": message.get(key, "تحقق من الحقول والقيم المطلوبة")},
        422,
    )


@app.exception_handler(ValueError)
async def error(request, exc):
    return JSONResponse({"detail": str(exc)}, 422)


@app.get("/api/health")
def health():
    return dict(ok=True, locations=len(directory.places), warnings=directory.errors)


@app.get("/api/governorates")
def governorates() -> list[str]:
    return list(dict.fromkeys(p["governorate"] for p in directory.places.values()))


@app.get("/api/localities")
def localities(governorate: str = "", q: str = "") -> list[dict]:
    if governorate and governorate not in governorates():
        raise HTTPException(422, "يرجى اختيار المحافظة")
    return [
        p
        for p in directory.places.values()
        if (not governorate or p["governorate"] == governorate)
        and normalize(q) in normalize(p["name"] + " " + p["english"] + " " + p["id"])
    ]


@app.get("/api/tariffs")
def rates() -> list[dict]:
    return [
        {**rate, **directory.refs.get(rate["tariff_id"], {})}
        for rate in directory.rates
    ]


@app.get("/api/tariffs/{location_id}")
def reference(location_id: str, meter: str = "prepaid") -> dict:
    p = directory.places.get(location_id)
    if not p:
        raise HTTPException(404, "الموقع غير موجود")
    return {"code": p["code"], "reference": directory.ref(p, meter)}


@app.get("/api/appliances")
def devices() -> list[dict]:
    return [
        dict(name=d[0], power=d[1], category=d[2] if len(d) > 2 else "أخرى")
        for d in CATALOG
    ]


@app.post("/api/calculate")
@app.post("/api/predict")
def predict(q: Request) -> Result:
    return calculate(q)


@app.post("/api/predict-month")
def month(q: Request) -> Result:
    return calculate(q.model_copy(update={"mode": "month"}))


@app.post("/api/appliance-consumption")
def appliance(q: Request) -> Result:
    return calculate(q.model_copy(update={"mode": "devices"}))


@app.post("/api/recommendations")
def recommendations(q: Request) -> list[dict]:
    return appliance(q).tips


@app.get("/api/model/status")
@app.get("/api/model/metrics")
def model(demo: bool = False) -> dict:
    return status(demo)


@app.get("/api/history")
def history() -> list[Record]:
    return db.history()


@app.get("/api/history/{key}")
def get_record(key: int) -> Record:
    return db.history(key)


@app.post("/api/history", status_code=201)
def save(q: Request) -> Record:
    return db.save(q)


@app.put("/api/history/{key}")
def update(key: int, q: Request) -> Record:
    return db.save(q, key)


@app.delete("/api/history/{key}")
def delete(key: int) -> dict:
    return db.delete(key)


@app.get("/api/export/csv")
def csv():
    return Response(
        db.export(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=watt.csv"},
    )


@app.get("/api/export/excel")
def excel():
    return Response(
        db.export(True),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=watt.xlsx"},
    )
