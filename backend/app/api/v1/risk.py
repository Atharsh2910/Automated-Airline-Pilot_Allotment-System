"""Risk Assessment API endpoints."""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.models.risk import RiskCalculationRequest, BatchRiskRequest
from app.services.risk_engine import calculate_pilot_risk, calculate_batch_risk, RISK_CATEGORIES
from app.database import get_supabase_admin

router = APIRouter(prefix="/risk", tags=["Risk Assessment"])


@router.post("/calculate", response_model=dict)
def calculate_risk(request: RiskCalculationRequest):
    """Calculate comprehensive risk score for a pilot."""
    try:
        result = calculate_pilot_risk(request.pilot_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Risk calculation failed: {str(e)}")


@router.post("/batch", response_model=List[dict])
def batch_risk(request: BatchRiskRequest):
    """Calculate risk scores for multiple pilots at once."""
    if len(request.pilot_ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 pilots per batch request")
    return calculate_batch_risk(request.pilot_ids)


@router.get("/thresholds", response_model=List[dict])
def get_thresholds():
    """Return current DGCA risk thresholds and categories."""
    return RISK_CATEGORIES


@router.get("/history/{pilot_id}", response_model=List[dict])
def get_risk_history(
    pilot_id: int,
    limit: int = Query(20, le=100),
):
    """Get historical risk scores for a pilot."""
    db = get_supabase_admin()
    result = (
        db.from_("risk_scores")
        .select("*")
        .eq("pilot_id", pilot_id)
        .order("calculated_at", desc=True)
        .limit(limit)
        .execute()
    )
    return result.data or []


@router.get("/all-latest", response_model=List[dict])
def get_all_latest_risk_scores():
    """Get the latest risk score for every pilot."""
    db = get_supabase_admin()
    pilots = db.from_("pilots").select("pilot_id, name, rank").execute().data or []

    results = []
    for pilot in pilots:
        rs_res = (
            db.from_("risk_scores")
            .select("*")
            .eq("pilot_id", pilot["pilot_id"])
            .order("calculated_at", desc=True)
            .limit(1)
            .execute()
        )
        score_data = rs_res.data[0] if rs_res.data else None
        results.append({
            **pilot,
            "risk_score": score_data.get("score") if score_data else None,
            "risk_level": score_data.get("level") if score_data else "NOT_CALCULATED",
            "calculated_at": score_data.get("calculated_at") if score_data else None,
        })

    return results


@router.get("/distribution", response_model=dict)
def get_risk_distribution():
    """Get distribution of risk levels across all pilots."""
    db = get_supabase_admin()
    pilots = db.from_("pilots").select("pilot_id").execute().data or []

    distribution = {"LOW": 0, "MODERATE": 0, "ELEVATED": 0, "HIGH": 0, "NOT_CALCULATED": 0}

    for pilot in pilots:
        rs = (
            db.from_("risk_scores")
            .select("level")
            .eq("pilot_id", pilot["pilot_id"])
            .order("calculated_at", desc=True)
            .limit(1)
            .execute()
            .data
        )
        level = rs[0]["level"] if rs else "NOT_CALCULATED"
        distribution[level] = distribution.get(level, 0) + 1

    return {
        "total_pilots": len(pilots),
        "distribution": distribution,
    }
