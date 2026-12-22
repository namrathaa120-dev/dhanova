"""Monitoring, distress diagnosis, recovery simulation and twin update."""
import numpy as np
from sklearn.linear_model import Ridge
from . import twin as tw


def predicted_net(t: tw.Twin, emi: float, months: int) -> np.ndarray:
    return np.median(tw.simulate(t, months=months, emi=emi), axis=0)


def compare(b, actuals, emi: float):
    acts = sorted(actuals, key=lambda a: a.month_index)
    if not acts:
        return {"rows": [], "status": "no_data", "alerts": []}
    t = tw.twin_from_business(b)
    n = max(a.month_index for a in acts)
    pred = predicted_net(t, emi, n)
    rows = []
    for a in acts:
        p = float(pred[a.month_index - 1])
        net = a.revenue - a.cost - emi
        dev = (net - p) / max(abs(p), 1.0)
        rows.append({"month": a.month_index, "actual_net": round(net), "predicted_net": round(p),
                     "deviation_pct": round(dev * 100, 1), "units": a.units_sold})
    alerts = []
    last = rows[-2:]
    if len(last) == 2 and all(r["deviation_pct"] < -20 for r in last):
        alerts.append("Net cash flow >20% below prediction for 2 consecutive months")
    if any(r["actual_net"] < 0 for r in rows[-2:]):
        alerts.append("Negative cash flow in recent months")
    status = "distress" if alerts else "healthy"
    return {"rows": rows, "status": status, "alerts": alerts}


def diagnose(b, actuals):
    acts = sorted(actuals, key=lambda a: a.month_index)[-3:]
    if not acts:
        return []
    units = np.mean([a.units_sold for a in acts])
    price = np.mean([a.revenue / a.units_sold for a in acts if a.units_sold > 0] or [b.unit_price])
    cost_per_unit = np.mean([(a.cost - b.fixed_cost) / a.units_sold for a in acts if a.units_sold > 0] or [b.unit_cost])
    causes = []
    if units < 0.85 * b.base_units:
        causes.append({"driver": "Demand", "detail": f"Sales {100*(1-units/b.base_units):.0f}% below plan", "severity": round(1 - units / b.base_units, 2)})
    if price < 0.95 * b.unit_price:
        causes.append({"driver": "Price realisation", "detail": f"Realised price {100*(1-price/b.unit_price):.0f}% below plan", "severity": round(1 - price / b.unit_price, 2)})
    if cost_per_unit > 1.1 * b.unit_cost:
        causes.append({"driver": "Input cost", "detail": f"Unit cost {100*(cost_per_unit/b.unit_cost-1):.0f}% above plan", "severity": round(cost_per_unit / b.unit_cost - 1, 2)})
    return sorted(causes, key=lambda c: -c["severity"]) or [{"driver": "None", "detail": "No major driver deviation found", "severity": 0}]


def recovery_options(b, emi: float):
    t = tw.twin_from_business(b)
    r = b.loan_rate
    remaining = max(b.loan_tenure, 1)
    principal = tw.principal_for(emi, r, remaining) if emi else 0
    opts = [
        ("Continue as is", t, emi),
        ("Cut variable cost 8%", tw.Twin(**{**t.__dict__, "unit_cost": t.unit_cost * 0.92}), emi),
        ("Raise price 5%", tw.Twin(**{**t.__dict__, "unit_price": t.unit_price * 1.05}), emi),
        ("Reduce fixed cost 15%", tw.Twin(**{**t.__dict__, "fixed_cost": t.fixed_cost * 0.85}), emi),
        ("Restructure loan: tenure x1.5", t, tw.emi_for(principal, r, int(remaining * 1.5)) if emi else 0),
    ]
    res = []
    for name, tt, e in opts:
        s = tw.summarize(tw.simulate(tt, emi=e, demand_shock=0.05))
        res.append({"option": name, "emi": round(e), "prob_negative_month": s["prob_negative_month"],
                    "expected_annual_net": s["expected_annual_net"]})
    return sorted(res, key=lambda o: (o["prob_negative_month"], -o["expected_annual_net"]))


def recalibrate(b, actuals):
    """Update the same twin from actuals: trend forecast (Ridge) blended with the old plan."""
    acts = sorted(actuals, key=lambda a: a.month_index)
    valid = [a for a in acts if a.units_sold > 0]
    if len(valid) < 3:
        return None
    X = np.array([[a.month_index] for a in valid], dtype=float)
    y = np.array([a.units_sold for a in valid])
    model = Ridge(alpha=1.0).fit(X, y)
    next_units = float(model.predict([[valid[-1].month_index + 1]])[0])
    recent = valid[-3:]
    new_cost = float(np.mean([(a.cost - b.fixed_cost) / a.units_sold for a in recent]))
    old = {"base_units": b.base_units, "unit_cost": b.unit_cost, "unit_price": b.unit_price}
    b.base_units = round(0.6 * max(next_units, 1.0) + 0.4 * b.base_units, 2)
    b.unit_cost = round(0.6 * max(new_cost, 0.0) + 0.4 * b.unit_cost, 2)
    b.unit_price = round(0.6 * float(np.mean([a.revenue / a.units_sold for a in recent])) + 0.4 * b.unit_price, 2)
    b.twin_version += 1
    return {"old": old, "new": {"base_units": b.base_units, "unit_cost": b.unit_cost, "unit_price": b.unit_price},
            "twin_version": b.twin_version}
