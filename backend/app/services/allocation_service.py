import json
from datetime import datetime, date, timezone, timedelta
from typing import Dict, List, Optional, Any

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.database import get_supabase_admin
from app.services.risk_engine import calculate_pilot_risk, classify_risk
from app.config import settings


# ─── LangChain Justification Chain ───────────────────────────────────────────

JUSTIFICATION_SYSTEM = """You are an expert airline crew allocation officer with deep knowledge of DGCA regulations.
Your job is to write a concise, professional justification for why a specific pilot was selected (or ranked poorly) for a flight allocation.

Be specific: cite the actual numbers from the risk breakdown. Use aviation terminology.
Keep it to 2-4 sentences. Write in third-person professional tone.
"""

JUSTIFICATION_HUMAN = """
Flight Details:
  Flight Number : {flight_number}
  Route         : {route}
  Departure     : {departure_time}
  Aircraft      : {aircraft_model}

Pilot Profile:
  Name         : {pilot_name}
  Rank         : {rank}
  License No   : {license_no}

Risk Assessment:
  Overall Score      : {risk_score}/100
  Risk Category      : {risk_category}
  Allocatable        : {allocatable}
  Fatigue Risk       : {fatigue_risk}
  Performance Risk   : {performance_risk}
  Recency Risk       : {recency_risk}
  Compliance Risk    : {compliance_risk}
  DGCA Compliance    : {dgca_compliance}

Write a justification for {decision} this pilot for this flight.
Decision options: 'recommending' (if allocatable=True) or 'not recommending' (if allocatable=False).
"""


def _build_justification_chain():
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model_name="llama3-8b-8192",   # faster model for justification
        temperature=0.3,
        max_tokens=256,
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", JUSTIFICATION_SYSTEM),
        ("human", JUSTIFICATION_HUMAN),
    ])
    return prompt | llm | StrOutputParser()


def generate_pilot_justification(
    pilot: Dict,
    flight: Dict,
    risk_result: Dict,
) -> str:
    """
    Use LangChain + Groq to generate a natural language justification.
    """
    try:
        chain = _build_justification_chain()
        breakdown = risk_result.get("breakdown", {})
        dgca = risk_result.get("dgca_compliance", {})

        decision = "recommending" if risk_result.get("allocatable") else "not recommending"

        justification = chain.invoke({
            "flight_number": flight.get("flight_number", "N/A"),
            "route": flight.get("route", "N/A"),
            "departure_time": flight.get("departure_time", "N/A"),
            "aircraft_model": flight.get("aircraft_model", "N/A"),
            "pilot_name": pilot.get("name", "N/A"),
            "rank": pilot.get("rank", "N/A"),
            "license_no": pilot.get("license_no", "N/A"),
            "risk_score": round(risk_result.get("overall_risk_score", 0), 1),
            "risk_category": risk_result.get("risk_category", "N/A"),
            "allocatable": risk_result.get("allocatable", False),
            "fatigue_risk": breakdown.get("fatigue_risk", "N/A"),
            "performance_risk": breakdown.get("performance_risk", "N/A"),
            "recency_risk": breakdown.get("recency_risk", "N/A"),
            "compliance_risk": breakdown.get("compliance_risk", "N/A"),
            "dgca_compliance": json.dumps(dgca),
            "decision": decision,
        })
        return justification.strip()
    except Exception as e:
        # Fallback justification
        score = round(risk_result.get("overall_risk_score", 0), 1)
        cat = risk_result.get("risk_category", "UNKNOWN")
        allocatable = risk_result.get("allocatable", False)
        if allocatable:
            return f"{pilot.get('name')} is recommended with a score of {score} ({cat})."
        else:
            return f"{pilot.get('name')} is NOT recommended (score: {score}, category: {cat})."


# ─── Supabase Data Helpers ───────────────────────────────────────────────────

def get_flight_details(flight_identifier: str) -> Optional[Dict]:
    db = get_supabase_admin()
    if str(flight_identifier).isdigit():
        res = db.from_("flights").select("*, aircraft(model), routes(source, destination)").eq("flight_id", int(flight_identifier)).single().execute()
    else:
        res = db.from_("flights").select("*, aircraft(model), routes(source, destination)").eq("flight_number", str(flight_identifier).upper()).single().execute()
        
    if not res.data:
        return None
    
    # Flatten for easier use
    data = res.data
    data["aircraft_model"] = (data.get("aircraft") or {}).get("model")
    if data.get("routes"):
        data["source"] = data["routes"].get("source")
        data["destination"] = data["routes"].get("destination")
    return data


def get_all_pilots() -> List[Dict]:
    db = get_supabase_admin()
    res = db.from_("pilots").select("*").execute()
    return res.data or []


