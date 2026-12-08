from datetime import date as Date, datetime, timedelta, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .economics import DEFAULT_SCENARIO, MAX_SCENARIO

Short = Annotated[str, Field(min_length=1, max_length=100)]
ReportId = Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]
PlannerQuestion = Annotated[str, Field(min_length=1, max_length=500)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class PastSale(Input):
    candidate_id: Short
    cuisine: Short
    units_sold: int = Field(ge=0, le=100000)
    service_hours: float = Field(gt=0, le=24)
    date: Date
    consented: Literal[True]


class Profile(Input):
    cuisine: Short
    menu: str = Field(default="", max_length=500)
    price_band: str = Field(default="", max_length=100)
    vehicle: str = Field(default="", max_length=100)
    permit_borough: str = Field(default="Unknown", max_length=100)
    permit_category: str = Field(default="Unknown", max_length=100)
    service_hours: str = Field(default="", max_length=100)


class SalesScenario(Input):
    average_ticket_usd: float = Field(default=DEFAULT_SCENARIO["average_ticket_usd"],ge=0,le=MAX_SCENARIO["average_ticket_usd"],strict=True)
    capture_percent: float = Field(default=DEFAULT_SCENARIO["capture_percent"],ge=0,le=MAX_SCENARIO["capture_percent"],strict=True)
    max_orders_per_hour: float = Field(default=DEFAULT_SCENARIO["max_orders_per_hour"],ge=0,le=MAX_SCENARIO["max_orders_per_hour"],strict=True)


class Shift(Profile):
    sales_scenario: SalesScenario | None = None
    area: Short
    radius_m: int = Field(default=1000, ge=100, le=3000)
    date: Date
    start_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    timezone: Literal["America/New_York"] = "America/New_York"
    latitude: float | None = Field(default=None, ge=40.49, le=40.92)
    longitude: float | None = Field(default=None, ge=-74.26, le=-73.70)
    past_sales: list[PastSale] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def pair_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Supply both coordinates")
        return self


class Finding(Input):
    code: str = Field(default="", max_length=40)
    text: str = Field(default="", max_length=1200)
    confirmed: bool = Field(default=False, strict=True)
    answers: dict[Short, Annotated[str, Field(max_length=200)]] = Field(default_factory=dict, max_length=12)
    date: Date | None = None
    upload_id: Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")] | None = None

    @model_validator(mode="after")
    def require_finding(self):
        if not (self.code or self.text):
            raise ValueError("Enter a violation code or finding text")
        return self


class Question(Input):
    question: PlannerQuestion


class ShiftComparison(Input):
    first_report_id: ReportId
    second_report_id: ReportId
    question: PlannerQuestion | None = None

    @model_validator(mode="after")
    def distinct_reports(self):
        if self.first_report_id == self.second_report_id:
            raise ValueError("Select two different shift reports")
        return self


class ChecklistChange(Input):
    completed: bool = Field(strict=True)


class Upload(Input):
    consent: Literal[True]
    content_type: Literal["image/png", "image/jpeg", "application/x-scout-fixture"]
    size_bytes: int = Field(ge=1, le=5_000_000)

    @field_validator("consent", mode="before")
    @classmethod
    def consent_is_explicit(cls, value):
        if value is not True:
            raise ValueError("Explicit upload consent required")
        return value


class Observation(Input):
    candidate_id: Short
    count: int = Field(ge=0, le=200, strict=True)
    observed_at: datetime
    expires_at: datetime

    @model_validator(mode="after")
    def short_lived(self):
        if self.observed_at.tzinfo is None or self.expires_at.tzinfo is None:
            raise ValueError("Observation requires a timezone offset")
        now = datetime.now(timezone.utc)
        if not self.observed_at <= now < self.expires_at <= self.observed_at + timedelta(hours=6):
            raise ValueError("Use a past observation with a future expiry within six hours of observation")
        return self
