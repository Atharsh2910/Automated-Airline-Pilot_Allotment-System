"""Flights API endpoints — CRUD + details."""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.database import get_supabase_admin
from app.models.allocation import FlightCreate

router = APIRouter(prefix="/flights", tags=["Flights"])


@router.get("/", response_model=List[dict])
def list_flights(
    search: Optional[str] = Query(None),
    route_id: Optional[int] = Query(None),
    aircraft_id: Optional[int] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    """List all flights with aircraft and route info."""
    db = get_supabase_admin()
    query = (
        db.from_("flights")
        .select("*, aircraft(*), routes(*)")
        .order("departure_time", desc=True)
    )
    if route_id:
        query = query.eq("route_id", route_id)
    if aircraft_id:
        query = query.eq("aircraft_id", aircraft_id)
    if search:
        query = query.ilike("flight_number", f"%{search}%")
    query = query.range(offset, offset + limit - 1)
    return query.execute().data or []


@router.get("/{flight_id}", response_model=dict)
def get_flight(flight_id: int):
    """Get full flight details including current allocations."""
    db = get_supabase_admin()

    flight_res = (
        db.from_("flights")
        .select("*, aircraft(*), routes(*)")
        .eq("flight_id", flight_id)
        .single()
        .execute()
    )
    if not flight_res.data:
        raise HTTPException(status_code=404, detail=f"Flight {flight_id} not found")

    flight = flight_res.data

    # Fetch current allocations for this flight
    alloc_res = (
        db.from_("allocations")
        .select("*, pilots(name, rank), users(name)")
        .eq("flight_id", flight_id)
        .execute()
    )
    flight["allocations"] = alloc_res.data or []

    return flight


@router.post("/", response_model=dict, status_code=201)
def create_flight(flight: FlightCreate):
    """Create a new flight."""
    db = get_supabase_admin()
    result = db.from_("flights").insert(flight.model_dump()).execute()
    if result.data:
        return result.data[0]
    raise HTTPException(status_code=500, detail="Failed to create flight")


@router.delete("/{flight_id}", status_code=204)
def delete_flight(flight_id: int):
    db = get_supabase_admin()
    db.from_("flights").delete().eq("flight_id", flight_id).execute()


@router.get("/routes/list", response_model=List[dict])
def list_routes():
    """List all routes."""
    db = get_supabase_admin()
    return db.from_("routes").select("*").order("source").execute().data or []


@router.get("/aircraft/list", response_model=List[dict])
def list_aircraft():
    """List all aircraft."""
    db = get_supabase_admin()
    return db.from_("aircraft").select("*").execute().data or []
