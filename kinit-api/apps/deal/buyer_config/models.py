#!/usr/bin/python
# -*- coding: utf-8 -*-

from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealBuyerProfileTemplate(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_profile_template"
    __table_args__ = {"comment": "甲方画像模板"}

    template_name: Mapped[str] = mapped_column(String(160), index=True, comment="模板名称")
    customer_type: Mapped[str | None] = mapped_column(String(60), nullable=True, comment="客户类型")
    budget_pressure_level: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="预算压力")
    procurement_style: Mapped[str | None] = mapped_column(Text, nullable=True, comment="采购风格")
    decision_chain_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="决策链")
    pressure_types_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="施压方式")


class DealPricePressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_price_pressure_strategy"
    __table_args__ = {"comment": "压价策略配置"}

    strategy_name: Mapped[str] = mapped_column(String(160), index=True, comment="策略名称")
    target_discount_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="目标降幅")
    pressure_script: Mapped[str | None] = mapped_column(Text, nullable=True, comment="施压话术")
    arguments_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True, comment="施压理由")
    counter_advice: Mapped[str | None] = mapped_column(Text, nullable=True, comment="乙方反制建议")


class DealSchedulePressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_schedule_pressure_strategy"
    __table_args__ = {"comment": "压周期策略配置"}

    strategy_name: Mapped[str] = mapped_column(String(160), index=True, comment="策略名称")
    target_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="目标周期")
    pressure_methods_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True, comment="压缩手段")
    delivery_risk_notice: Mapped[str | None] = mapped_column(Text, nullable=True, comment="交付风险")
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="反制条件")


class DealScopeExpansionStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_scope_expansion_strategy"
    __table_args__ = {"comment": "扩范围策略配置"}

    strategy_name: Mapped[str] = mapped_column(String(160), index=True, comment="策略名称")
    expansion_items_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="新增范围")
    hidden_requirement_notice: Mapped[str | None] = mapped_column(Text, nullable=True, comment="隐藏需求提示")
    boundary_conflict: Mapped[str | None] = mapped_column(Text, nullable=True, comment="边界冲突")
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="反制条件")


class DealAcceptancePressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_acceptance_pressure_strategy"
    __table_args__ = {"comment": "验收施压策略"}

    strategy_name: Mapped[str] = mapped_column(String(160), index=True, comment="策略名称")
    acceptance_pattern: Mapped[str] = mapped_column(String(80), comment="验收模式")
    pressure_script: Mapped[str | None] = mapped_column(Text, nullable=True, comment="施压话术")
    risk_notice: Mapped[str | None] = mapped_column(Text, nullable=True, comment="风险提示")
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="反制条件")


class DealPaymentPressureStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_payment_pressure_strategy"
    __table_args__ = {"comment": "付款施压策略"}

    strategy_name: Mapped[str] = mapped_column(String(160), index=True, comment="策略名称")
    payment_pattern: Mapped[str] = mapped_column(String(80), comment="付款模式")
    target_tail_days: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="目标尾款账期")
    target_tail_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="目标尾款比例")
    risk_notice: Mapped[str | None] = mapped_column(Text, nullable=True, comment="风险提示")
    counter_condition_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="反制条件")


class DealChallengeScript(DealStatusMixin, BaseModel):
    __tablename__ = "deal_challenge_script"
    __table_args__ = {"comment": "质疑话术库"}

    challenge_type: Mapped[str] = mapped_column(String(80), index=True, comment="质疑类型")
    script_text: Mapped[str] = mapped_column(Text, comment="质疑话术")
    intent: Mapped[str | None] = mapped_column(Text, nullable=True, comment="甲方意图")
    recommended_response: Mapped[str | None] = mapped_column(Text, nullable=True, comment="推荐回应")
    risk_level: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="风险等级")
    tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="标签")
