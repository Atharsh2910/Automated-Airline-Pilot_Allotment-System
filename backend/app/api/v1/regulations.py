"""Regulatory API — Simulation Toggle and View Rules."""
from typing import Dict, Optional
from fastapi import APIRouter, HTTPException, Body
from app.services.simulation_service import (
    get_simulation_status,
    set_simulation_status,
    get_current_rules,
    get_rule_set_name
)

router = APIRouter(prefix="/regulations", tags=["Regulatory Simulation"])


@router.get("/status", response_model=dict)
def get_sim_status():
    """Get the current simulation status and active rule set name."""
    return {
        "is_simulation_active": get_simulation_status(),
        "rule_set_name": get_rule_set_name(),
        "rules": get_current_rules()
    }


@router.post("/toggle", response_model=dict)
def toggle_sim(active: bool):
    """Enable or disable the simulation mode."""
    set_simulation_status(active)
    return {
        "success": True,
        "is_simulation_active": active,
        "rule_set_name": get_rule_set_name()
    }


@router.get("/rules", response_model=dict)
def get_active_rules():
    """Get the currently effective numeric limits."""
    return get_current_rules()
