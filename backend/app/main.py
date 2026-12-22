from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from . import models, schemas, security, twin as tw, market, loans, monitor
from .db import Base, engine, get_db

Base.metadata.create_all(bind=engine)
app = FastAPI(title="DHANOVA - Hyper-Local Business Advisory & Loan Structuring")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> models.User:
    uid = security.read_token(authorization.removeprefix("Bearer ").strip())
    user = db.get(models.User, uid) if uid else None
    if not user:
        raise HTTPException(401, "Invalid or expired token")
    return user


def own_business(bid: int, user: models.User, db: Session) -> models.Business:
    b = db.get(models.Business, bid)
    if not b or b.user_id != user.id:
        raise HTTPException(404, "Business not found")
    return b


def current_emi(b) -> float:
    return tw.emi_for(b.loan_amount, b.loan_rate, b.loan_tenure) if b.loan_amount else 0.0


# ---------- auth ----------
@app.post("/auth/register", response_model=schemas.TokenOut, status_code=201)
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(email=data.email.lower()).first():
        raise HTTPException(409, "Email already registered")
    u = models.User(name=data.name, email=data.email.lower(), pw_hash=security.hash_password(data.password))
    db.add(u); db.commit(); db.refresh(u)
    return {"token": security.make_token(u.id), "name": u.name}


@app.post("/auth/login", response_model=schemas.TokenOut)
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    u = db.query(models.User).filter_by(email=data.email.lower()).first()
    if not u or not security.verify_password(data.password, u.pw_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": security.make_token(u.id), "name": u.name}


# ---------- 1) PLAN & PREVENT ----------
@app.post("/market/analyze")
def market_analyze(data: schemas.MarketIn, user=Depends(current_user)):
    return market.analyze(data.category, data.district, data.population_nearby, data.competitors_nearby, data.local_price)


@app.post("/businesses", status_code=201)
def create_business(data: schemas.BusinessIn, user=Depends(current_user), db: Session = Depends(get_db)):
    b = models.Business(user_id=user.id, **data.model_dump())
    db.add(b); db.commit(); db.refresh(b)
    return serialize(b)


@app.get("/businesses")
def list_businesses(user=Depends(current_user), db: Session = Depends(get_db)):
    return [serialize(b) for b in db.query(models.Business).filter_by(user_id=user.id).all()]


@app.get("/businesses/{bid}")
def get_business(bid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    return serialize(own_business(bid, user, db))


@app.put("/businesses/{bid}")
def update_business(bid: int, data: schemas.BusinessIn, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    for k, v in data.model_dump().items():
        setattr(b, k, v)
    db.commit()
    return serialize(b)


@app.delete("/businesses/{bid}", status_code=204)
def delete_business(bid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own_business(bid, user, db)); db.commit()


@app.get("/businesses/{bid}/simulate")
def simulate(bid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    t = tw.twin_from_business(b); emi = current_emi(b)
    return {**tw.summarize(tw.simulate(t, emi=emi)), "failure_boundary": tw.failure_boundary(t, emi),
            "shock_tests": tw.combined_shock_test(t, emi), "emi": round(emi)}


@app.post("/businesses/{bid}/loan/recommend")
def recommend_loan(bid: int, data: schemas.LoanIn, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    t = tw.twin_from_business(b)
    safe_emi = tw.max_safe_emi(t, data.risk_tolerance)
    options = loans.recommend(safe_emi, b.investment, data.tenure_months, b.category)
    return {"safe_emi": safe_emi, "capital_needed": b.investment, "options": options,
            "message": "No safe loan: business cannot cover EMI at this risk level." if safe_emi == 0 else
                       "Pick a scheme and confirm it via /loan/accept."}


@app.post("/businesses/{bid}/loan/accept")
def accept_loan(bid: int, scheme: str, amount: float, tenure: int, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    s = next((x for x in loans.SCHEMES if x["name"] == scheme), None)
    if not s or amount <= 0 or amount > s["max_amount"] or tenure > s["max_tenure"]:
        raise HTTPException(400, "Invalid scheme, amount or tenure")
    b.scheme, b.loan_amount, b.loan_rate, b.loan_tenure = scheme, amount, s["rate"], tenure
    db.commit()
    return serialize(b)


# ---------- 2) MONITOR & COMPARE ----------
@app.post("/businesses/{bid}/actuals", status_code=201)
def add_actual(bid: int, data: schemas.ActualIn, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    old = db.query(models.Actual).filter_by(business_id=b.id, month_index=data.month_index).first()
    if old:
        raise HTTPException(409, "Month already recorded")
    a = models.Actual(business_id=b.id, **data.model_dump())
    db.add(a); db.commit()
    return {"id": a.id}


@app.get("/businesses/{bid}/monitor")
def monitor_view(bid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    result = monitor.compare(b, b.actuals, current_emi(b))
    result["diagnosis"] = monitor.diagnose(b, b.actuals) if result["status"] == "distress" else []
    return result


# ---------- 3) RECOVER & ADAPT ----------
@app.get("/businesses/{bid}/recover")
def recover(bid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    return {"diagnosis": monitor.diagnose(b, b.actuals), "options": monitor.recovery_options(b, current_emi(b))}


@app.post("/businesses/{bid}/twin/update")
def update_twin(bid: int, user=Depends(current_user), db: Session = Depends(get_db)):
    b = own_business(bid, user, db)
    res = monitor.recalibrate(b, b.actuals)
    if not res:
        raise HTTPException(400, "Need at least 3 months of actuals to update the twin")
    db.commit()
    return res


def serialize(b: models.Business) -> dict:
    cols = ["id", "name", "category", "village", "district", "lat", "lon", "investment", "unit_price", "base_units",
            "unit_cost", "fixed_cost", "demand_growth", "demand_volatility", "cost_volatility", "loan_amount",
            "loan_rate", "loan_tenure", "scheme", "twin_version"]
    return {c: getattr(b, c) for c in cols}
