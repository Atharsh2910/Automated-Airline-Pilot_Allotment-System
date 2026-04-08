"""
Natural Language to SQL Agent using LangChain + Groq/Gemini + SQLite (from CSVs)

Architecture:
  - ChatGroq/Gemini LLM for SQL generation
  - Execution against an in-memory SQLite database populated from CSVs in data/
  - Justification generated for results
"""

import time
import os
import sqlite3
import pandas as pd
from typing import Dict, List, Any

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.config import settings

# Resolve DATA_DIR relative to this file's location for portability
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
DATA_DIR = os.path.normpath(DATA_DIR)

# ─── Module-level Cache ───────────────────────────────────────────────────────
# The SQLite connection and chain are built ONCE at startup and reused.
_cached_conn: sqlite3.Connection | None = None
_cached_schema: str | None = None
_cached_chain = None
_cached_justification_llm = None

# ─── Data Initialization ─────────────────────────────────────────────────────

def _get_db_schema() -> str:
    """Cached schema - built once from CSV headers."""
    global _cached_schema
    if _cached_schema is not None:
        return _cached_schema
    
    if not os.path.exists(DATA_DIR):
        _cached_schema = "Table: empty_schema (no_data)\n"
        return _cached_schema
    
    schema_lines = []
    for file in sorted(os.listdir(DATA_DIR)):
        if file.endswith('.csv'):
            table_name = file.replace('_rows.csv', '').replace('.csv', '')
            try:
                df = pd.read_csv(os.path.join(DATA_DIR, file), nrows=0)
                headers = df.columns.tolist()
                schema_lines.append(f"Table: {table_name} ({', '.join(headers)})")
            except Exception:
                pass
    _cached_schema = "\n    ".join(schema_lines)
    return _cached_schema


def _get_db_connection() -> sqlite3.Connection:
    """Return a cached, persistent in-memory SQLite connection loaded from CSVs."""
    global _cached_conn
    if _cached_conn is not None:
        return _cached_conn

    conn = sqlite3.connect(":memory:", check_same_thread=False)
    if os.path.exists(DATA_DIR):
        for file in sorted(os.listdir(DATA_DIR)):
            if file.endswith('.csv'):
                table_name = file.replace('_rows.csv', '').replace('.csv', '')
                try:
                    df = pd.read_csv(os.path.join(DATA_DIR, file))
                    # Ensure flight_number column is stored as TEXT
                    if 'flight_number' in df.columns:
                        df['flight_number'] = df['flight_number'].astype(str)
                    df.to_sql(table_name, conn, index=False, if_exists="replace")
                except Exception as e:
                    print(f"Warning: Could not load {file}: {e}")
    _cached_conn = conn
    return conn


def _execute_sql_local(sql_query: str) -> List[dict]:
    """Execute SQL against the cached in-memory SQLite database."""
    conn = _get_db_connection()
    try:
        df_res = pd.read_sql_query(sql_query, conn)
        return df_res.to_dict(orient="records")
    except Exception as e:
        raise RuntimeError(f"SQL execution error: {e}")

# ─── NL to SQL Chain ─────────────────────────────────────────────────────────

def _build_nl_sql_chain():
    """Cached NL→SQL chain - built once and reused for speed."""
    global _cached_chain
    if _cached_chain is not None:
        return _cached_chain

    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model_name="llama-3.3-70b-versatile",
        temperature=0,
    )
    
    schema = _get_db_schema()
    from app.services.simulation_service import get_current_rules, get_rule_set_name
    rules = get_current_rules()
    rule_name = get_rule_set_name()
    
    prompt = ChatPromptTemplate.from_template("""
You are an expert SQL generator for an airline pilot allocation system.
Database: SQLite

ACTIVE REGULATORY FRAMEWORK: {rule_name}
CURRENT COMPLIANCE LIMITS:
- Max Weekly Hours: {max_weekly}
- Min Rest Hours: {min_rest}
- Night Landings Cap: {night_cap}
- Max Night Duty: {night_duty}
- Recency Threshold: {recency} days

SCHEMA CONTEXT:
- Table: pilots (pilot_id, name, rank) -> rank is 'Captain' or 'First Officer'.
- Table: risk_scores (pilot_id, score, level) -> score (0.0 to 1.0) where LOWER is better (less risk).
- Table: flights (flight_id, flight_number, departure_time) -> flight_number (e.g. 'AI171') is the primary identifier.
- Table: allocations (pilot_id, flight_id, status) -> status = 'assigned' means the pilot is already booked.

Few-shot examples:
Question: Find all captains with low risk scores
SQL: SELECT p.name, rs.score, rs.level FROM pilots p JOIN risk_scores rs ON p.pilot_id = rs.pilot_id WHERE p.rank = 'Captain' AND rs.level = 'LOW' ORDER BY rs.score ASC LIMIT 10;

Question: Suggest the best pilot for flight AI171
SQL: SELECT p.name, p.rank, rs.score FROM pilots p JOIN risk_scores rs ON p.pilot_id = rs.pilot_id WHERE p.pilot_id NOT IN (SELECT pilot_id FROM allocations WHERE status = 'assigned') ORDER BY rs.score ASC LIMIT 1;

Question: Show pilots with more than 100 flight hours
SQL: SELECT p.name, p.rank, SUM(pfh.flight_hours) as total_hours FROM pilots p JOIN pilot_flight_history pfh ON p.pilot_id = pfh.pilot_id GROUP BY p.pilot_id, p.name, p.rank HAVING total_hours > 100 ORDER BY total_hours DESC LIMIT 20;

RULES:
- Only generate SELECT queries.
- Output ONLY the raw SQL query, no markdown, no explanation, no backticks.
- Use proper JOINs.
- Use LIKE for case-insensitive text matching (SQLite).
- flight_number column is stored as TEXT (e.g. 'AI171'), use quotes around values.
- For ALL pilot suggestions/allocations: Prioritize LOWEST risk_score and EXCLUDE pilots with status='assigned' in allocations.

Question: {question}
SQL:""").partial(
        schema=schema,
        rule_name=rule_name,
        max_weekly=rules.get("max_weekly_flight_hours"),
        min_rest=rules.get("min_rest_period_hours"),
        night_cap=rules.get("night_landings_cap"),
        night_duty=rules.get("max_night_duty_hours"),
        recency=rules.get("recency_threshold_days")
    )
    
    chain = prompt | llm | StrOutputParser()
    
    if hasattr(settings, 'gemini_api_key') and settings.gemini_api_key:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            fallback_llm = ChatGoogleGenerativeAI(
                google_api_key=settings.gemini_api_key,
                model="gemini-1.5-flash",
                temperature=0,
            )
            fallback_chain = prompt | fallback_llm | StrOutputParser()
            chain = chain.with_fallbacks([fallback_chain])
        except ImportError:
            pass
    
    _cached_chain = chain
    return chain


