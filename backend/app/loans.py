"""Indicative credit schemes. Figures are approximate demo data - verify with the bank before use."""
SCHEMES = [
    {"name": "PM SVANidhi", "max_amount": 50_000, "rate": 8.0, "max_tenure": 36, "for": "street vendors / micro"},
    {"name": "PMMY Shishu", "max_amount": 50_000, "rate": 10.0, "max_tenure": 60, "for": "micro enterprises"},
    {"name": "PMMY Kishore", "max_amount": 500_000, "rate": 11.0, "max_tenure": 60, "for": "growing small business"},
    {"name": "PMMY Tarun", "max_amount": 1_000_000, "rate": 12.0, "max_tenure": 84, "for": "established small business"},
    {"name": "Kisan Credit Card", "max_amount": 300_000, "rate": 7.0, "max_tenure": 12, "for": "farm-linked activity (dairy, poultry)"},
]


def recommend(safe_emi: float, needed: float, tenure: int, category: str):
    """Rank schemes by how much each can lend while keeping EMI within the safe limit."""
    from .twin import principal_for, emi_for
    options = []
    for s in SCHEMES:
        if s["name"] == "Kisan Credit Card" and category.lower() not in ("dairy", "poultry", "vegetables"):
            continue
        t = min(tenure, s["max_tenure"])
        amt = min(principal_for(safe_emi, s["rate"], t), s["max_amount"], needed)
        options.append({**s, "eligible_amount": round(amt), "tenure": t,
                        "emi": round(emi_for(amt, s["rate"], t))})
    options.sort(key=lambda o: (-o["eligible_amount"], o["rate"]))
    return options
