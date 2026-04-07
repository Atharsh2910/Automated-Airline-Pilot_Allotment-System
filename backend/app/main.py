"""
FastAPI Application Entry Point — Automated Airline Pilot Allotment System
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.api.v1 import pilots, flights, allocations, nl_query, risk, dgca, regulations

app = FastAPI(
    title="Pilot Allotment System API",
    description="DGCA-compliant Automated Airline Pilot Allocation System with NL-to-SQL, Risk Engine, and Regulatory Simulation",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────
API_PREFIX = f"/api/{settings.api_version}"

app.include_router(pilots.router, prefix=API_PREFIX)
app.include_router(flights.router, prefix=API_PREFIX)
app.include_router(allocations.router, prefix=API_PREFIX)
app.include_router(nl_query.router, prefix=API_PREFIX)
app.include_router(risk.router, prefix=API_PREFIX)
app.include_router(dgca.router, prefix=API_PREFIX)
app.include_router(regulations.router, prefix=API_PREFIX)


# ─── Health Check ─────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {"status": "ok", "message": "Pilot Allotment System API", "version": "1.0.0"}


@app.get("/health", tags=["Health"])
async def health():
    from app.database import get_supabase_admin
    try:
        db = get_supabase_admin()
        db.from_("pilots").select("pilot_id").limit(1).execute()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "status": "healthy",
        "database": db_status,
        "environment": settings.environment,
    }


# ─── Dashboard Stats ──────────────────────────────────────────────────────────
@app.get(f"{API_PREFIX}/dashboard/stats", tags=["Dashboard"])
async def dashboard_stats():
    """Aggregate stats for the dashboard home page."""
    from app.database import get_supabase_admin
    from app.services.simulation_service import get_rule_set_name
    from datetime import date
    import datetime as dt

    db = get_supabase_admin()
    rule_name = get_rule_set_name()

    total_pilots = len(db.from_("pilots").select("pilot_id").execute().data or [])
    total_flights = len(db.from_("flights").select("flight_id").execute().data or [])
    total_allocations = len(db.from_("allocations").select("allocation_id").execute().data or [])

    # Today's allocations
    today_allocs = (
        db.from_("allocations")
        .select("allocation_id, status")
        .eq("allocation_date", str(date.today()))
        .execute()
        .data or []
    )

    # Risk distribution
    all_pilots = db.from_("pilots").select("pilot_id").execute().data or []
    risk_dist = {"LOW": 0, "MODERATE": 0, "ELEVATED": 0, "HIGH": 0, "NOT_CALCULATED": 0}
    for p in all_pilots:
        rs = (
            db.from_("risk_scores")
            .select("level")
            .eq("pilot_id", p["pilot_id"])
            .order("calculated_at", desc=True)
            .limit(1)
            .execute()
            .data
        )
        level = rs[0]["level"] if rs else "NOT_CALCULATED"
        risk_dist[level] = risk_dist.get(level, 0) + 1

    # DGCA compliance
    compliant_pilots = 0
    for p in all_pilots:
        from app.services.dgca_validator import validate_pilot_compliance
        try:
            v = validate_pilot_compliance(p["pilot_id"])
            if v.get("overall_status") == "COMPLIANT":
                compliant_pilots += 1
        except Exception:
            pass

    compliance_rate = round((compliant_pilots / total_pilots * 100), 1) if total_pilots > 0 else 0

    return {
        "total_pilots": total_pilots,
        "total_flights": total_flights,
        "total_allocations": total_allocations,
        "compliance_rate": compliance_rate,
        "active_rule_set": rule_name,
        "risk_distribution": risk_dist,
        "recent_allocations": (
            db.from_("allocations")
            .select("*, pilots(name, rank), flights(flight_number)")
            .order("allocation_date", desc=True)
            .limit(5)
            .execute()
            .data or []
        )
    }


# ─── Simulation Endpoints ─────────────────────────────────────────────────────
@app.get(f"{API_PREFIX}/simulation/config", tags=["Simulation"])
async def get_simulation_config():
    from app.services.simulation_service import get_simulation_status, get_rule_set_name
    return {
        "is_simulation_active": get_simulation_status(),
        "rule_set_name": get_rule_set_name()
    }


@app.post(f"{API_PREFIX}/simulation/toggle", tags=["Simulation"])
async def toggle_simulation(active: bool):
    from app.services.simulation_service import set_simulation_status, get_rule_set_name
    set_simulation_status(active)
    # Force a stats refresh by returning new name
    return {
        "success": True,
        "is_simulation_active": active,
        "rule_set_name": get_rule_set_name()
    }
