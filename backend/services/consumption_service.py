from decimal import Decimal
from backend.schemas import Result
from .data_loader import directory
from .tariff_service import Bill, money

CATALOG = [
    ("ثلاجة", 150, "تبريد"),
    ("فريزر", 180, "تبريد"),
    ("مكيف", 1500, "تكييف"),
    ("مدفأة كهربائية", 2000, "تدفئة"),
    ("سخان مياه", 2000, "تسخين المياه"),
    ("غسالة", 500),
    ("نشافة", 2500),
    ("غسالة صحون", 1500, "مطبخ"),
    ("تلفاز", 100),
    ("كمبيوتر مكتبي", 250),
    ("لابتوب", 60),
    ("ميكروويف", 1200, "مطبخ"),
    ("فرن كهربائي", 2200, "مطبخ"),
    ("غلاية", 1800, "مطبخ"),
    ("مكواة", 1500),
    ("مروحة", 60),
    ("إضاءة LED", 10, "إنارة"),
    ("مضخة مياه", 750),
    ("راوتر", 12),
    ("شاحن هاتف", 10),
    ("جهاز آخر", 100),
]


def appliances(q):
    groups, candidates = {}, []
    for d in q.devices:
        if not d.enabled:
            continue
        if d.days > q.period_days:
            raise ValueError("أيام تشغيل الجهاز تتجاوز مدة الفاتورة")
        per_hour = d.power * d.quantity * d.days * d.duty / 100000
        groups[d.category] = groups.get(d.category, 0) + per_hour * d.hours
        if per_hour and d.hours and d.category != "تبريد":
            hours = min(d.hours, Decimal(1))
            candidates.append((per_hour * hours, d.name, hours))
    if not groups:
        raise ValueError("أضف جهازًا مفعّلًا واحدًا على الأقل")
    return groups, candidates


def consumption(q):
    groups, candidates, projection, version = {}, [], {}, None
    if q.mode == "devices":
        groups, candidates = appliances(q)
        value = sum(groups.values())
    elif q.mode == "ml":
        from ml.predict import predict

        value, version = predict(q)
    elif q.mode == "readings":
        if q.current is None or q.previous is None or q.current < q.previous:
            raise ValueError("أدخل القراءتين بحيث لا تقل القراءة الحالية عن السابقة")
        value = q.current - q.previous
    else:
        if q.kwh is None:
            raise ValueError("أدخل استهلاك الكهرباء بالكيلوواط ساعة")
        value = q.kwh
        if q.mode == "month":
            if not q.elapsed or q.elapsed > q.period_days:
                raise ValueError("أدخل عدد الأيام المنقضية ضمن فترة الفاتورة")
            daily = value / q.elapsed
            value = value * q.period_days / q.elapsed
            projection.update(current=q.kwh, daily=daily, remaining=value - q.kwh)
    return value, groups, candidates, projection, version


def calculate(q):
    place = directory.places.get(q.location_id)
    if q.location_id and not place:
        raise ValueError("يرجى اختيار المدينة أو القرية من القائمة")
    value, groups, candidates, projection, version = consumption(q)
    bill = Bill(q, place)
    grid, household, solar, credit = value, value, {}, Decimal(0)
    if q.solar:
        s = q.solar
        if s.generated is not None and s.used + (s.exported or 0) > s.generated:
            raise ValueError("مجموع الطاقة الذاتية والمصدّرة يتجاوز الإنتاج")
        if q.mode in ("readings", "month", "ml") or (
            q.grid_input and q.mode == "direct"
        ):
            household += s.used
        else:
            grid -= s.used
        if grid < 0 or (s.imported is not None and s.imported != grid):
            raise ValueError("راجع الاستهلاك الشمسي وكمية الطاقة المستوردة من الشبكة")
        if s.agreement_price is not None:
            if s.exported is None:
                raise ValueError("أدخل الكمية المصدّرة لاتفاق التعويض")
            credit = s.exported * s.agreement_price
            solar["credit"] = money(credit)
        solar.update(saved_kwh=s.used, savings=bill.difference(household, grid))
    if projection:
        projection["remaining_cost"] = bill.difference(grid, q.kwh)
    tips = []
    for saving, name, hours in sorted(candidates, reverse=True):
        if grid:
            tips.append(
                dict(
                    name=name,
                    hours=hours,
                    kwh=min(saving, grid),
                    amount=bill.difference(grid, max(0, grid - saving)),
                )
            )
    if q.demo and q.mode == "ml":
        bill.notices.insert(0, "وضع تجريبي باستخدام بيانات محاكاة")
    return Result(
        kwh=grid,
        household_kwh=household,
        groups=groups,
        tips=tips,
        solar=solar,
        projection=projection,
        model_version=version,
        location=place,
        **bill.calculate(grid, credit),
    )
