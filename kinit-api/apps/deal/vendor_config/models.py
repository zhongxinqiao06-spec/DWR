#!/usr/bin/python
# -*- coding: utf-8 -*-

from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealVendorRoleProfile(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vendor_role_profile"
    __table_args__ = {"comment": "Vendor-side role profile"}

    role_type: Mapped[str] = mapped_column(String(40), index=True)
    role_name: Mapped[str] = mapped_column(String(80))
    responsibility: Mapped[str | None] = mapped_column(Text, nullable=True)
    kpi_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    risk_focus_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    speech_style: Mapped[str | None] = mapped_column(String(200), nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealTechnicalCapability(DealStatusMixin, BaseModel):
    __tablename__ = "deal_technical_capability"
    __table_args__ = {"comment": "Vendor technical capability"}

    capability_name: Mapped[str] = mapped_column(String(120), index=True)
    tech_stack_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    supported_scope_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    unsupported_scope_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    risk_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    level: Mapped[str | None] = mapped_column(String(40), nullable=True)


class DealDeliveryCapability(DealStatusMixin, BaseModel):
    __tablename__ = "deal_delivery_capability"
    __table_args__ = {"comment": "Vendor delivery capability"}

    team_type: Mapped[str] = mapped_column(String(80), index=True)
    available_people: Mapped[int | None] = mapped_column(Integer, nullable=True)
    parallel_project_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    standard_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    acceptance_support_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    capacity_status: Mapped[str | None] = mapped_column(String(40), nullable=True)


class DealCostPricingModel(DealStatusMixin, BaseModel):
    __tablename__ = "deal_cost_pricing_model"
    __table_args__ = {"comment": "Vendor cost pricing model"}

    model_name: Mapped[str] = mapped_column(String(120), index=True)
    cost_items_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    person_day_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    risk_factor: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    min_margin_rate: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    quote_formula_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealLegalRedline(DealStatusMixin, BaseModel):
    __tablename__ = "deal_legal_redline"
    __table_args__ = {"comment": "Vendor legal redline"}

    redline_name: Mapped[str] = mapped_column(String(120), index=True)
    redline_type: Mapped[str] = mapped_column(String(40), index=True)
    severity: Mapped[str] = mapped_column(String(40))
    trigger_condition_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    exchange_condition_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    must_escalate: Mapped[int] = mapped_column(Integer, default=0)


class DealSalesConcessionStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_sales_concession_strategy"
    __table_args__ = {"comment": "Vendor sales concession strategy"}

    strategy_name: Mapped[str] = mapped_column(String(120), index=True)
    scenario: Mapped[str | None] = mapped_column(String(120), nullable=True)
    concession_type: Mapped[str] = mapped_column(String(40), index=True)
    max_concession_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    required_exchange_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    approval_level: Mapped[str | None] = mapped_column(String(40), nullable=True)


class DealExecutiveDecisionPreference(DealStatusMixin, BaseModel):
    __tablename__ = "deal_executive_decision_preference"
    __table_args__ = {"comment": "Executive decision preference"}

    preference_name: Mapped[str] = mapped_column(String(120), index=True)
    profit_weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    strategic_customer_weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    cashflow_weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    delivery_risk_weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    brand_weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    decision_rule_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
