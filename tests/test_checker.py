"""pytest coverage for check_answer and example scenarios."""

from __future__ import annotations

import pytest

from checker import CheckerError, Verdict, check_answer
from examples import (
    ANSWER_NOT_SUPPORTED,
    ANSWER_PARTIALLY_SUPPORTED,
    ANSWER_SUPPORTED,
    RETURN_REFUND_POLICY,
)


class TestExampleScenarios:
    def test_supported_reflects_policy(self) -> None:
        results = check_answer(RETURN_REFUND_POLICY, ANSWER_SUPPORTED)
        assert len(results) == 1
        assert results[0].verdict == Verdict.SUPPORTED

    def test_not_supported_introduces_new_information(self) -> None:
        results = check_answer(RETURN_REFUND_POLICY, ANSWER_NOT_SUPPORTED)
        assert len(results) == 1
        assert results[0].verdict == Verdict.NOT_SUPPORTED

    def test_partially_supported_mixed_details(self) -> None:
        results = check_answer(RETURN_REFUND_POLICY, ANSWER_PARTIALLY_SUPPORTED)
        assert len(results) == 1
        assert results[0].verdict == Verdict.PARTIALLY_SUPPORTED


class TestContradictions:
    def test_negation_conflict_not_supported(self) -> None:
        policy = (
            "Customers may return unused items within 30 days of delivery."
        )
        answer = "Customers may not return unused items within 30 days of delivery."
        result = check_answer(policy, answer)[0]
        assert result.verdict != Verdict.SUPPORTED
        assert result.verdict == Verdict.NOT_SUPPORTED
        assert "contradicts" in result.explanation.lower()

    def test_numeric_conflict_not_supported(self) -> None:
        policy = (
            "Customers may return unused items within 30 days of delivery."
        )
        answer = "Customers may return unused items within 60 days of delivery."
        result = check_answer(policy, answer)[0]
        assert result.verdict != Verdict.SUPPORTED
        assert result.verdict == Verdict.NOT_SUPPORTED
        assert "numeric" in result.explanation.lower()


class TestWordSubstitution:
    def test_verbed_substitution_not_supported_as_full(self) -> None:
        policy = (
            "Contact support at returns@example.com to start a return; "
            "a prepaid label is not provided by default."
        )
        answer = (
            "Contact support at returns@example.com to pause a return; "
            "a prepaid label is not provided by default."
        )
        result = check_answer(policy, answer)[0]
        assert result.verdict != Verdict.SUPPORTED
        assert result.verdict == Verdict.PARTIALLY_SUPPORTED


class TestLineBreaks:
    def test_soft_wrapped_reference_matches_one_sentence(self) -> None:
        policy = (
            "Refunds are issued to the original payment method within 5 business "
            "days after\nwe receive the returned item."
        )
        answer = (
            "Refunds are issued to the original payment method within 5 business "
            "days after we receive the returned item."
        )
        results = check_answer(policy, answer)
        assert len(results) == 1
        assert results[0].verdict == Verdict.SUPPORTED

    def test_soft_wrapped_answer_is_one_claim(self) -> None:
        policy = "Items must be in original packaging with all tags attached."
        answer = "Items must be in original\npackaging with all tags attached."
        results = check_answer(policy, answer)
        assert len(results) == 1


class TestInputValidation:
    def test_empty_reference_raises(self) -> None:
        with pytest.raises(CheckerError, match="Reference"):
            check_answer("", "Some claim.")

    def test_empty_answer_raises(self) -> None:
        with pytest.raises(CheckerError, match="AI answer"):
            check_answer("Some policy.", "")