def find_eligible_pilots(
    flight_identifier: str,
    recalculate_risk: bool = False,
    generate_justifications: bool = True,
) -> Dict:
    flight = get_flight_details(flight_identifier)
    if not flight:
        return {"success": False, "error": f"Flight {flight_identifier} not found"}

    flight_info = {
        "flight_id": flight.get("flight_id"),
        "flight_number": flight.get("flight_number"),
        "departure_time": str(flight.get("departure_time", "")),
        "aircraft_model": flight.get("aircraft_model"),
        "route": f"{flight.get('source')} → {flight.get('destination')}",
    }

    pilots = get_all_pilots()
    recommendations = []
    ineligible = []
    db = get_supabase_admin()

    for pilot in pilots:
        pilot_id = pilot["pilot_id"]
        
        # Get latest risk score from Supabase
        latest_res = db.from_("risk_scores").select("*").eq("pilot_id", pilot_id).order("calculated_at", desc=True).limit(1).execute()
        latest = latest_res.data[0] if latest_res.data else None

        if recalculate_risk or not latest:
            risk_result = calculate_pilot_risk(pilot_id)
        else:
            cat = classify_risk(latest["score"])
            risk_result = {
                "success": True,
                "pilot_id": pilot_id,
                "pilot_name": pilot["name"],
                "overall_risk_score": latest["score"],
                "risk_category": latest["level"],
                "allocatable": cat["allocatable"],
                "breakdown": {},
                "dgca_compliance": {},
                "calculated_at": latest["calculated_at"],
            }

        justification = ""
        if generate_justifications and risk_result.get("success"):
            justification = generate_pilot_justification(pilot, flight_info, risk_result)

        entry = {
            "pilot_id": pilot_id,
            "pilot_name": pilot["name"],
            "rank": pilot["rank"],
            "risk_score": risk_result.get("overall_risk_score", 100),
            "risk_category": risk_result.get("risk_category"),
            "allocatable": risk_result.get("allocatable", False),
            "justification": justification,
        }

        if entry["allocatable"]:
            recommendations.append(entry)
        else:
            ineligible.append(entry)

    recommendations.sort(key=lambda x: x["risk_score"])

    return {
        "success": True,
        "flight": flight_info,
        "recommendations": recommendations,
        "ineligible": ineligible,
    }


def suggest_pilot(pilot_id: int, flight_id: int, managed_by: int, justification: str = "", rule_id: Optional[int] = None) -> Dict:
    db = get_supabase_admin()
    
    # Check simple duplicate
    existing = db.from_("allocations").select("status").eq("pilot_id", pilot_id).eq("flight_id", flight_id).in_("status", ["Pending", "Confirmed"]).execute()
    if existing.data:
        return {"success": False, "error": f"Pilot already has a {existing.data[0]['status']} allocation"}

    if not rule_id:
        # Default to first rule if not provided
        rules = db.from_("dgca_rules").select("rule_id").limit(1).execute()
        rule_id = rules.data[0]["rule_id"] if rules.data else 1

    # Insert Pending
    res = db.from_("allocations").insert({
        "allocation_date": str(date.today()),
        "status": "Pending",
        "pilot_id": pilot_id,
        "rule_id": rule_id,
        "flight_id": flight_id,
        "managed_by": managed_by
    }).execute()
    
    if not res.data:
        return {"success": False, "error": "Failed to create suggestion"}

    return {
        "success": True,
        "allocation_id": res.data[0]["allocation_id"],
        "status": "Pending",
        "message": "Suggestion created, awaiting approval"
    }


def approve_suggestion(allocation_id: int, approved_by: int, approval_notes: str = "") -> Dict:
    db = get_supabase_admin()
    res = db.from_("allocations").update({
        "status": "Confirmed", 
        "managed_by": approved_by
    }).eq("allocation_id", allocation_id).eq("status", "Pending").execute()
    
    if not res.data:
        return {"success": False, "error": "Failed to approve or allocation not in Pending status"}
        
    return {"success": True, "status": "Confirmed", "message": "Allocation approved"}


def decline_suggestion(allocation_id: int, declined_by: int, reason: str = "") -> Dict:
    db = get_supabase_admin()
    res = db.from_("allocations").update({
        "status": "Declined", 
        "managed_by": declined_by
    }).eq("allocation_id", allocation_id).eq("status", "Pending").execute()
    
    if not res.data:
        return {"success": False, "error": "Failed to decline or allocation not in Pending status"}
        
    return {"success": True, "status": "Declined", "message": "Allocation declined"}


def get_pending_suggestions(managed_by: Optional[int] = None) -> List[Dict]:
    db = get_supabase_admin()
    query = db.from_("allocations").select("*, pilots(name, rank), flights(flight_number)").eq("status", "Pending")
    if managed_by:
        query = query.eq("managed_by", managed_by)
    res = query.execute()
    return res.data or []


def get_allocation_history(page: int = 1, page_size: int = 20, status: str = None, pilot_id: int = None) -> Dict:
    db = get_supabase_admin()
    query = db.from_("allocations").select("*, pilots(name, rank), flights(flight_number)").order("allocation_date", desc=True)
    
    if status:
        query = query.eq("status", status)
    if pilot_id:
        query = query.eq("pilot_id", pilot_id)
    
    offset = (page - 1) * page_size
    res = query.range(offset, offset + page_size - 1).execute()
    
    return {"success": True, "allocations": res.data or [], "page": page}


def create_allocation(pilot_id: int, flight_id: int, managed_by: int, allocation_date: date, rule_id: int) -> Dict:
    """Directly create a confirmed allocation."""
    db = get_supabase_admin()
    res = db.from_("allocations").insert({
        "pilot_id": pilot_id,
        "flight_id": flight_id,
        "managed_by": managed_by,
        "allocation_date": str(allocation_date),
        "rule_id": rule_id,
        "status": "Confirmed"
    }).execute()
    if not res.data:
        return {"success": False, "error": "Failed to create direct allocation"}
    return {"success": True, "allocation_id": res.data[0]["allocation_id"]}
