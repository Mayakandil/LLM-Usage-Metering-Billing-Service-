from fastapi import FastAPI , HTTPException
from plans import PLANS
from database import get_connection
from schemas import CustomerCreate , UsageCreate
from billing import calculate_cost
app = FastAPI(title = "LLM usagge Metering & Billing Service ")



@app.get("/health")
def health():
    return {"status":"ok"}


@app.get("/plans")
def get_plans():
    return PLANS


@app.post("/customers", status_code=201)
def create_customer(customer : CustomerCreate):
    with get_connection() as connection :
        with connection.cursor() as cursor:
            cursor.execute("""
            INSERT INTO customers (name, email, plan)
                VALUES (%s, %s, %s)
                ON CONFLICT (email) DO NOTHING
                RETURNING id, name, email, plan, created_at;
            """ , (customer.name, customer.email, customer.plan) )
            result = cursor.fetchone()
            if result is None:
                raise HTTPException(
                    status_code=409,
                    detail="Email already exists"
                )
            return {"id": result[0],
        "name": result[1],
        "email": result[2],
        "plan": result[3],
        "created_at": result[4]}



@app.post("/usage", status_code=201)
def record_usage(usage: UsageCreate):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # 1. Get customer and lock the row
            cursor.execute("""
                SELECT plan FROM customers
                WHERE id = %s
                FOR UPDATE;
            """, (usage.customer_id,))

            customer = cursor.fetchone()

            if customer is None:
                raise HTTPException(
                    status_code=404,
                    detail="Customer not found"
                )

            plan = customer[0]
            limits = PLANS[plan]

            # 2. Check duplicate event
            cursor.execute("""
                SELECT id FROM usage_events
                WHERE event_id = %s;
            """, (usage.event_id,))

            if cursor.fetchone() is not None:
                raise HTTPException(
                    status_code=409,
                    detail="Event already recorded"
                )

            # 3. Calculate monthly usage
            cursor.execute("""
                SELECT
                    COALESCE(SUM(api_calls), 0),
                    COALESCE(SUM(ai_tokens), 0)
                FROM usage_events
                WHERE customer_id = %s
                AND created_at >= date_trunc('month', NOW())
                AND created_at < date_trunc('month', NOW())
                                 + INTERVAL '1 month';
            """, (usage.customer_id,))

            result = cursor.fetchone()

            used_calls = result[0]
            used_tokens = result[1]

            # 4. Check API calls quota
            if used_calls + usage.api_calls > limits["api_calls_limit"]:
                raise HTTPException(
                    status_code=429,
                    detail="API calls quota exceeded"
                )

            # 5. Check AI tokens quota
            if used_tokens + usage.ai_tokens > limits["ai_tokens_limit"]:
                raise HTTPException(
                    status_code=429,
                    detail="AI tokens quota exceeded"
                )

            # 6. Record usage
            cursor.execute("""
                INSERT INTO usage_events
                (customer_id, event_id, api_calls, ai_tokens)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (event_id) DO NOTHING
                RETURNING id, event_id;
            """, (
                usage.customer_id,
                usage.event_id,
                usage.api_calls,
                usage.ai_tokens
            ))

            result = cursor.fetchone()

            if result is None:
                raise HTTPException(
                    status_code=409,
                    detail="Event already recorded"
                )

    return {
        "message": "Usage recorded successfully",
        "id": result[0],
        "event_id": result[1]
    }


@app.get("/customers/{customer_id}/usage")
def get_usage(customer_id: int):

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Get customer's plan
            cursor.execute("""
                SELECT plan FROM customers
                WHERE id = %s;
            """, (customer_id,))

            customer = cursor.fetchone()

            if customer is None:
                raise HTTPException(
                    status_code=404,
                    detail="Customer not found"
                )

            plan = customer[0]

            # Calculate total usage
            cursor.execute("""
            SELECT
                COALESCE(SUM(api_calls), 0),
                COALESCE(SUM(ai_tokens), 0)
            FROM usage_events
            WHERE customer_id = %s
            AND created_at >= date_trunc('month', NOW())
            AND created_at < date_trunc('month', NOW())
                            + INTERVAL '1 month';
        """, (customer_id,))

            result = cursor.fetchone()

    used_calls = result[0]
    used_tokens = result[1]

    # Get limits from plans.py
    limits = PLANS[plan]

    return {
        "customer_id": customer_id,
        "plan": plan,
        "api_calls": {
            "limit": limits["api_calls_limit"],
            "used": used_calls,
            "remaining": max(0, limits["api_calls_limit"] - used_calls)
        },
        "ai_tokens": {
            "limit": limits["ai_tokens_limit"],
            "used": used_tokens,
            "remaining": max(0, limits["ai_tokens_limit"] - used_tokens)
        }
    }


@app.get("/customers/{customer_id}/billing")
def get_billing(customer_id: int):

    usage = get_usage(customer_id)

    api_calls = usage["api_calls"]["used"]
    ai_tokens = usage["ai_tokens"]["used"]

    costs = calculate_cost(api_calls, ai_tokens)

    return {
        "customer_id": customer_id,
        "plan": usage["plan"],
        "currency": "USD",
        "usage": {
            "api_calls": api_calls,
            "ai_tokens": ai_tokens
        },
        "estimated_cost": {
            "api_calls_cost": str(costs["api_calls_cost"]),
            "ai_tokens_cost": str(costs["ai_tokens_cost"]),
            "total_cost": str(costs["total_cost"])
        }
    }

