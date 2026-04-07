"""Pilots API endpoints — full CRUD + details."""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.database import get_supabase_admin
from app.models.pilot import Pilot, PilotCreate, PilotUpdate, PilotDetail
from app.services.risk_engine import calculate_pilot_risk
from datetime import date, timedelta

router = APIRouter(prefix="/pilots", tags=["Pilots"])


@router.get("/", response_model=List[dict])
def list_pilots(
    rank: Optional[str] = Query(None, description="Filter by rank"),
    search: Optional[str] = Query(None, description="Search by name or license"),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    """List all pilots with optional filters. Includes latest risk score."""
    db = get_supabase_admin()

    query = db.from_("pilots").select(
        "*, risk_scores(score, level, calculated_at)"
    ).order("pilot_id")

    if rank:
        query = query.eq("rank", rank)
    if search:
        query = query.or_(f"name.ilike.%{search}%,license_no.ilike.%{search}%")

    query = query.range(offset, offset + limit - 1)
    result = query.execute()

    pilots = result.data or []

    # For each pilot, keep only the latest risk_scores entry
    for p in pilots:
        scores = p.get("risk_scores", [])
        if scores:
            # Sort by calculated_at descending
            scores = sorted(
                scores,
                key=lambda x: x.get("calculated_at") or "",
                reverse=True
            )
            p["latest_risk"] = scores[0]
        else:
            p["latest_risk"] = None
        # Remove raw array
        p.pop("risk_scores", None)

    return pilots


@router.get("/{pilot_id}", response_model=dict)
def get_pilot(pilot_id: int):
    """Get full pilot details including flight history, rest records, and risk trends."""
    db = get_supabase_admin()

    # Fetch pilot base data
    pilot_res = db.from_("pilots").select("*").eq("pilot_id", pilot_id).single().execute()
    if not pilot_res.data:
        raise HTTPException(status_code=404, detail=f"Pilot {pilot_id} not found")

    pilot = pilot_res.data

    # Fetch 30-day flight history
    cutoff = str(date.today() - timedelta(days=30))
    history = (
        db.from_("pilot_flight_history")
        .select("*, flights(flight_number, departure_time, arrival_time, routes(source, destination))")
        .eq("pilot_id", pilot_id)
        .gte("flight_date", cutoff)
        .order("flight_date", desc=True)
        .execute()
        .data or []
    )

    # Fetch rest records
    rest = (
        db.from_("rest_records")
        .select("*")
        .eq("pilot_id", pilot_id)
        .order("rest_start", desc=True)
        .limit(10)
        .execute()
        .data or []
    )

    # Fetch risk score history
    risk_history = (
        db.from_("risk_scores")
        .select("*")
        .eq("pilot_id", pilot_id)
        .order("calculated_at", desc=True)
        .limit(10)
        .execute()
        .data or []
    )

    # Fetch allocations
    allocations = (
        db.from_("allocations")
        .select("*, flights(flight_number, departure_time, routes(source, destination))")
        .eq("pilot_id", pilot_id)
        .order("allocation_date", desc=True)
        .limit(10)
        .execute()
        .data or []
    )

    # Compute weekly hours
    week_ago = str(date.today() - timedelta(days=7))
    weekly_hist_res = (
        db.from_("pilot_flight_history")
        .select("flight_hours")
        .eq("pilot_id", pilot_id)
        .gte("flight_date", week_ago)
        .execute()
    )
    weekly_hours = sum(r.get("flight_hours", 0) for r in (weekly_hist_res.data or []))

    pilot["flight_history"] = history
    pilot["rest_records"] = rest
    pilot["risk_history"] = risk_history
    pilot["allocations"] = allocations
    pilot["weekly_flight_hours"] = weekly_hours
    pilot["latest_risk"] = risk_history[0] if risk_history else None

    return pilot


@router.post("/", response_model=dict, status_code=201)
def create_pilot(pilot: PilotCreate):
    """Create a new pilot."""
    db = get_supabase_admin()
    result = db.from_("pilots").insert(pilot.model_dump()).execute()
    if result.data:
        return result.data[0]
    raise HTTPException(status_code=500, detail="Failed to create pilot")


@router.put("/{pilot_id}", response_model=dict)
def update_pilot(pilot_id: int, pilot: PilotUpdate):
    """Update pilot details."""
    db = get_supabase_admin()
    update_data = {k: v for k, v in pilot.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    result = db.from_("pilots").update(update_data).eq("pilot_id", pilot_id).execute()
    if result.data:
        return result.data[0]
    raise HTTPException(status_code=404, detail=f"Pilot {pilot_id} not found")


@router.delete("/{pilot_id}", status_code=204)
def delete_pilot(pilot_id: int):
    """Delete a pilot record."""
    db = get_supabase_admin()
    db.from_("pilots").delete().eq("pilot_id", pilot_id).execute()


@router.get("/{pilot_id}/history", response_model=List[dict])
def get_pilot_flight_history(
    pilot_id: int,
    days: int = Query(30, description="Number of days to look back"),
):
    """Get a pilot's flight history."""
    db = get_supabase_admin()
    cutoff = str(date.today() - timedelta(days=days))
    result = (
        db.from_("pilot_flight_history")
        .select("*, flights(flight_number, departure_time, arrival_time, routes(source, destination))")
        .eq("pilot_id", pilot_id)
        .gte("flight_date", cutoff)
        .order("flight_date", desc=True)
        .execute()
    )
    return result.data or []


@router.get("/{pilot_id}/rest-records", response_model=List[dict])
def get_pilot_rest_records(pilot_id: int):
    """Get a pilot's rest records."""
    db = get_supabase_admin()
    result = (
        db.from_("rest_records")
        .select("*")
        .eq("pilot_id", pilot_id)
        .order("rest_start", desc=True)
        .limit(20)
        .execute()
    )
    return result.data or []
