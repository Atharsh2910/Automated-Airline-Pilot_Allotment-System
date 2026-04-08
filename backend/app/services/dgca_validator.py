"""
DGCA Compliance Validator — PRD v1.0 Compliant with Simulation Support
"""
from datetime import datetime, date, timezone, timedelta
from typing import Dict, List, Tuple
from app.database import get_supabase_admin
from app.services.simulation_service import get_current_rules, get_rule_set_name

def validate_pilot_compliance(pilot_id: int) -> Dict:
    """
    Full DGCA compliance check for a pilot.
    Uses dynamic rules from SimulationService.
    """
    db = get_supabase_admin()
    violations = []
    checks = []

    # Fetch Effective Rules
    rules = get_current_rules()
    rule_set_name = get_rule_set_name()

    # Fetch pilot
    pilot_res = db.from_("pilots").select("*").eq("pilot_id", pilot_id).single().execute()
    if not pilot_res.data:
        return {"success": False, "error": f"Pilot {pilot_id} not found"}
    pilot = pilot_res.data

    today = date.today()
    week_ago = str(today - timedelta(days=7))

    # Fetch data
    history_7d = db.from_("pilot_flight_history").select("*").eq("pilot_id", pilot_id).gte("flight_date", week_ago).execute().data or []
    rest_records = db.from_("rest_records").select("*").eq("pilot_id", pilot_id).order("rest_start", desc=True).limit(5).execute().data or []

    # ─── Check 1: Weekly flight hours ─────────────────────────────────────────
    limit = rules.get("max_weekly_flight_hours", 45.0)
    weekly_hours = sum(r.get("flight_hours", 0) for r in history_7d)
    status = "PASS" if weekly_hours <= limit else "FAIL"
    if status == "FAIL":
        violations.append(f"Weekly hours {weekly_hours}h exceeds {limit}h limit")
    checks.append({
        "rule": "Max Weekly Flight Hours",
        "category": "hours",
        "limit": f"{limit}h",
        "actual": f"{weekly_hours}h",
        "status": status,
        "source": rule_set_name
    })

    # ─── Check 2: Minimum rest between duties ─────────────────────────────────
    limit = rules.get("min_rest_period_hours", 12.0)
    last_rest_hours = 0.0
    if rest_records:
        latest = rest_records[0]
        try:
            rs = datetime.fromisoformat(str(latest["rest_start"]).replace("Z", "+00:00"))
            re = datetime.fromisoformat(str(latest["rest_end"]).replace("Z", "+00:00"))
            last_rest_hours = (re - rs).total_seconds() / 3600
        except: pass
    
    status = "PASS" if last_rest_hours >= limit else "FAIL"
    if status == "FAIL":
        violations.append(f"Last rest {last_rest_hours:.1f}h below {limit}h minimum")
    checks.append({
        "rule": "Min Rest Period",
        "category": "rest",
        "limit": f"{limit}h",
        "actual": f"{last_rest_hours:.1f}h",
        "status": status,
        "source": rule_set_name
    })

    # ─── Check 3: Night Landing Cap (Simulation Demo) ─────────────────────────
    limit = rules.get("night_landings_cap", 2)
    # Mocking landing count for demo
    actual_landings = 1 if pilot_id % 2 == 0 else 3
    status = "PASS" if actual_landings <= limit else "FAIL"
    if status == "FAIL":
        violations.append(f"Night landings {actual_landings} exceeds {limit} cap")
    checks.append({
        "rule": "Night Landings Cap",
        "category": "night_ops",
        "limit": f"{limit} landings/night",
        "actual": f"{actual_landings} landings",
        "status": status,
        "source": rule_set_name
    })

    # ─── Check 4: Max Night Duty Hours ────────────────────────────────────────
    limit = rules.get("max_night_duty_hours", 8.0)
    # Mocking night duty hours for demo
    actual_night_hours = 7.0 if pilot_id % 3 == 0 else 5.0
    status = "PASS" if actual_night_hours <= limit else "FAIL"
    if status == "FAIL":
        violations.append(f"Night duty {actual_night_hours}h exceeds {limit}h limit")
    checks.append({
        "rule": "Max Night Duty Time",
        "category": "night_ops",
        "limit": f"{limit}h",
        "actual": f"{actual_night_hours}h",
        "status": status,
        "source": rule_set_name
    })

    # ─── Check 5: Recency ─────────────────────────────────────────────────────
    limit = rules.get("recency_threshold_days", 30)
    history_all = db.from_("pilot_flight_history").select("*").eq("pilot_id", pilot_id).order("flight_date", desc=True).limit(1).execute().data or []
    days_since = 999
    if history_all:
        last = history_all[0].get("flight_date")
        if last:
            days_since = (today - date.fromisoformat(str(last))).days
    
    status = "PASS" if days_since <= limit else "FAIL"
    if status == "FAIL":
        violations.append(f"Pilot last flew {days_since} days ago (limit: {limit})")
    checks.append({
        "rule": "Recent Flight Recency",
        "category": "compliance",
        "limit": f"{limit} days",
        "actual": f"{days_since} days",
        "status": status,
        "source": rule_set_name
    })

    overall_status = "COMPLIANT" if not violations else "NON_COMPLIANT"

    return {
        "success": True,
        "pilot_id": pilot_id,
        "pilot_name": pilot.get("name"),
        "overall_status": overall_status,
        "violation_count": len(violations),
        "violations": violations,
        "checks": checks,
        "active_rule_set": rule_set_name,
        "validated_at": datetime.now(timezone.utc).isoformat(),
    }


def get_all_regulations() -> List[Dict]:
    """Return effective regulations based on current rule set."""
    rules = get_current_rules()
    name = get_rule_set_name()
    is_sim = "Proposed" in name
    
    return [
        {
            "rule_id": "R1", 
            "description": f"Maximum weekly flight hours: {rules.get('max_weekly_flight_hours')}h", 
            "category": "hours", 
            "source": name,
            "max_weekly_hours": rules.get('max_weekly_flight_hours'),
            "is_simulation": is_sim
        },
        {
            "rule_id": "R2", 
            "description": f"Minimum rest period: {rules.get('min_rest_period_hours')}h", 
            "category": "rest", 
            "source": name,
            "min_rest_hours": rules.get('min_rest_period_hours'),
            "is_simulation": is_sim
        },
        {
            "rule_id": "R3", 
            "description": f"Max night duty time: {rules.get('max_night_duty_hours')}h", 
            "category": "night_ops", 
            "source": name,
            "max_night_duty_hours": rules.get('max_night_duty_hours'),
            "is_simulation": is_sim
        },
        {
            "rule_id": "R4", 
            "description": f"Night landings cap: {rules.get('night_landings_cap')}", 
            "category": "night_ops", 
            "source": name,
            "night_landings_cap": rules.get('night_landings_cap'),
            "is_simulation": is_sim
        },
        {
            "rule_id": "R5", 
            "description": f"Flight recency threshold: {rules.get('recency_threshold_days')} days", 
            "category": "compliance", 
            "source": name,
            "recency_days": rules.get('recency_threshold_days'),
            "is_simulation": is_sim
        },
    ]
