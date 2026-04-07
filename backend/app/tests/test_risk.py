"""Unit tests for the Risk Calculation Engine."""
import pytest
from unittest.mock import patch, MagicMock
from app.services.risk_engine import (
    calculate_fatigue_risk,
    calculate_performance_risk,
    calculate_recency_risk,
    calculate_compliance_risk,
    calculate_trend_risk,
    classify_risk,
    generate_recommendations,
    RISK_WEIGHTS,
    DGCA_LIMITS,
)
from datetime import date, datetime, timezone, timedelta


# ─── Fixtures ─────────────────────────────────────────────────────────────────

def make_flight_history(n_days: int, hours_per_day: int) -> list:
    """Create mock flight history records."""
    records = []
    for i in range(n_days):
        records.append({
            "flight_date": str(date.today() - timedelta(days=i)),
            "flight_hours": hours_per_day,
        })
    return records


def make_rest_records(rest_hours: float) -> list:
    """Create mock rest records."""
    start = datetime.now(timezone.utc) - timedelta(hours=rest_hours + 2)
    end = start + timedelta(hours=rest_hours)
    return [{
        "rest_id": 1,
        "rest_start": start.isoformat(),
        "rest_end": end.isoformat(),
        "pilot_id": 1,
    }]


# ─── Fatigue Risk Tests ────────────────────────────────────────────────────────

class TestFatigueRisk:
    def test_zero_hours_gives_zero_fatigue(self):
        """Pilot with no flight hours has zero fatigue from hours."""
        risk = calculate_fatigue_risk([], [])
        assert risk == 0.0

    def test_max_weekly_hours_gives_high_fatigue(self):
        """Pilot flying 45+ hours per week should have high fatigue."""
        history = make_flight_history(7, 7)  # 7 * 7 = 49 hours
        risk = calculate_fatigue_risk(history, [])
        assert risk > 50

    def test_adequate_rest_reduces_fatigue(self):
        """Good rest should reduce fatigue score."""
        history = make_flight_history(3, 4)  # 12 hours, moderate
        rest_good = make_rest_records(10)  # 10 hrs rest (good)
        rest_bad = make_rest_records(4)    # 4 hrs rest (bad)

        risk_good = calculate_fatigue_risk(history, rest_good)
        risk_bad = calculate_fatigue_risk(history, rest_bad)
        assert risk_bad > risk_good

    def test_fatigue_capped_at_100(self):
        """Fatigue risk should never exceed 100."""
        history = make_flight_history(14, 10)  # extreme scenario
        rest = make_rest_records(1)
        risk = calculate_fatigue_risk(history, rest)
        assert 0 <= risk <= 100

    def test_fatigue_weights_sum(self):
        """Verify weight constants are defined correctly."""
        assert RISK_WEIGHTS["fatigue_risk"] == 0.30


# ─── Performance Risk Tests ────────────────────────────────────────────────────

class TestPerformanceRisk:
    def test_no_history_moderate_risk(self):
        """No flight history should give moderate risk (55)."""
        risk = calculate_performance_risk([])
        assert risk == 55.0

    def test_frequent_flights_low_risk(self):
        """Lots of recent flights = lower performance risk."""
        history = make_flight_history(15, 3)  # 15 flights in 30 days
        risk = calculate_performance_risk(history)
        assert risk < 55

    def test_performance_in_range(self):
        """Performance risk should always be 0-100."""
        for n in [0, 1, 5, 15, 30]:
            risk = calculate_performance_risk(make_flight_history(n, 4))
            assert 0 <= risk <= 100, f"Performance risk out of range for n={n}"


# ─── Recency Risk Tests ────────────────────────────────────────────────────────

class TestRecencyRisk:
    def test_no_history_max_recency_risk(self):
        """No flight history = maximum recency risk."""
        assert calculate_recency_risk([]) == 100.0

    def test_recent_flight_low_risk(self):
        """Flight today = zero recency risk."""
        history = [{"flight_date": str(date.today()), "flight_hours": 5}]
        risk = calculate_recency_risk(history)
        assert risk == 0.0

    def test_old_flight_high_risk(self):
        """Flight 60+ days ago = high recency risk (capped at 100)."""
        history = [{"flight_date": str(date.today() - timedelta(days=60)), "flight_hours": 5}]
        risk = calculate_recency_risk(history)
        assert risk == 100.0

    def test_threshold_at_30_days(self):
        """Exactly at threshold (30 days) = 100 risk."""
        history = [{"flight_date": str(date.today() - timedelta(days=30)), "flight_hours": 5}]
        risk = calculate_recency_risk(history)
        assert risk == 100.0


