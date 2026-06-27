#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealAgentRunTask(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_run_task"
    __table_args__ = {"comment": "Agent 运行任务"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    agent_type: Mapped[str] = mapped_column(String(80), index=True, comment="Agent 类型")
    agent_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Agent ID")
    task_type: Mapped[str] = mapped_column(String(80), index=True, comment="任务类型")
    task_status: Mapped[str] = mapped_column(String(40), default="mocked", comment="任务状态")
    input_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="输入引用")
    output_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="输出引用")
    result_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="结果")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="开始时间")
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="完成时间")


class DealSolutionBaseline(DealStatusMixin, BaseModel):
    __tablename__ = "deal_solution_baseline"
    __table_args__ = {"comment": "方案与底线管理"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    min_acceptable_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="最低可接受报价")
    target_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="目标报价")
    min_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="最短周期")
    scope_boundary_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="范围边界")
    payment_baseline_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="付款底线")
    acceptance_baseline_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="验收底线")
    legal_baseline_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="法务底线")
    version: Mapped[str] = mapped_column(String(40), default="v1", comment="版本")


class DealVendorInitialAssessment(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vendor_initial_assessment"
    __table_args__ = {"comment": "乙方初评"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    technical_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="技术评估")
    delivery_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="交付评估")
    finance_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="财务评估")
    legal_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="法务评估")
    sales_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="销售评估")
    executive_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="总经理评估")
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True, comment="综合评分")
    source: Mapped[str] = mapped_column(String(40), default="mocked", comment="来源")


class DealBuyerPressureTest(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_pressure_test"
    __table_args__ = {"comment": "甲方压力测试"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    price_pressure_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="压价")
    schedule_pressure_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="压周期")
    scope_pressure_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="扩范围")
    acceptance_pressure_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="验收施压")
    payment_pressure_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="付款施压")
    challenge_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="质疑报价")
    pressure_level: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="压力等级")
    source: Mapped[str] = mapped_column(String(40), default="mocked", comment="来源")


class DealUserIntervention(DealStatusMixin, BaseModel):
    __tablename__ = "deal_user_intervention"
    __table_args__ = {"comment": "用户介入面板记录"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    round_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, comment="回合ID")
    intervention_type: Mapped[str] = mapped_column(String(80), index=True, comment="介入类型")
    buyer_feedback: Mapped[str | None] = mapped_column(Text, nullable=True, comment="甲方反馈")
    baseline_patch_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="底线修改")
    selected_strategy: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="选择策略")
    reply_draft: Mapped[str | None] = mapped_column(Text, nullable=True, comment="外发回复草稿")


class DealConfrontationRound(DealStatusMixin, BaseModel):
    __tablename__ = "deal_confrontation_round"
    __table_args__ = {"comment": "对抗回合记录"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    round_no: Mapped[int] = mapped_column(Integer, comment="回合号")
    pressure_type: Mapped[str] = mapped_column(String(80), index=True, comment="压力类型")
    buyer_message: Mapped[str | None] = mapped_column(Text, nullable=True, comment="甲方动作")
    advisor_suggestion_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="乙方顾问建议")
    user_strategy: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="用户策略")
    external_reply: Mapped[str | None] = mapped_column(Text, nullable=True, comment="对外回复")
    round_result: Mapped[str | None] = mapped_column(String(120), nullable=True, comment="回合结果")
    risk_delta_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="风险变化")


class DealFinalCommunicationScript(DealStatusMixin, BaseModel):
    __tablename__ = "deal_final_communication_script"
    __table_args__ = {"comment": "最终沟通话术"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    script_type: Mapped[str] = mapped_column(String(80), index=True, comment="话术类型")
    content: Mapped[str] = mapped_column(Text, comment="内容")
    tone: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="语气")
    redlines_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="风险红线")
    alternatives_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True, comment="替代方案")
    version: Mapped[str] = mapped_column(String(40), default="v1", comment="版本")


class DealIntakeDecisionReport(DealStatusMixin, BaseModel):
    __tablename__ = "deal_intake_decision_report"
    __table_args__ = {"comment": "项目接单决策报告"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    decision: Mapped[str] = mapped_column(String(80), index=True, comment="接单建议")
    decision_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True, comment="决策分")
    pricing_strategy_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="报价策略")
    concession_path_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="让步路径")
    risk_redlines_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True, comment="风险红线")
    communication_summary: Mapped[str | None] = mapped_column(Text, nullable=True, comment="沟通摘要")
    report_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="报告引用")


class DealAgentTraceIndex(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_trace_index"
    __table_args__ = {"comment": "Agent Trace 索引"}

    project_id: Mapped[int] = mapped_column(Integer, index=True, comment="项目ID")
    round_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, comment="回合ID")
    agent_run_task_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, comment="任务ID")
    trace_type: Mapped[str] = mapped_column(String(80), index=True, comment="Trace 类型")
    summary: Mapped[str | None] = mapped_column(Text, nullable=True, comment="摘要")
    trace_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="Trace 引用")
    related_table: Mapped[str | None] = mapped_column(String(120), nullable=True, comment="关联表")
    related_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="关联ID")
