#!/usr/bin/python
# -*- coding: utf-8 -*-

from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealVendorRoleProfile(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vendor_role_profile"
    __table_args__ = {"comment": "乙方角色画像"}

    role_type: Mapped[str] = mapped_column(String(60), index=True, comment="角色类型")
    role_name: Mapped[str] = mapped_column(String(120), comment="角色名称")
    responsibility: Mapped[str | None] = mapped_column(Text, nullable=True, comment="职责")
    kpi_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="KPI")
    risk_focus_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="风险关注")
    response_style: Mapped[str | None] = mapped_column(Text, nullable=True, comment="回应风格")


class DealTechnicalCapability(DealStatusMixin, BaseModel):
    __tablename__ = "deal_technical_capability"
    __table_args__ = {"comment": "技术能力配置"}

    capability_name: Mapped[str] = mapped_column(String(160), index=True, comment="能力名称")
    tech_stack_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="技术栈")
    support_scope_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="可承接范围")
    unsupported_scope_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="不可承接范围")
    risk_notice: Mapped[str | None] = mapped_column(Text, nullable=True, comment="风险提示")
    capability_level: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="能力等级")


class DealDeliveryCapability(DealStatusMixin, BaseModel):
    __tablename__ = "deal_delivery_capability"
    __table_args__ = {"comment": "交付能力配置"}

    capability_name: Mapped[str] = mapped_column(String(160), index=True, comment="能力名称")
    team_size: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="团队规模")
    parallel_project_limit: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="并发项目上限")
    standard_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="标准周期")
    acceptance_support_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="验收支持")
    capacity_status: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="产能状态")


class DealCostPricingModel(DealStatusMixin, BaseModel):
    __tablename__ = "deal_cost_pricing_model"
    __table_args__ = {"comment": "成本报价模型"}

    model_name: Mapped[str] = mapped_column(String(160), index=True, comment="模型名称")
    role_cost_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="角色成本")
    avg_person_day_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="平均人天成本")
    risk_factor: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="风险系数")
    min_margin_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="毛利底线")
    pricing_formula_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="报价公式")


class DealLegalRedline(DealStatusMixin, BaseModel):
    __tablename__ = "deal_legal_redline"
    __table_args__ = {"comment": "法务红线配置"}

    redline_name: Mapped[str] = mapped_column(String(160), index=True, comment="红线名称")
    redline_type: Mapped[str] = mapped_column(String(60), index=True, comment="红线类型")
    severity: Mapped[str] = mapped_column(String(40), comment="严重程度")
    trigger_condition_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="触发条件")
    exchange_condition_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="交换条件")
    must_block: Mapped[int] = mapped_column(Integer, default=0, comment="是否硬阻断")


class DealSalesConcessionStrategy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_sales_concession_strategy"
    __table_args__ = {"comment": "销售让步策略"}

    strategy_name: Mapped[str] = mapped_column(String(160), index=True, comment="策略名称")
    trigger_scene: Mapped[str | None] = mapped_column(Text, nullable=True, comment="触发场景")
    concession_type: Mapped[str] = mapped_column(String(60), index=True, comment="让步类型")
    max_concession_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="最大让步")
    exchange_required_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="交换对价")
    approval_role: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="审批角色")


class DealExecutiveDecisionPreference(DealStatusMixin, BaseModel):
    __tablename__ = "deal_executive_decision_preference"
    __table_args__ = {"comment": "总经理决策偏好"}

    preference_name: Mapped[str] = mapped_column(String(160), index=True, comment="偏好名称")
    profit_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="利润权重")
    strategic_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="战略权重")
    cashflow_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="现金流权重")
    delivery_risk_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="交付风险权重")
    brand_weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="品牌权重")
    decision_rule_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="决策规则")

