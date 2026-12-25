"""Made-up shop data, the same for every run."""
import random
import uuid
from datetime import date, timedelta

CUSTOMER_NAMES = ["Alice Khan", "Bilal Ahmed", "Chen Wei", "Dana Cruz", "Eli Novak", "Fatima Noor"]
PRODUCTS = [("Desk lamp", 2450), ("USB cable", 790), ("Notebook", 520), ("Headphones", 6900), ("Water bottle", 1250), ("Backpack", 4800)]
STATUSES = ["pending", "shipped", "delivered", "cancelled"]
TODAY = date(2026, 12, 1)


def new_id(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def build():
    rng = random.Random(7)
    customers = [{"id": new_id(rng), "name": name, "email": name.lower().replace(" ", ".") + "@example.com", "created_at": "2025-03-14T09:30:00Z",
                  "marketing_opt_in": rng.random() < 0.5, "internal_risk_score": round(rng.random(), 3)} for name in CUSTOMER_NAMES]
    orders = []
    number = 1001
    for customer in customers:
        for _ in range(8):
            placed = TODAY - timedelta(days=rng.randint(0, 120))
            items = []
            for _ in range(rng.randint(1, 4)):
                name, price = rng.choice(PRODUCTS)
                items.append({"sku": new_id(rng), "name": name, "quantity": rng.randint(1, 3), "unit_price_cents": price})
            orders.append({
                "id": new_id(rng), "order_number": f"ORD-{number}", "customer_id": customer["id"], "status": rng.choice(STATUSES),
                "created_at": placed.isoformat() + "T10:15:00Z", "updated_at": placed.isoformat() + "T18:40:00Z", "currency": "USD",
                "items": items, "total_cents": sum(i["quantity"] * i["unit_price_cents"] for i in items),
                "shipping_address": {"line1": "12 Garden Road", "line2": "Block C", "city": "Karachi", "postal_code": "75500", "country": "PK"},
                "billing_address": {"line1": "12 Garden Road", "line2": "Block C", "city": "Karachi", "postal_code": "75500", "country": "PK"},
                "warehouse": {"code": "KHI-02", "bin": f"B{rng.randint(1, 99)}", "picker_id": new_id(rng)},
                "audit": [{"at": placed.isoformat() + "T10:15:01Z", "actor": new_id(rng), "event": "created"},
                          {"at": placed.isoformat() + "T10:16:30Z", "actor": new_id(rng), "event": "payment_captured"},
                          {"at": placed.isoformat() + "T18:40:00Z", "actor": new_id(rng), "event": "packed"}],
            })
            number += 1
    return customers, orders


CUSTOMERS, ORDERS = build()
