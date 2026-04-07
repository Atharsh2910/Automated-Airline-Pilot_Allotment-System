"""
Natural Language to SQL Agent using LangChain + Groq + Supabase (PostgreSQL)

Architecture:
  - ChatGroq LLM (llama3-70b-8192) for SQL generation
  - Execution against Supabase via 'exec_query' RPC
  - Justification generated for results
"""

import json
import time
from typing import Dict, List, Optional, Any

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.config import settings
from app.database import get_supabase_admin


# ─── NL to SQL Chain ─────────────────────────────────────────────────────────

def _get_db_schema() -> str:
    """
    Returns the schema description for the pilot allocation system.
    Tables: pilots, flights, aircraft, routes, rest_records, risk_scores, dgca_rules, allocations, users, roles
    """
    return """
    Table: pilots (pilot_id INT, name TEXT, license_no TEXT, rank TEXT)
    Table: aircraft (aircraft_id INT, tail_number TEXT, model TEXT, capacity INT)
    Table: routes (route_id INT, source TEXT, destination TEXT, distance_km INT)
    Table: flights (flight_id INT, flight_number TEXT, departure_time TIMESTAMP, arrival_time TIMESTAMP, aircraft_id INT, route_id INT)
    Table: allocations (allocation_id INT, allocation_date DATE, status TEXT, pilot_id INT, rule_id INT, flight_id INT, managed_by INT)
    Table: risk_scores (risk_id INT, score FLOAT, level TEXT, calculated_at TIMESTAMP, pilot_id INT)
    Table: rest_records (rest_id INT, rest_start TIMESTAMP, rest_end TIMESTAMP, pilot_id INT)
    Table: dgca_rules (rule_id INT, description TEXT, category TEXT)
    """


def _build_nl_sql_chain():
    """Manual SQL generation chain using ChatPromptTemplate."""
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model_name="llama3-70b-8192",
        temperature=0,
    )
    
    schema = _get_db_schema()
    
    prompt = ChatPromptTemplate.from_template("""
    You are an expert SQL generator for an airline pilot allocation system.
    Database: PostgreSQL
    
    Schema:
    {schema}
    
    Few-shot examples:
    Queston: Find all captains with low risk scores
    SQL: SELECT p.name, rs.score, rs.level FROM pilots p JOIN risk_scores rs ON p.pilot_id = rs.pilot_id WHERE p.rank = 'Captain' AND rs.level = 'LOW' ORDER BY rs.score ASC LIMIT 10;
    
    Question: List all flights from Delhi to Mumbai
    SQL: SELECT f.flight_number, f.departure_time, r.source, r.destination FROM flights f JOIN routes r ON f.route_id = r.route_id WHERE r.source ILIKE '%Delhi%' AND r.destination ILIKE '%Mumbai%' ORDER BY f.departure_time ASC;
    
    RULES:
    - Only generate SELECT queries.
    - Output ONLY the raw SQL query, no markdown, no explanation.
    - Use proper JOINs.
    - Use ILIKE for case-insensitive text matching.
    
    Question: {question}
    SQL:""")
    
    chain = prompt | llm | StrOutputParser()
    return chain


# ─── Justification Chain ─────────────────────────────────────────────────────

def _generate_justification(query: str, sql: str, results: List[Any]) -> str:
    """Generate a natural language explanation of the results."""
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model_name="llama3-8b-8192",
        temperature=0.3,
    )
    
    prompt = ChatPromptTemplate.from_template("""
    The user asked: "{query}"
    The generated SQL was: "{sql}"
    The database returned {count} rows.
    Sample data: {sample}
    
    Write a concise (1-2 sentence) justification/summary explaining what these results mean in the context of the user's question.
    """)
    
    chain = prompt | llm | StrOutputParser()
    
    sample = str(results[:3]) if results else "No data returned."
    return chain.invoke({
        "query": query,
        "sql": sql,
        "count": len(results),
        "sample": sample
    })


# ─── Main NL Query Entry Point ────────────────────────────────────────────────

def process_nl_query(query_str: str, max_results: int = 20) -> Dict:
    """
    Process a natural language query: convert to SQL, execute via Supabase RPC, and justify.
    """
    start = time.time()
    supabase = get_supabase_admin()
    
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

        # 2. Execute SQL via Supabase RPC 'exec_query'
        # Note: 'exec_query' must be defined in Supabase SQL Editor as provided in backend/sql/exec_query.sql
        rpc_res = supabase.rpc("exec_query", {"query_text": generated_sql}).execute()
        
        # Handling error in RPC return (if JSON contains error object)
        rows = rpc_res.data
        if isinstance(rows, dict) and "error" in rows:
            raise Exception(f"PostgreSQL Error: {rows['error']}")
        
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
            "generated_sql": "Error",
            "explanation": f"Failed to process query: {str(e)}",
            "results": [],
            "result_count": 0,
            "execution_time_ms": exec_ms,
            "execution_error": str(e)
        }

# Constants for API documentation compatibility
SCHEMA_DESCRIPTION = "Pilot System Database (PostgreSQL/Supabase)"
DGCA_RULES_CONTEXT = "Standard DGCA flight and duty time limitations."
FEW_SHOT_EXAMPLES_API = [
    {"input": "Find all captains with low risk scores"},
    {"input": "List all flights from Delhi to Mumbai"},
    {"input": "How many pending allocations are there?"},
    {"input": "Show me the top 5 most experienced pilots"}
]
