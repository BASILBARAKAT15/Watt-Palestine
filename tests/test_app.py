from decimal import Decimal
from io import BytesIO
from openpyxl import Workbook, load_workbook
import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from backend.services.data_loader import Directory, directory, normalize
from backend.services.tariff_service import tier_cost
from backend.schemas import Tier


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "history.db")
    with TestClient(app) as c:
        yield c


def calc(client, **values):
    r = client.post("/api/calculate", json=values)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize(
    "name,expected",
    [("نابلس", "166.53"), ("أريحا", "151.71"), ("غزة", None), ("القدس", None)],
)
def test_reference(client, name, expected):
    place = next(
        p
        for p in directory.places.values()
        if (p["governorate"] if name == "القدس" else p["name"]) == name
    )
    r = calc(
        client, kwh=300, location_id=place["id"], tariff="reference", vat=0, fees=0
    )
    assert r["energy"] == r["total"] == expected
    assert r["kwh"] == "300"
    if not expected:
        assert r["notices"]


@pytest.mark.parametrize(
    "args,energy,tax,total",
    [
        (dict(price=".60"), "180.00", None, None),
        (dict(price=".60", fees=0), "180.00", None, None),
        (dict(price=".60", vat=0), "180.00", "0.00", None),
        (dict(price=".60", vat=0, fees=0), "180.00", "0.00", "180.00"),
        (dict(price="٦٠", unit="agorot", vat=10, fees=2), "180.00", "18.00", "200.00"),
        (
            dict(price=".60", vat=20, fees=2, inclusive=True),
            "180.00",
            "30.00",
            "182.00",
        ),
        (dict(price=".60", fees=2, inclusive=True), "180.00", None, "182.00"),
        (dict(price=".60", meter="postpaid"), None, None, None),
        (dict(location_id="11150920"), None, None, None),
    ],
)
def test_money(client, args, energy, tax, total):
    r = calc(client, kwh="٣٠٠", **args)
    assert (r["energy"], r["tax"], r["total"]) == (energy, tax, total)


heater = dict(name="مدفأة", power=1000, quantity=1, hours=2, days=30)
tiers = [dict(start=0, end=100, price=0.5), dict(start=100, end=None, price=1)]


def test_device(client):
    args = dict(devices=[heater, dict(heater, enabled=False)])
    assert client.post("/api/appliance-consumption", json=args).json()["kwh"] == "60"
    args["devices"][0] = dict(heater, power=2000)
    r = client.post("/api/recommendations", json=dict(**args, price="0.5551")).json()
    assert r[0]["amount"] == "33.31"
    r = calc(
        client, mode="devices", meter="postpaid", tariff="tiers", tiers=tiers, **args
    )
    assert r["tips"][0]["amount"] == "40.00"
    assert calc(client, mode="devices", devices=[dict(heater, duty=50)])["kwh"] == "30"


@pytest.mark.parametrize("days", [28, 29, 30, 31])
def test_projection(client, days):
    r = client.post(
        "/api/predict-month",
        json=dict(kwh=150, elapsed=15, period_days=days, price=0.5),
    ).json()
    assert Decimal(r["kwh"]) == days * 10
    assert Decimal(r["projection"]["remaining_cost"]) == (days - 15) * 5


def test_solar_and_meter(client):
    r = calc(client, previous=1500, current=1800, mode="readings", solar={"used": 100})
    assert r["kwh"] == "300" and r["household_kwh"] == "400"
    r = calc(
        client,
        kwh=300,
        price=0.5,
        vat=0,
        fees=0,
        solar=dict(used=100, generated=150, exported=50, agreement_price=0.2),
    )
    assert (
        r["kwh"] == "200" and r["total"] == "90.00" and r["solar"]["savings"] == "50.00"
    )