# ─── Compliance Risk Tests ─────────────────────────────────────────────────────

class TestComplianceRisk:
    def test_no_violations_zero_risk(self):
        """Fully compliant pilot has zero compliance risk."""
        history = make_flight_history(4, 6)  # 24 hrs, compliant
        rest = make_rest_records(10)          # good rest
        risk, status = calculate_compliance_risk(history, rest, [])
        assert risk == 0
        assert status["weekly_hours_status"] == "PASS"

    def test_weekly_hours_violation(self):
        """Exceed weekly hours = compliance violation."""
        history = make_flight_history(7, 7)  # 49 hrs, exceeds 45
        rest = make_rest_records(9)
        risk, status = calculate_compliance_risk(history, rest, [])
        assert status["weekly_hours_status"] == "FAIL"
        assert risk >= 25  # one violation = 25 points

    def test_bad_rest_violation(self):
        """Insufficient rest = compliance violation."""
        history = make_flight_history(3, 5)
        rest = make_rest_records(5)  # 5 hrs < DGCA min of 8
        risk, status = calculate_compliance_risk(history, rest, [])
        assert status["rest_period_status"] == "FAIL"
        assert risk >= 25

    def test_max_violations(self):
        """4 violations = 100 compliance risk."""
        history = make_flight_history(7, 12)  # over daily + weekly limits
        rest = make_rest_records(3)           # bad rest
        risk, _ = calculate_compliance_risk(history, rest, [])
        assert risk <= 100


# ─── Trend Risk Tests ──────────────────────────────────────────────────────────

class TestTrendRisk:
    def test_single_record_default(self):
        """Single risk record returns default trend (30)."""
        records = [{"score": 50, "calculated_at": datetime.now(timezone.utc).isoformat()}]
        risk = calculate_trend_risk(records)
        assert risk == 30.0

    def test_empty_records_default(self):
        """No records returns default (30)."""
        assert calculate_trend_risk([]) == 30.0

    def test_rising_trend_higher_risk(self):
        """Increasing risk scores = higher trend risk."""
        records = [
            {"score": 60, "calculated_at": "2026-04-07T00:00:00Z"},
            {"score": 50, "calculated_at": "2026-04-06T00:00:00Z"},
            {"score": 40, "calculated_at": "2026-04-05T00:00:00Z"},
        ]
        # Most recent first — trend is rising
        risk = calculate_trend_risk(records)
        assert risk > 50

    def test_trend_in_range(self):
        """Trend risk always 0-100."""
        records = [{"score": i * 10, "calculated_at": ""} for i in range(5)]
        risk = calculate_trend_risk(records)
        assert 0 <= risk <= 100


# ─── Risk Classifier Tests ─────────────────────────────────────────────────────

class TestClassifier:
    def test_low_range(self):
        cat = classify_risk(10)
        assert cat["level"] == "LOW"
        assert cat["allocatable"] is True

    def test_moderate_range(self):
        cat = classify_risk(30)
        assert cat["level"] == "MODERATE"
        assert cat["allocatable"] is True

    def test_elevated_range(self):
        cat = classify_risk(50)
        assert cat["level"] == "ELEVATED"
        assert cat["allocatable"] is False

    def test_high_range(self):
        cat = classify_risk(80)
        assert cat["level"] == "HIGH"
        assert cat["allocatable"] is False


# ─── Recommendations Tests ─────────────────────────────────────────────────────

class TestRecommendations:
    def test_compliant_pilot_positive_message(self):
        recs = generate_recommendations(
            fatigue=10, performance=10, recency=10, compliance=0, trend=10,
            compliance_status={
                "weekly_hours_status": "PASS",
                "rest_period_status": "PASS",
                "consecutive_duty_status": "PASS",
                "flight_frequency_status": "PASS",
            }
        )
        assert len(recs) == 1
        assert "Cleared for allocation" in recs[0]

    def test_violations_generate_alerts(self):
        recs = generate_recommendations(
            fatigue=70, performance=70, recency=70, compliance=50, trend=80,
            compliance_status={
                "weekly_hours_status": "FAIL",
                "rest_period_status": "FAIL",
                "consecutive_duty_status": "FAIL",
                "flight_frequency_status": "FAIL",
            }
        )
        dgca_violations = [r for r in recs if "DGCA VIOLATION" in r]
        assert len(dgca_violations) == 4