# ─── Justification Chain ─────────────────────────────────────────────────────

def _get_justification_chain():
    """Cached fast justification chain using small model."""
    global _cached_justification_llm
    if _cached_justification_llm is not None:
        return _cached_justification_llm

    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model_name="llama-3.1-8b-instant",
        temperature=0.3,
        max_tokens=150,
    )
    prompt = ChatPromptTemplate.from_template(
        'The user asked: "{query}"\n'
        'SQL returned {count} rows. Sample: {sample}\n\n'
        'Write 1-2 analytical sentences explaining these results. '
        'Mention specific details like risk scores or pilot ranks if available in the sample to justify why certain pilots are shown.'
    )
    chain = prompt | llm | StrOutputParser()

    if hasattr(settings, 'gemini_api_key') and settings.gemini_api_key:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            fallback_llm = ChatGoogleGenerativeAI(
                google_api_key=settings.gemini_api_key,
                model="gemini-1.5-flash",
                temperature=0.3,
            )
            chain = chain.with_fallbacks([prompt | fallback_llm | StrOutputParser()])
        except ImportError:
            pass

    _cached_justification_llm = chain
    return chain


def _generate_justification(query: str, sql: str, results: list) -> str:
    """Generate a concise natural language explanation of the SQL results."""
    chain = _get_justification_chain()
    sample = str(results[:3]) if results else "No data returned."
    return chain.invoke({"query": query, "count": len(results), "sample": sample})


# ─── Main NL Query Entry Point ────────────────────────────────────────────────

def process_nl_query(query_str: str, max_results: int = 20) -> Dict:
    """
    Process a natural language query: convert to SQL, execute via local SQlite data, and justify.
    """
    start = time.time()
    
    try:
        # 1. Generate SQL
        sql_chain = _build_nl_sql_chain()
        generated_sql = sql_chain.invoke({"question": query_str})
        
        # Cleanup SQL (sometimes LLMs add markdown)
        generated_sql = generated_sql.replace("```sql", "").replace("```", "").strip()
        if not generated_sql.lower().startswith("select"):
              raise ValueError(f"AI generated invalid SQL: {generated_sql}")

        # Ensure limit
        if "limit" not in generated_sql.lower():
            generated_sql += f" LIMIT {max_results}"

        # 2. Execute SQL via Local In-Memory DB populated from CSVs
        rows = _execute_sql_local(generated_sql)
        
        if not isinstance(rows, list):
            rows = []

        # 3. Generate Justification
        explanation = _generate_justification(query_str, generated_sql, rows)
        
        exec_ms = round((time.time() - start) * 1000, 1)
        
        return {
            "success": True,
            "natural_query": query_str,
            "generated_sql": generated_sql,
            "explanation": explanation,
            "results": rows,
            "result_count": len(rows),
            "execution_time_ms": exec_ms,
            "execution_error": None
        }

    except Exception as e:
        exec_ms = round((time.time() - start) * 1000, 1)
        return {
            "success": False,
            "natural_query": query_str,
            "generated_sql": "Error" if 'generated_sql' not in locals() else generated_sql,
            "explanation": f"Failed to process query: {str(e)}",
            "results": [],
            "result_count": 0,
            "execution_time_ms": exec_ms,
            "execution_error": str(e)
        }

# Constants for API documentation compatibility
SCHEMA_DESCRIPTION = "Pilot System Database (SQLite from CSVs)"
DGCA_RULES_CONTEXT = "Standard DGCA flight and duty time limitations."
FEW_SHOT_EXAMPLES_API = [
    {"input": "Find all captains with low risk scores"},
    {"input": "List all flights from Delhi to Mumbai"},
    {"input": "How many pending allocations are there?"},
    {"input": "Show me the top 5 most experienced pilots"}
]
