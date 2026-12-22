from datetime import datetime
from sqlalchemy import String, Integer, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    pw_hash: Mapped[str] = mapped_column(String(255))
    businesses: Mapped[list["Business"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Business(Base):
    """The 'digital twin' parameters live on this row and are re-calibrated from actuals."""
    __tablename__ = "businesses"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))  # dairy, tailoring, grocery, poultry...
    village: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(100))
    lat: Mapped[float] = mapped_column(Float, default=0.0)
    lon: Mapped[float] = mapped_column(Float, default=0.0)
    investment: Mapped[float] = mapped_column(Float)          # capital needed (Rs)
    unit_price: Mapped[float] = mapped_column(Float)          # Rs per unit
    base_units: Mapped[float] = mapped_column(Float)          # expected units / month
    unit_cost: Mapped[float] = mapped_column(Float)           # variable cost per unit
    fixed_cost: Mapped[float] = mapped_column(Float)          # monthly fixed cost
    demand_growth: Mapped[float] = mapped_column(Float, default=0.01)   # monthly
    demand_volatility: Mapped[float] = mapped_column(Float, default=0.15)
    cost_volatility: Mapped[float] = mapped_column(Float, default=0.08)
    loan_amount: Mapped[float] = mapped_column(Float, default=0.0)
    loan_rate: Mapped[float] = mapped_column(Float, default=0.0)        # annual %
    loan_tenure: Mapped[int] = mapped_column(Integer, default=0)        # months
    scheme: Mapped[str] = mapped_column(String(80), default="")
    twin_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    owner: Mapped[User] = relationship(back_populates="businesses")
    actuals: Mapped[list["Actual"]] = relationship(back_populates="business", cascade="all, delete-orphan")


class Actual(Base):
    __tablename__ = "actuals"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    month_index: Mapped[int] = mapped_column(Integer)   # 1 = first month of operation
    units_sold: Mapped[float] = mapped_column(Float)
    revenue: Mapped[float] = mapped_column(Float)
    cost: Mapped[float] = mapped_column(Float)
    note: Mapped[str] = mapped_column(Text, default="")
    business: Mapped[Business] = relationship(back_populates="actuals")