@pytest.mark.parametrize(
    "values",
    [
        {},
        dict(kwh=-1),
        dict(mode="month", kwh=1, elapsed=0),
        dict(mode="month", kwh=1, elapsed=31),
        dict(kwh=5, period_days=27),
        dict(kwh=1, vat=101),
        dict(kwh=1, price=-1),
        dict(kwh=1, solar={"used": 2}),
        dict(kwh=10, solar={"used": 2, "generated": 1}),
        dict(kwh=1, location_id="invalid"),
        dict(mode="readings", current=2, previous=3),
        *[
            dict(mode="devices", devices=[dict(heater, **{key: value})])
            for key, value in [
                ("power", -1),
                ("quantity", -1),
                ("days", 31),
                ("hours", 25),
                ("duty", 101),
            ]
        ],
        *[
            dict(
                kwh=150,
                meter="postpaid",
                tariff="tiers",
                tiers=[tiers[0], dict(tiers[1], start=n)],
            )
            for n in [99, 101]
        ],
        dict(kwh=150, meter="postpaid", tariff="tiers", tiers=tiers[:1]),
    ],
)
def test_invalid(client, values):
    assert client.post("/api/predict", json=values).status_code == 422


def test_tiers():
    t = [Tier(**v) for v in tiers]
    assert [tier_cost(k, t) for k in [0, 100, 101]] == [0, 50, 51]


def test_directory(client):
    places = client.get("/api/localities").json()
    assert (
        len(places)
        == len(set(p["id"] for p in places))
        > len(set(p["name"] for p in places))
    )
    assert len(client.get("/api/governorates").json()) == 16
    assert normalize(" أَرِي حا") == normalize("اريحا")
    for query in ("نَابُلْس", "nabLu"):
        r = client.get("/api/localities", params=dict(governorate="نابلس", q=query))
        assert "11150920" in [p["id"] for p in r.json()]


def test_missing(tmp_path):
    f = tmp_path / "empty.xlsx"
    assert Directory(f).errors
    w = Workbook()
    w.active.title = "PS_Localities"
    w.active["B6"] = "bad"
    w.save(f)
    d = Directory(f)
    assert not d.places and len(d.errors) == 3


def test_insufficient(client, monkeypatch):
    monkeypatch.setattr(directory, "count", 0)
    assert not client.get("/api/model/status").json()["ready"]
    assert client.post("/api/predict", json={"mode": "ml"}).status_code == 422
    assert calc(client, kwh=0)["kwh"] == "0"


def test_history(client, monkeypatch):
    path = "/api/history"
    q = dict(kwh=300, location_id="11150920", tariff="reference")
    key = client.post(path, json=q).json()["id"]
    url = path + "/" + str(key)
    monkeypatch.setitem(directory.refs["GEN25"], "price_per_kwh_ils", 0.9)
    assert client.get(url).json()["result"]["energy"] == "166.53"
    assert client.put(url, json=dict(q, kwh=200)).json()["result"]["energy"] == "180.00"
    assert "نابلس" in client.get("/api/export/csv").text
    w = load_workbook(BytesIO(client.get("/api/export/excel").content))
    assert w.active["E2"].value == "نابلس"
    assert client.delete(url).status_code == 200
    assert client.get(url).status_code == 404
    assert client.get(path).json() == []


def test_resources(client):
    for p in [
        "/",
        "/docs",
        "/openapi.json",
        "/swagger/swagger-ui-bundle.js",
        "/ui/assets/fonts/Cairo.ttf",
        "/api/tariffs",
        "/api/health",
        "/api/appliances",
        "/api/model/metrics",
        "/api/tariffs/11150920",
    ]:
        assert client.get(p).status_code == 200, p
    for p in [
        "/Watt_Palestine.xlsx",
        "/data/history.sqlite3",
        "/ml/models/demo.joblib",
    ]:
        assert client.get(p).status_code == 404


def test_specific_rate():
    d = Directory()
    p = d.places["11150920"]
    common = dict(
        d.rates[0],
        verification_status="verified",
        governorate=p["governorate"],
        effective_from="2025-01-01",
        effective_until="2025-12-31",
    )
    d.rates = [common, dict(common, locality_id=p["id"], electricity_provider="test")]
    assert d.verified(p, "prepaid", "test", "2025-01-01", "2025-01-30") == d.rates[1]
    assert not d.verified(p, "prepaid", "test", "2025-12-25", "2026-01-25")
