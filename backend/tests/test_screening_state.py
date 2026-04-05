# made by murari ambati
"""Tests for screening state schemas."""

from backend.app.api.v1.schemas.screening_state import ScreeningHistoryInput, ScreeningStateOutput


def test_screening_history_defaults():
    h = ScreeningHistoryInput()
    assert h.num_prior_mammograms == 0
    assert h.prior_callbacks == 0


def test_screening_state_output():
    s = ScreeningStateOutput(
        current_state="routine_negative",
        state_confidence=0.9,
        episode_count=3,
    )
    assert s.current_state == "routine_negative"
