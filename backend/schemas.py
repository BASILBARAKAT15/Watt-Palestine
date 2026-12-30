from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Number = Annotated[Decimal, Field(ge=0, le=10**10, max_digits=22, decimal_places=10)]
Count = Annotated[int, Field(ge=0, le=100000)]
Text = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$")]


def digits(value):
    if isinstance(value, str):
        return value.translate(
            str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
        )
    if isinstance(value, list):
        return [digits(v) for v in value]
    if isinstance(value, dict):
        return {k: digits(v) for k, v in value.items()}
    return value


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )

    @model_validator(mode="before")
    @classmethod
    def translate(cls, data):
        return digits(data)


class Device(Strict):
    name: Text
    category: Literal[
        "تدفئة", "تكييف", "إنارة", "تبريد", "تسخين المياه", "مطبخ", "أخرى"
    ] = "أخرى"
    power: Number = Field(gt=0)
    quantity: Count = Field(default=1, gt=0)
    hours: Decimal = Field(ge=0, le=24, decimal_places=10)
    days: int = Field(ge=1, le=31)
    duty: Decimal = Field(default=Decimal(100), ge=0, le=100, decimal_places=10)
    enabled: bool = True


class Solar(Strict):
    capacity: Number | None = None
    generated: Number | None = None
    used: Number = Decimal(0)
    exported: Number | None = None
    imported: Number | None = None
    agreement_price: Number | None = None


class Tier(Strict):
    start: Number
    end: Number | None = None
    price: Number = Field(gt=0)


class Request(Strict):
    mode: Literal["direct", "readings", "month", "devices", "ml"] = "direct"
    location_id: Text | None = None
    year: int = Field(default_factory=lambda: date.today().year, ge=1900, le=2200)
    month: int = Field(default_factory=lambda: date.today().month, ge=1, le=12)
    period_days: int = Field(default=30, ge=28, le=31)
    meter: Literal["prepaid", "postpaid", "other"] = "prepaid"
    provider: Text | None = None
    tariff: Literal["manual", "reference", "verified", "tiers"] = "manual"
    price: Number | None = Field(default=None, gt=0)
    unit: Literal["ILS", "agorot"] = "ILS"
    vat: Number | None = Field(default=None, le=100)
    inclusive: bool = False
    fees: Number | None = None
    tiers: list[Tier] = Field(default_factory=list, max_length=50)
    kwh: Number | None = None
    previous: Number | None = None
    current: Number | None = None
    elapsed: int | None = Field(default=None, ge=1, le=31)
    devices: list[Device] = Field(default_factory=list, max_length=100)
    solar: Solar | None = None
    grid_input: bool = False
    area_m2: Number | None = Field(default=None, gt=0)
    rooms: Count | None = None
    household_size: Count | None = None
    ac_units: Count | None = None
    appliances: Count | None = None
    home_type: Text | None = None
    heating_type: Text | None = None
    water_heater: bool | None = None
    solar_panels: bool | None = None
    demo: bool = False


class Result(BaseModel):
    kwh: Decimal
    household_kwh: Decimal
    energy: str | None
    total: str | None
    tax: str | None
    fees: str | None
    price: Decimal | None
    tariff: dict
    location: dict | None
    projection: dict
    groups: dict
    tips: list[dict]
    solar: dict
    notices: list[str]
    model_version: str | None


class Record(BaseModel):
    id: int
    saved: str
    inputs: dict
    result: Result
