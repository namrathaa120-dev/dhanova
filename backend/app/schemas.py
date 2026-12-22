from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=2)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6)


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    token: str
    name: str


class BusinessIn(BaseModel):
    name: str
    category: str
    village: str
    district: str
    lat: float = 0.0
    lon: float = 0.0
    investment: float = Field(gt=0)
    unit_price: float = Field(gt=0)
    base_units: float = Field(gt=0)
    unit_cost: float = Field(ge=0)
    fixed_cost: float = Field(ge=0)
    demand_growth: float = 0.01
    demand_volatility: float = Field(0.15, ge=0, le=1)
    cost_volatility: float = Field(0.08, ge=0, le=1)


class ActualIn(BaseModel):
    month_index: int = Field(ge=1)
    units_sold: float = Field(ge=0)
    revenue: float = Field(ge=0)
    cost: float = Field(ge=0)
    note: str = ""


class MarketIn(BaseModel):
    category: str
    district: str
    population_nearby: int = Field(gt=0)
    competitors_nearby: int = Field(ge=0)
    local_price: float = Field(gt=0)


class LoanIn(BaseModel):
    risk_tolerance: float = Field(0.10, gt=0, lt=0.5)
    tenure_months: int = Field(36, ge=6, le=120)
