import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
from fastapi.testclient import TestClient
from app.main import app
import app.twin as tw

c = TestClient(app)
BIZ = dict(name="Sri Dairy", category="dairy", village="Hootagalli", district="Mysuru", investment=300000,
           unit_price=45, base_units=3000, unit_cost=33, fixed_cost=20000)


def auth():
    r = c.post("/auth/register", json={"name": "Test", "email": "t@x.com", "password": "secret1"})
    if r.status_code == 409:
        r = c.post("/auth/login", json={"email": "t@x.com", "password": "secret1"})
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_unauthorized():
    assert c.get("/businesses").status_code == 401


def test_full_lifecycle():
    h = auth()
    bid = c.post("/businesses", json=BIZ, headers=h).json()["id"]
    sim = c.get(f"/businesses/{bid}/simulate", headers=h).json()
    assert len(sim["monthly_p50"]) == 12 and 0 <= sim["prob_negative_month"] <= 1
    rec = c.post(f"/businesses/{bid}/loan/recommend", json={}, headers=h).json()
    assert rec["safe_emi"] > 0 and rec["options"]
    top = rec["options"][0]
    r = c.post(f"/businesses/{bid}/loan/accept", params=dict(scheme=top["name"], amount=top["eligible_amount"], tenure=top["tenure"]), headers=h)
    assert r.status_code == 200
    # a bad few months
    for m in range(1, 5):
        c.post(f"/businesses/{bid}/actuals", json=dict(month_index=m, units_sold=1500, revenue=1500 * 42, cost=1500 * 36 + 20000), headers=h)
    mon = c.get(f"/businesses/{bid}/monitor", headers=h).json()
    assert mon["status"] == "distress" and mon["diagnosis"]
    assert c.get(f"/businesses/{bid}/recover", headers=h).json()["options"]
    up = c.post(f"/businesses/{bid}/twin/update", headers=h).json()
    assert up["twin_version"] == 2 and up["new"]["base_units"] < 3000


def test_other_user_cannot_access():
    h = auth()
    bid = c.post("/businesses", json=BIZ, headers=h).json()["id"]
    r2 = c.post("/auth/register", json={"name": "B", "email": "b@x.com", "password": "secret1"})
    h2 = {"Authorization": "Bearer " + r2.json()["token"]} if r2.status_code == 201 else None
    if h2:
        assert c.get(f"/businesses/{bid}", headers=h2).status_code == 404


def test_emi_roundtrip():
    e = tw.emi_for(100000, 10, 24)
    assert abs(tw.principal_for(e, 10, 24) - 100000) < 1
