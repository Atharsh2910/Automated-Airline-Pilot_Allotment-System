"""
Mock Regulatory API Service
Serves simulated DGCA-like regulation rules from mock_regulations.json
and provides simulation of how new rules affect pilot allocation eligibility.
"""
import json
import os
from typing import Dict, List, Optional
from datetime import datetime, date, timezone, timedelta
from app.database import get_supabase_admin

# Path to the mock regulations JSON
MOCK_REGULATIONS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "mock_regulations.json"
)


def load_mock_regulations() -> Dict:
    """Load mock regulations from JSON file."""
    with open(MOCK_REGULATIONS_PATH, "r") as f:
        return json.load(f)


def save_mock_regulations(data: Dict) -> None:
    """Save updated mock regulations back to JSON file."""
    with open(MOCK_REGULATIONS_PATH, "w") as f:
        json.dump(data, f, indent=2)


def get_mock_regulations() -> Dict:
    """Return all mock regulatory rules."""
    try:
        return load_mock_regulations()
    except FileNotFoundError:
        return {"error": "Mock regulations file not found"}


def update_mock_regulation(rule_id: str, new_value) -> Dict:
    """Update a single rule's proposed value."""
    data = load_mock_regulations()
    for rule in data["rules"]:
        if rule["id"] == rule_id:
            rule["proposed_value"] = new_value
            save_mock_regulations(data)
            return {"success": True, "updated_rule": rule}
    return {"success": False, "error": f"Rule {rule_id} not found"}


def simulate_regulations(custom_rules: Optional[Dict] = None) -> Dict:
    """
    Simulate the effect of applying mock regulations on all pilots.
    
    For each pilot:
    - Evaluate compliance under CURRENT regulations
    - Evaluate compliance under PROPOSED (mock) regulations
    - Identify which pilots become non-compliant under new rules
    
    Returns a detailed diff showing impact.
    """
    db = get_supabase_admin()
    mock_data = load_mock_regulations()

    # Allow overriding with custom rules from the request
    if custom_rules:
        rule_map = {r["id"]: r for r in mock_data["rules"]}
        for rid, val in custom_rules.items():
            if rid in rule_map:
                rule_map[rid]["proposed_value"] = val
        mock_data["rules"] = list(rule_map.values())

    # Build proposed limits dict
    proposed_limits = {}
    for rule in mock_data["rules"]:
        param = rule.get("parameter")
        if param:
            proposed_limits[param] = rule.get("proposed_value", rule.get("current_value"))

    # Fetch all pilots
    pilots = db.from_("pilots").select("*").execute().data or []
    today = date.today()
    week_ago = str(today - timedelta(days=7))

    results = []
    summary = {
        "newly_blocked": 0,
        "newly_eligible": 0,
        "unchanged_eligible": 0,
        "unchanged_blocked": 0,
    }

    for pilot in pilots:
        pilot_id = pilot["pilot_id"]

        # Fetch flight history
        hist = (
            db.from_("pilot_flight_history")
            .select("*")
            .eq("pilot_id", pilot_id)
            .gte("flight_date", week_ago)
            .execute()
            .data or []
        )

        # Fetch rest records
        rest = (
            db.from_("rest_records")
            .select("*")
            .eq("pilot_id", pilot_id)
            .order("rest_start", desc=True)
            .limit(1)
            .execute()
            .data or []
        )

        # Fetch latest risk score
        rs = (
            db.from_("risk_scores")
            .select("*")
            .eq("pilot_id", pilot_id)
            .order("calculated_at", desc=True)
            .limit(1)
            .execute()
            .data
        )
        latest_score = rs[0]["score"] if rs else 50.0

        # Current compliance (using current DGCA limits)
        weekly_hours = sum(r.get("flight_hours", 0) for r in hist)
        last_rest_hrs = 0.0
        if rest:
            try:
                rs_dt = datetime.fromisoformat(str(rest[0]["rest_start"]).replace("Z", "+00:00"))
                re_dt = datetime.fromisoformat(str(rest[0]["rest_end"]).replace("Z", "+00:00"))
                last_rest_hrs = (re_dt - rs_dt).total_seconds() / 3600
            except Exception:
                last_rest_hrs = 8.0

        current_violations = _check_violations(
            weekly_hours=weekly_hours,
            max_daily=max([r.get("flight_hours", 0) for r in hist] or [0]),
            last_rest_hrs=last_rest_hrs,
            consecutive_days=len(set(r["flight_date"] for r in hist if r.get("flight_date"))),
            risk_score=latest_score,
            limits={
                "max_weekly_flight_hours": 45,
                "max_daily_flight_hours": 10,
                "min_rest_hours_between_duties": 8,
                "max_consecutive_duty_days": 14,
                "max_allocatable_risk_score": 40,
            }
        )

        # Proposed compliance (using mock limits)
        proposed_violations = _check_violations(
            weekly_hours=weekly_hours,
            max_daily=max([r.get("flight_hours", 0) for r in hist] or [0]),
            last_rest_hrs=last_rest_hrs,
            consecutive_days=len(set(r["flight_date"] for r in hist if r.get("flight_date"))),
            risk_score=latest_score,
            limits={
                "max_weekly_flight_hours": proposed_limits.get("max_weekly_flight_hours", 45),
                "max_daily_flight_hours": proposed_limits.get("max_daily_flight_hours", 10),
                "min_rest_hours_between_duties": proposed_limits.get("min_rest_hours_between_duties", 8),
                "max_consecutive_duty_days": proposed_limits.get("max_consecutive_duty_days", 14),
                "max_allocatable_risk_score": proposed_limits.get("max_allocatable_risk_score", 40),
            }
        )

        current_eligible = len(current_violations) == 0
        proposed_eligible = len(proposed_violations) == 0

        # Categorize the change
        if current_eligible and not proposed_eligible:
            change = "NEWLY_BLOCKED"
            summary["newly_blocked"] += 1
        elif not current_eligible and proposed_eligible:
            change = "NEWLY_ELIGIBLE"
            summary["newly_eligible"] += 1
        elif current_eligible and proposed_eligible:
            change = "UNCHANGED_ELIGIBLE"
            summary["unchanged_eligible"] += 1
        else:
            change = "UNCHANGED_BLOCKED"
            summary["unchanged_blocked"] += 1

        results.append({
            "pilot_id": pilot_id,
            "pilot_name": pilot.get("name"),
            "rank": pilot.get("rank"),
            "license_no": pilot.get("license_no"),
            "weekly_flight_hours": weekly_hours,
            "last_rest_hours": round(last_rest_hrs, 1),
            "risk_score": round(latest_score, 1),
            "current_status": "ELIGIBLE" if current_eligible else "BLOCKED",
            "current_violations": current_violations,
            "proposed_status": "ELIGIBLE" if proposed_eligible else "BLOCKED",
            "proposed_violations": proposed_violations,
            "change": change,
        })

    # Sort: newly blocked and newly eligible first
    priority = {"NEWLY_BLOCKED": 0, "NEWLY_ELIGIBLE": 1, "UNCHANGED_BLOCKED": 2, "UNCHANGED_ELIGIBLE": 3}
    results.sort(key=lambda x: priority.get(x["change"], 4))

    return {
        "success": True,
        "regulation_set": mock_data.get("regulation_set_id"),
        "regulation_name": mock_data.get("name"),
        "simulation_run_at": datetime.now(timezone.utc).isoformat(),
        "total_pilots": len(pilots),
        "summary": summary,
        "applied_rules": mock_data["rules"],
        "pilot_impact": results,
    }


