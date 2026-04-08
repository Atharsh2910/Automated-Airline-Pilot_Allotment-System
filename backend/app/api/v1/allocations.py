"""
Allocations API — Find Pilots, Human-in-the-Loop Approval, History
Human-in-the-Loop Flow:
  POST /find-pilots      → get ranked recommendations with AI justification
  POST /suggest          → create Pending allocation (awaiting human review)
  POST /approve/{id}     → supervisor approves → status = 'Confirmed' in DB
  POST /decline/{id}     → supervisor declines → status = 'Declined' in DB
  GET  /pending          → list all Pending suggestions for review
  GET  /history          → full allocation history
  PUT  /{id}/status      → manual status override
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Body
from datetime import date
from pydantic import BaseModel

from app.services.allocation_service import (
    find_eligible_pilots,
    suggest_pilot,
    approve_suggestion,
    decline_suggestion,
    get_allocation_history,
    get_pending_suggestions,
    create_allocation,
)
from app.database import get_supabase_admin

router = APIRouter(prefix="/allocations", tags=["Allocations"])


# ─── Request bodies ───────────────────────────────────────────────────────────

class SuggestRequest(BaseModel):
    pilot_id: int
    flight_id: int
    managed_by: int
    justification: str = ""
    rule_id: Optional[int] = None


class ApproveRequest(BaseModel):
    approved_by: int
    approval_notes: str = ""


class DeclineRequest(BaseModel):
    declined_by: int
    reason: str = ""


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/find-pilots", response_model=dict)
async def find_pilots_for_flight(
    flight_identifier: str = Query(..., description="Flight ID or Number to allocate pilots for"),
    recalculate: bool = Query(False, description="Force recalculate risk scores"),
    justify: bool = Query(True, description="Generate AI justification for each pilot"),
):
    """
    Find eligible pilots for a flight.

    Returns ranked recommendations with:
    - Risk score breakdown
    - DGCA compliance status
    - LangChain/Groq AI justification explaining WHY each pilot is recommended or not
    """
    result = find_eligible_pilots(
        flight_identifier,
        recalculate_risk=recalculate,
        generate_justifications=justify,
    )
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return result


@router.post("/suggest", response_model=dict, status_code=201)
async def suggest_allocation(body: SuggestRequest):
    """
    Human-in-the-Loop Step 1: Submit a pilot suggestion (status = Pending).
    The suggestion must be approved or declined by a supervisor before it becomes
    an official confirmed allocation.
    """
    result = suggest_pilot(
        pilot_id=body.pilot_id,
        flight_id=body.flight_id,
        managed_by=body.managed_by,
        justification=body.justification,
        rule_id=body.rule_id,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result


@router.post("/approve/{allocation_id}", response_model=dict)
async def approve_allocation(allocation_id: int, body: ApproveRequest):
    """
    Human-in-the-Loop Step 2A: Supervisor APPROVES a pending suggestion.
    Updates status to 'Confirmed' in the database.
    Pilot is now officially allocated to the flight.
    """
    result = approve_suggestion(
        allocation_id=allocation_id,
        approved_by=body.approved_by,
        approval_notes=body.approval_notes,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result


@router.post("/decline/{allocation_id}", response_model=dict)
async def decline_allocation(allocation_id: int, body: DeclineRequest):
    """
    Human-in-the-Loop Step 2B: Supervisor DECLINES a pending suggestion.
    Updates status to 'Declined' in the database.
    The rejection reason is logged.
    """
    result = decline_suggestion(
        allocation_id=allocation_id,
        declined_by=body.declined_by,
        reason=body.reason,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result


@router.get("/pending", response_model=list)
async def get_pending_allocations(
    managed_by: Optional[int] = Query(None, description="Filter by manager ID"),
):
    """
    Get all Pending allocation suggestions awaiting supervisor review.
    This is the human-in-the-loop review queue.
    """
    return get_pending_suggestions(managed_by)


@router.get("/history", response_model=dict)
async def allocation_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, le=100),
    status: Optional[str] = Query(None, description="Filter: Pending|Confirmed|Declined|Cancelled"),
    pilot_id: Optional[int] = Query(None),
):
    """Get paginated allocation history with full joined details."""
    return get_allocation_history(page, page_size, status, pilot_id)


@router.get("/{allocation_id}", response_model=dict)
async def get_allocation(allocation_id: int):
    """Get a specific allocation with full details."""
    db = get_supabase_admin()
    result = (
        db.from_("allocations")
        .select(
            "*, pilots(name, rank, license_no), "
            "flights(flight_number, departure_time, arrival_time, "
            "routes(source, destination), aircraft(model)), "
            "dgca_rules(description, category), "
            "users(name, role)"
        )
        .eq("allocation_id", allocation_id)
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail=f"Allocation {allocation_id} not found")
    return result.data


@router.put("/{allocation_id}/status", response_model=dict)
async def update_allocation_status(
    allocation_id: int,
    status: str = Query(..., description="New status: Confirmed|Cancelled|Pending|Declined"),
    managed_by: Optional[int] = Query(None),
):
    """Manual status override for an allocation."""
    allowed = ["Confirmed", "Cancelled", "Pending", "Declined"]
    if status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of {allowed}")

    db = get_supabase_admin()
    update_data: dict = {"status": status}
    if managed_by:
        update_data["managed_by"] = managed_by

    result = (
        db.from_("allocations")
        .update(update_data)
        .eq("allocation_id", allocation_id)
        .execute()
    )
    if result.data:
        return result.data[0]
    raise HTTPException(status_code=404, detail=f"Allocation {allocation_id} not found")


@router.post("/confirm-direct", response_model=dict, status_code=201)
async def confirm_direct(
    pilot_id: int = Query(...),
    flight_id: int = Query(...),
    managed_by: int = Query(...),
    rule_id: int = Query(1),
):
    """Direct confirmed allocation — bypasses human-in-the-loop."""
    result = create_allocation(
        pilot_id=pilot_id,
        flight_id=flight_id,
        managed_by=managed_by,
        allocation_date=date.today(),
        rule_id=rule_id,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return result


@router.get("/stats/summary", response_model=dict)
async def allocation_stats():
    """Allocation statistics for dashboard."""
    db = get_supabase_admin()
    all_allocs = db.from_("allocations").select("status, allocation_date").execute().data or []

    today_str = str(date.today())
    return {
        "total_allocations": len(all_allocs),
        "confirmed": sum(1 for a in all_allocs if a.get("status") == "Confirmed"),
        "pending": sum(1 for a in all_allocs if a.get("status") == "Pending"),
        "declined": sum(1 for a in all_allocs if a.get("status") == "Declined"),
        "cancelled": sum(1 for a in all_allocs if a.get("status") == "Cancelled"),
        "today_allocations": sum(1 for a in all_allocs if str(a.get("allocation_date", "")) == today_str),
    }
