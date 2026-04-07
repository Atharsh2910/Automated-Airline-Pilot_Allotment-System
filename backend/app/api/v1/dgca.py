"""DGCA Compliance API endpoints."""
from typing import List
from fastapi import APIRouter, HTTPException, Query
from app.services.dgca_validator import validate_pilot_compliance, get_all_regulations
from app.services.simulation_service import get_current_rules
from app.database import get_supabase_admin

router = APIRouter(prefix="/dgca", tags=["DGCA Compliance"])


@router.get("/regulations", response_model=List[dict])
def get_regulations():
    """Get all DGCA regulations based on current rule set."""
    return get_all_regulations()


@router.get("/limits", response_model=dict)
def get_limits():
    """Get current active numeric limits (Baseline or Simulated)."""
    return get_current_rules()


@router.get("/validate/{pilot_id}", response_model=dict)
def validate_pilot(pilot_id: int):
    """Full DGCA compliance check for a specific pilot."""
    result = validate_pilot_compliance(pilot_id)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return result


@router.get("/validate-all", response_model=List[dict])
def validate_all_pilots():
    """Run DGCA compliance check for all pilots. Returns summary per pilot."""
    db = get_supabase_admin()
    pilots = db.from_("pilots").select("pilot_id, name").execute().data or []

    results = []
    for pilot in pilots:
        try:
            result = validate_pilot_compliance(pilot["pilot_id"])
            results.append({
                "pilot_id": pilot["pilot_id"],
                "pilot_name": pilot["name"],
                "overall_status": result.get("overall_status"),
                "violation_count": result.get("violation_count", 0),
                "violations": result.get("violations", []),
            })
        except Exception as e:
            results.append({
                "pilot_id": pilot["pilot_id"],
                "pilot_name": pilot["name"],
                "overall_status": "ERROR",
                "violation_count": 0,
                "violations": [str(e)],
            })

    return results


@router.get("/rules", response_model=List[dict])
def get_db_rules():
    """Get all DGCA rules stored in the dgca_rules table."""
    db = get_supabase_admin()
    return db.from_("dgca_rules").select("*").execute().data or []
