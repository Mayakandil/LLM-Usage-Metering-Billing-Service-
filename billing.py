from decimal import Decimal

API_CALL_PRICE = Decimal("0.001")
TOKEN_PRICE_PER_1000 = Decimal("0.02")


def calculate_cost(api_calls: int, ai_tokens: int):

    calls_cost = api_calls * API_CALL_PRICE

    tokens_cost = (
        Decimal(ai_tokens) / 1000
    ) * TOKEN_PRICE_PER_1000

    total_cost = calls_cost + tokens_cost

    return {
        "api_calls_cost": calls_cost,
        "ai_tokens_cost": tokens_cost,
        "total_cost": total_cost
    }