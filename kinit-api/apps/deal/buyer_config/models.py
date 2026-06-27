#!/usr/bin/python
# -*- coding: utf-8 -*-

from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealBuyerProfileTemplate(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_profile_template"
    __table_args__ = {"comment": "Buyer profile template"}

    template_name: Mapped[str] = mapped_column(String(120), index=True)
    customer_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    budget_pressure: Mapped[str | None] = mapped_column(String(60), nullable=True)
    procurement_style: Mapped[str | None] = mapped_column(String(100), nullable=True)
    decision_chain_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    pressure_preferences_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)


class DealPricePressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_price_pressure_strategy"
    __table_args__ = {"comment": "Buyer price pressure strategy"}

    strategy_name: Mapped[str] = mapped_column(String(120), index=True)
    target_discount_rate: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    pressure_script: Mapped[str | None] = mapped_column(Text, nullable=True)
    objection_points_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    vendor_counter_hint: Mapped[str | None] = mapped_column(Text, nullable=True)


class DealSchedulePressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_schedule_pressure_strategy"
    __table_args__ = {"comment": "Buyer schedule pressure strategy"}

    strategy_name: Mapped[str] = mapped_column(String(120), index=True)
    target_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    compression_method_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    risk_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class DealScopeExpansionStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_scope_expansion_strategy"
    __table_args__ = {"comment": "Buyer scope expansion strategy"}

    strategy_name: Mapped[str] = mapped_column(String(120), index=True)
    scope_items_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    hidden_requirement_pattern: Mapped[str | None] = mapped_column(Text, nullable=True)
    boundary_conflict_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class DealAcceptancePressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_acceptance_pressure_strategy"
    __table_args__ = {"comment": "Buyer acceptance pressure strategy"}

    strategy_name: Mapped[str] = mapped_column(String(120), index=True)
    acceptance_risk_type: Mapped[str] = mapped_column(String(80))
    pressure_script: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class DealPaymentPressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_payment_pressure_strategy"
    __table_args__ = {"comment": "Buyer payment pressure strategy"}

    strategy_name: Mapped[str] = mapped_column(String(120), index=True)
    payment_term_type: Mapped[str] = mapped_column(String(80))
    target_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tail_payment_rate: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    cashflow_risk_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class DealChallengeScript(DealStatusMixin, BaseModel):
    __tablename__ = "deal_challenge_script"
    __table_args__ = {"comment": "Buyer challenge script"}

    challenge_type: Mapped[str] = mapped_column(String(80), index=True)
    question_text: Mapped[str] = mapped_column(Text)
    buyer_intent: Mapped[str | None] = mapped_column(String(200), nullable=True)
    vendor_reply_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
