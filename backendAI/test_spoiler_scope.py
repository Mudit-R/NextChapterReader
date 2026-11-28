"""Scope checks for page-aware reader chat."""

from spoiler_scope import escalation_text, future_scope_escalation


def test_future_page_reference_escalates_but_current_and_past_pages_do_not():
    assert future_scope_escalation("Explain page 12", 11, 200).requested_page == 12
    assert future_scope_escalation("Explain page 11", 11, 200) is None
    assert future_scope_escalation("Explain page 3", 11, 200) is None


def test_explicit_ending_request_escalates_before_the_end():
    result = future_scope_escalation("Can you tell me the ending?", 18, 200)
    assert result is not None
    assert result.requested_page is None
    answer = escalation_text("Test Novel", 18, result.requested_page)
    assert "spoiler-safe through page 18" in answer
    assert "can’t reveal later chapters" in answer
