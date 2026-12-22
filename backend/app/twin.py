"""Business Digital Twin: Monte Carlo monthly simulation of revenue, cost and cash flow."""
from dataclasses import dataclass, replace
import numpy as np

SEASON = np.array([0.95, 0.95, 1.0, 1.05, 1.05, 1.0, 0.95, 0.95, 1.0, 1.1, 1.1, 1.0])  # mild festival/harvest pattern


@dataclass(frozen=True)
class Twin:
    unit_price: float
    base_units: float
    unit_cost: float
    fixed_cost: float
    demand_growth: float = 0.01
    demand_volatility: float = 0.15
    cost_volatility: float = 0.08


def twin_from_business(b) -> Twin:
    return Twin(b.unit_price, b.base_units, b.unit_cost, b.fixed_cost,
                b.demand_growth, b.demand_volatility, b.cost_volatility)


def simulate(t: Twin, months: int = 12, runs: int = 2000, emi: float = 0.0,
             demand_shock: float = 0.0, cost_shock: float = 0.0, seed: int = 42) -> np.ndarray:
    """Returns net cash flow matrix (runs x months) after paying EMI.
    demand_shock / cost_shock are fractions, e.g. 0.2 = demand -20% / costs +20%."""
    rng = np.random.default_rng(seed)
    m = np.arange(months)
    season = SEASON[m % 12]
    trend = (1 + t.demand_growth) ** m
    demand_noise = rng.lognormal(-t.demand_volatility ** 2 / 2, t.demand_volatility, (runs, months))
    cost_noise = rng.lognormal(-t.cost_volatility ** 2 / 2, t.cost_volatility, (runs, months))
    units = t.base_units * trend * season * demand_noise * (1 - demand_shock)
    revenue = units * t.unit_price
    cost = (units * t.unit_cost * cost_noise + t.fixed_cost) * (1 + cost_shock)
    return revenue - cost - emi


def summarize(cash: np.ndarray) -> dict:
    p10, p50, p90 = np.percentile(cash, [10, 50, 90], axis=0)
    return {
        "monthly_p10": p10.round(0).tolist(),
        "monthly_p50": p50.round(0).tolist(),
        "monthly_p90": p90.round(0).tolist(),
        "prob_negative_month": round(float((cash < 0).mean()), 4),
        "prob_negative_year": round(float((cash.sum(axis=1) < 0).mean()), 4),
        "expected_annual_net": round(float(cash.sum(axis=1).mean()), 0),
    }


def failure_boundary(t: Twin, emi: float = 0.0) -> dict:
    """Largest demand drop and cost rise (each alone) the business survives with median net cash >= 0."""
    def survives(**kw):
        return float(np.median(simulate(t, runs=600, emi=emi, **kw).sum(axis=1))) >= 0
    out = {}
    for key in ("demand_shock", "cost_shock"):
        lo, hi = 0.0, 1.0 if key == "demand_shock" else 2.0
        if not survives():
            out[key] = 0.0
            continue
        for _ in range(18):
            mid = (lo + hi) / 2
            if survives(**{key: mid}):
                lo = mid
            else:
                hi = mid
        out[key] = round(lo, 3)
    return {"max_demand_drop": out["demand_shock"], "max_cost_rise": out["cost_shock"]}


def combined_shock_test(t: Twin, emi: float = 0.0) -> list[dict]:
    scenarios = [("Base", 0, 0), ("Demand -20%", 0.2, 0), ("Costs +15%", 0, 0.15), ("Both shocks", 0.2, 0.15)]
    res = []
    for name, d, c in scenarios:
        s = summarize(simulate(t, emi=emi, demand_shock=d, cost_shock=c))
        res.append({"scenario": name, "prob_negative_month": s["prob_negative_month"],
                    "expected_annual_net": s["expected_annual_net"]})
    return res


def emi_for(principal: float, annual_rate: float, months: int) -> float:
    r = annual_rate / 1200
    if principal <= 0:
        return 0.0
    if r == 0:
        return principal / months
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def principal_for(emi: float, annual_rate: float, months: int) -> float:
    r = annual_rate / 1200
    if r == 0:
        return emi * months
    return emi * ((1 + r) ** months - 1) / (r * (1 + r) ** months)


def max_safe_emi(t: Twin, risk_tolerance: float = 0.10, seed: int = 42) -> float:
    """Reverse financing: largest EMI so that P(negative month) <= risk_tolerance in a stressed (-10% demand) case."""
    def ok(emi):
        cash = simulate(t, emi=emi, demand_shock=0.10, seed=seed, runs=1000)
        return (cash < 0).mean() <= risk_tolerance
    if not ok(0.0):
        return 0.0
    lo, hi = 0.0, max(t.base_units * t.unit_price, 1.0)
    for _ in range(20):
        mid = (lo + hi) / 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    return round(lo, 0)