def _check_violations(
    weekly_hours: float,
    max_daily: float,
    last_rest_hrs: float,
    consecutive_days: int,
    risk_score: float,
    limits: Dict,
) -> List[str]:
    """Check violations against a given set of limits. Returns list of violation descriptions."""
    violations = []

    if weekly_hours > limits.get("max_weekly_flight_hours", 45):
        violations.append(
            f"Weekly hours {weekly_hours}h > limit {limits['max_weekly_flight_hours']}h"
        )
    if max_daily > limits.get("max_daily_flight_hours", 10):
        violations.append(
            f"Daily hours {max_daily}h > limit {limits['max_daily_flight_hours']}h"
        )
    if last_rest_hrs < limits.get("min_rest_hours_between_duties", 8):
        violations.append(
            f"Rest {last_rest_hrs:.1f}h < minimum {limits['min_rest_hours_between_duties']}h"
        )
    if consecutive_days > limits.get("max_consecutive_duty_days", 14):
        violations.append(
            f"Consecutive days {consecutive_days} > limit {limits['max_consecutive_duty_days']}"
        )
    if risk_score > limits.get("max_allocatable_risk_score", 40):
        violations.append(
            f"Risk score {risk_score:.1f} > threshold {limits['max_allocatable_risk_score']}"
        )

    return violations


def apply_regulations_to_system(regulation_set_id: str) -> Dict:
    """
    Apply mock regulations by updating dgca_rules in Supabase.
    Adds/updates rules in the dgca_rules table to reflect new limits.
    """
    db = get_supabase_admin()
    mock_data = load_mock_regulations()

    if mock_data.get("regulation_set_id") != regulation_set_id:
        return {"success": False, "error": f"Regulation set {regulation_set_id} not found"}

    applied = []
    for rule in mock_data["rules"]:
        description = f"{rule['title']}: {rule['proposed_value']} {rule['unit']} (was {rule['current_value']})"
        # Upsert into dgca_rules
        existing = (
            db.from_("dgca_rules")
            .select("rule_id")
            .eq("category", rule["category"])
            .ilike("description", f"%{rule['parameter']}%")
            .execute()
            .data
        )
        if existing:
            db.from_("dgca_rules").update({
                "description": description,
            }).eq("rule_id", existing[0]["rule_id"]).execute()
        else:
            db.from_("dgca_rules").insert({
                "description": description,
                "category": rule["category"],
            }).execute()
        applied.append(rule["title"])

    return {
        "success": True,
        "message": f"Applied {len(applied)} regulations from {mock_data['name']}",
        "applied_rules": applied,
        "regulation_set_id": regulation_set_id,
    }
