"""Natural Language to SQL Query API endpoint."""
from fastapi import APIRouter, HTTPException
from app.models.risk import NLQueryRequest, NLQueryResponse
from app.services.nl_to_sql import process_nl_query
from app.database import get_supabase_admin

router = APIRouter(prefix="/nl-query", tags=["Natural Language Query"])


@router.post("/", response_model=dict)
async def submit_nl_query(request: NLQueryRequest):
    """
    Convert a natural language query to SQL and execute it against the database.
    Returns the generated SQL, explanation, and results.
    """
    try:
        result = process_nl_query(request.query, request.max_results)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"NL Query failed: {str(e)}")


@router.get("/history", response_model=list)
async def get_query_history(limit: int = 20):
    """Get recent NL query history (if nl_query_history table exists)."""
    db = get_supabase_admin()
    try:
        result = (
            db.from_("nl_query_history")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data or []
    except Exception:
        return []


@router.get("/schema", response_model=dict)
async def get_schema():
    """Return the database schema description used for NL query generation."""
    from app.services.nl_to_sql import SCHEMA_DESCRIPTION, DGCA_RULES_CONTEXT
    return {
        "schema": SCHEMA_DESCRIPTION,
        "dgca_rules": DGCA_RULES_CONTEXT,
    }


@router.get("/examples", response_model=list)
async def get_examples():
    """Return few-shot NL query examples."""
    from app.services.nl_to_sql import FEW_SHOT_EXAMPLES_API
    return [{"input": ex["input"]} for ex in FEW_SHOT_EXAMPLES_API]
