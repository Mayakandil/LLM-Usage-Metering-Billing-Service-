

from billing import calculate_cost
from decimal import Decimal


def test_zero_usage():
    result = calculate_cost(0, 0)

    assert result["total_cost"] == Decimal("0")


def test_api_calls_only():
    result = calculate_cost(100, 0)

    assert result["api_calls_cost"] == Decimal("0.1")
    assert result["total_cost"] == Decimal("0.1")


def test_tokens_only():
    result = calculate_cost(0, 1000)

    assert result["ai_tokens_cost"] == Decimal("0.02")
    assert result["total_cost"] == Decimal("0.02")


def test_combined_usage():
    result = calculate_cost(100, 5000)

    assert result["api_calls_cost"] == Decimal("0.1")
    assert result["ai_tokens_cost"] == Decimal("0.1")
    assert result["total_cost"] == Decimal("0.2")


def test_small_usage():
    result = calculate_cost(1, 1)

    assert result["total_cost"] == Decimal("0.00102")