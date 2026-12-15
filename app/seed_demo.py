"""Fills the in-memory demo database through the app's own API (used when USE_MOCK_DB=1).

Demo logins (password for all three: 1234)
  customer -> test@test.com
  agent    -> testagent@test.com
  admin    -> admin@test.com
"""
import httpx

PASSWORD = "1234"

USERS = [
    dict(name="Test Customer", email_address="test@test.com", age=27, gender="female", role="customer", phone_number="9000000001"),
    dict(name="Test Agent", email_address="testagent@test.com", age=31, gender="male", role="agent", phone_number="9000000002"),
    dict(name="Admin User", email_address="admin@test.com", age=35, gender="other", role="admin", phone_number="9000000003"),
]

DELIVERIES = [
    ("Koregaon Park, Pune", "Baner, Pune", "Box of documents", "9000000001"),
    ("Hinjewadi Phase 1, Pune", "Viman Nagar, Pune", "Birthday cake", "9000000001"),
    ("FC Road, Pune", "Kothrud, Pune", "Pair of running shoes", "9000000001"),
    ("Camp, Pune", "Aundh, Pune", "Laptop charger", "9000000001"),
]


async def seed(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://seed") as client:
        for user in USERS:
            await client.post("/api/auth/register", json={**user, "password": PASSWORD})

        async def login(email):
            r = await client.post("/api/auth/login", json={"email_address": email, "password": PASSWORD})
            return {"Authorization": f"Bearer {r.json()['access_token']}"}

        customer, agent = await login("test@test.com"), await login("testagent@test.com")

        for pickup, drop, item, phone in DELIVERIES:
            await client.post("/api/deliveries/", headers=customer,
                              json=dict(pickup_location=pickup, drop_location=drop, item_description=item, phone_number=phone))

        pending = (await client.get("/api/deliveries/pending", headers=agent)).json()["Pending deliveries"]
        ids = [d["id"] for d in pending]

        # first one fully delivered (with feedback), second in transit, third accepted, last left pending
        for delivery_id in ids[:3]:
            await client.post(f"/api/deliveries/{delivery_id}/accept", headers=agent)
        for delivery_id in ids[:2]:
            await client.patch(f"/api/deliveries/{delivery_id}/status", headers=agent, json={"status": "in-transit"})
        if ids:
            await client.patch(f"/api/deliveries/{ids[0]}/status", headers=agent, json={"status": "delivered"})
            await client.post("/api/feedback/submit", headers=customer,
                              json={"delivery_id": ids[0], "rating": 5, "comment": "Quick and careful, thank you!"})
    print("demo data seeded")
