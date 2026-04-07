"""Pydantic models for Pilot-related entities."""
from typing import Optional
from pydantic import BaseModel
from datetime import date, datetime


# ─── Pilot ────────────────────────────────────────────────────────────────────

class PilotBase(BaseModel):
    name: str
    license_no: str
    rank: str


class PilotCreate(PilotBase):
    pass


class PilotUpdate(BaseModel):
    name: Optional[str] = None
    license_no: Optional[str] = None
    rank: Optional[str] = None


class Pilot(PilotBase):
    pilot_id: int

    class Config:
        from_attributes = True


# ─── Flight History ────────────────────────────────────────────────────────────

class FlightHistoryBase(BaseModel):
    flight_date: date
    flight_hours: int
    pilot_id: int
    flight_id: int


class FlightHistoryCreate(FlightHistoryBase):
    pass


class FlightHistory(FlightHistoryBase):
    history_id: int

    class Config:
        from_attributes = True


# ─── Rest Records ──────────────────────────────────────────────────────────────

class RestRecordBase(BaseModel):
    rest_start: datetime
    rest_end: datetime
    pilot_id: int


class RestRecordCreate(RestRecordBase):
    pass


class RestRecord(RestRecordBase):
    rest_id: int

    class Config:
        from_attributes = True


# ─── Pilot Detail (with computed fields) ──────────────────────────────────────

class PilotDetail(Pilot):
    weekly_flight_hours: Optional[float] = None
    last_rest_hours: Optional[float] = None
    days_since_last_flight: Optional[int] = None
    current_risk_score: Optional[float] = None
    current_risk_level: Optional[str] = None
    flight_history: Optional[list] = None
    rest_records: Optional[list] = None
