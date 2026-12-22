"""Local market intelligence.
Demo provider: derives demand from population, competition and local price.
Replace `price_trend` with a live mandi/weather API call (e.g. data.gov.in Agmarknet) for production."""

PER_CAPITA_MONTHLY_UNITS = {  # rough default consumption (units/person/month) per category - editable assumptions
    "dairy": 12.0, "grocery": 6.0, "tailoring": 0.15, "poultry": 2.0, "bakery": 4.0, "vegetables": 9.0,
}


def price_trend(category: str, district: str) -> float:
    """Placeholder monthly price drift (fraction). Hook for mandi API."""
    return 0.004


def analyze(category: str, district: str, population: int, competitors: int, local_price: float) -> dict:
    per_cap = PER_CAPITA_MONTHLY_UNITS.get(category.lower(), 3.0)
    market_units = population * per_cap
    share = 1.0 / (1 + competitors)            # fair share vs. existing sellers
    captured = market_units * share * 0.6       # 60%: realistic ramp-up of a new entrant
    saturation = competitors / max(population / 1000, 1)
    verdict = "Good" if saturation < 0.5 else "Moderate" if saturation < 1.5 else "Crowded"
    return {
        "category": category, "district": district,
        "estimated_market_units_per_month": round(market_units),
        "expected_units_per_month": round(captured),
        "competitors_per_1000_people": round(saturation, 2),
        "feasibility": verdict,
        "price_trend_monthly": price_trend(category, district),
        "suggested_price": local_price,
        "note": "Estimates use default consumption assumptions; plug in mandi/weather APIs for live data.",
    }
