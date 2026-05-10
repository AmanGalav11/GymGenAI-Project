"""
Abstract payment interface — Stripe implementation; Razorpay stub.
When PAYMENT_PROVIDER=none (local dev), returns a mock response.
"""
from app.core.config import get_settings

settings = get_settings()


async def create_checkout_session(user_id: str, plan_id: str, price_cents: int, currency: str) -> dict:
    if settings.payment_provider == "stripe":
        return await _stripe_checkout(user_id, plan_id, price_cents, currency)
    if settings.payment_provider == "razorpay":
        return await _razorpay_checkout(user_id, plan_id, price_cents, currency)
    return {
        "url": None,
        "provider": "none",
        "message": "Payments disabled — set PAYMENT_PROVIDER=stripe and add keys in .env",
    }


async def _stripe_checkout(user_id: str, plan_id: str, price_cents: int, currency: str) -> dict:
    import stripe
    stripe.api_key = settings.stripe_secret_key
    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": currency.lower(),
                "product_data": {"name": f"GymGenAI Plan {plan_id}"},
                "unit_amount": price_cents,
            },
            "quantity": 1,
        }],
        mode="payment",
        metadata={"user_id": user_id, "plan_id": plan_id},
        success_url="http://localhost:3000/membership?success=1",
        cancel_url="http://localhost:3000/membership?canceled=1",
    )
    return {"url": session.url, "provider": "stripe", "session_id": session.id}


async def _razorpay_checkout(user_id: str, plan_id: str, price_cents: int, currency: str) -> dict:
    # Razorpay stub — implement when needed
    return {"url": None, "provider": "razorpay", "message": "Razorpay not yet implemented"}


def verify_stripe_webhook(payload: bytes, sig: str) -> dict:
    import stripe
    return stripe.Webhook.construct_event(payload, sig, settings.stripe_webhook_secret)
