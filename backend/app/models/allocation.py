"""Pydantic models for Allocation and related entities."""
from typing import Optional
from pydantic import BaseModel
from datetime import date


# ─── Route ────────────────────────────────────────────────────────────────────

class Route(BaseModel):
    route_id: int
    source: str
    destination: str
    distance: int

    class Config:
        from_attributes = True


# ─── Aircraft ─────────────────────────────────────────────────────────────────

class Aircraft(BaseModel):
    aircraft_id: int
    model: str
    capacity: int

    class Config:
        from_attributes = True


# ─── Flight ───────────────────────────────────────────────────────────────────

class FlightBase(BaseModel):
    flight_number: str
    departure_time: str
    arrival_time: str
    aircraft_id: int
    route_id: int


class FlightCreate(FlightBase):
    pass


class Flight(FlightBase):
    flight_id: int

    class Config:
        from_attributes = True


class FlightDetail(Flight):
    aircraft: Optional[Aircraft] = None
    route: Optional[Route] = None


# ─── Allocation ───────────────────────────────────────────────────────────────

class AllocationBase(BaseModel):
    allocation_date: date
    status: str
    pilot_id: int
    rule_id: int
    flight_id: int
    managed_by: int


class AllocationCreate(AllocationBase):
    pass


class AllocationUpdate(BaseModel):
    status: Optional[str] = None


class Allocation(AllocationBase):
    allocation_id: int

    class Config:
        from_attributes = True


class AllocationDetail(Allocation):
    pilot_name: Optional[str] = None
    flight_number: Optional[str] = None
    route_source: Optional[str] = None
    route_destination: Optional[str] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    rule_description: Optional[str] = None


# ─── Allocation Request ───────────────────────────────────────────────────────

class AllocationRequest(BaseModel):
    flight_id: int
    managed_by: int
    allocation_date: Optional[date] = None


class AllocationResponse(BaseModel):
    success: bool
    message: str
    recommendations: list
    total_eligible: int
