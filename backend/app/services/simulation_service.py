import json
import os
from typing import Dict, Any

# ─── Configuration ────────────────────────────────────────────────────────────
MOCK_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "dgca_mock.json")

# ─── In-Memory Simulation State ───────────────────────────────────────────────
# In a real app, this would be in Redis or DB. For the demo, we use a global toggle.
_is_simulation_active: bool = False


def get_simulation_status() -> bool:
    """Check if the system is currently in simulation mode."""
    global _is_simulation_active
    return _is_simulation_active


def set_simulation_status(active: bool):
    """Enable or disable simulation mode."""
    global _is_simulation_active
    _is_simulation_active = active


def get_current_rules() -> Dict[str, Any]:
    """
    Fetch the effective rules based on the simulation toggle.
    """
    try:
        with open(MOCK_FILE, "r") as f:
            data = json.load(f)
            if get_simulation_status():
                return data.get("rules", {})
            else:
                return data.get("baseline_rules", {})
    except Exception as e:
        # Fallback to hardcoded PRD defaults if file is missing
        return {
            "max_weekly_flight_hours": 45.0,
            "min_rest_period_hours": 8.0,
            "max_night_duty_hours": 8.0,
            "max_consecutive_night_duties": 2,
            "night_landings_cap": 2,
            "recency_threshold_days": 30
        }


def get_rule_set_name() -> str:
    """Return the name of the active rule set."""
    if get_simulation_status():
        return "DGCA 2026 Proposed Amendments (Active)"
    return "Standard DGCA Regulations (Baseline)"
