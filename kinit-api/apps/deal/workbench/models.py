#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealOpportunityProject(DealStatusMixin, BaseModel):
    __tablename__ = "deal_opportunity_project"
    __table_args__ = {"comment": "Deal opportunity project"}

    project_name: Mapped[str] = mapped_column(String(160), index=True)
    customer_name: Mapped[str] = mapped_column(String(160), index=True)
    customer_industry: Mapped[str | None] = mapped_column(String(80), nullable=True)
    customer_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    budget_range: Mapped[str | None] = mapped_column(String(80), nullable=True)
    expected_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    expected_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    project_stage: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    source_channel: Mapped[str | None] = mapped_column(String(80), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)


class DealWorkbenchArchive(DealStatusMixin, BaseModel):
    __tablename__ = "deal_workbench_archive"
    __table_args__ = {"comment": "Workbench negotiation archive"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    archive_name: Mapped[str] = mapped_column(String(160), index=True)
    archive_desc: Mapped[str | None] = mapped_column(Text, nullable=True)
    project_stage: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    snapshot_json: Mapped[dict | list] = mapped_column(JSON)
    row_counts_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    archive_status: Mapped[str] = mapped_column(String(40), default="saved", index=True)


class DealAgentRunTask(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_run_task"
    __table_args__ = {"comment": "Agent run task"}

    run_code: Mapped[str | None] = mapped_column(String(80), nullable=True, unique=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    agent_type: Mapped[str] = mapped_column(String(60), index=True)
    agent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    scenario: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    runtime_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    task_status: Mapped[str] = mapped_column(String(40), default="pending")
    input_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    output_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    mock_result_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    final_output_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    stream_enabled: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealAgentRunEvent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_run_event"
    __table_args__ = {"comment": "Agent runtime event log"}

    run_id: Mapped[int] = mapped_column(Integer, index=True)
    run_code: Mapped[str] = mapped_column(String(80), index=True)
    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(40), index=True)
    node_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    sequence: Mapped[int] = mapped_column(Integer, default=0)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    happened_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealRagRun(DealStatusMixin, BaseModel):
    __tablename__ = "deal_rag_run"
    __table_args__ = {"comment": "Agent RAG retrieval run"}

    run_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    run_code: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    query_text: Mapped[str] = mapped_column(String(500))
    collection_ids_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    hits_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retrieval_backend: Mapped[str] = mapped_column(String(60), default="redis_kv_mysql_fallback")


class DealSolutionBaseline(DealStatusMixin, BaseModel):
    __tablename__ = "deal_solution_baseline"
    __table_args__ = {"comment": "Solution and baseline"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    quote_floor: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    quote_target: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    cycle_floor_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    scope_boundary_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    payment_baseline_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    acceptance_baseline_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    legal_redline_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    version: Mapped[str] = mapped_column(String(40), default="v1")


class DealVendorInitialAssessment(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vendor_initial_assessment"
    __table_args__ = {"comment": "Vendor initial assessment"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    technical_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    delivery_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    finance_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    legal_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    sales_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    executive_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    assessment_status: Mapped[str] = mapped_column(String(40), default="mocked")


class DealBuyerPressureTest(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_pressure_test"
    __table_args__ = {"comment": "Buyer pressure test"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    buyer_profile_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pressure_types_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    pressure_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    test_status: Mapped[str] = mapped_column(String(40), default="mocked")


class DealUserIntervention(DealStatusMixin, BaseModel):
    __tablename__ = "deal_user_intervention"
    __table_args__ = {"comment": "User intervention"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    round_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    intervention_type: Mapped[str] = mapped_column(String(60), index=True)
    buyer_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_changes_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    selected_strategy: Mapped[str | None] = mapped_column(String(80), nullable=True)
    edited_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    operator_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class DealConfrontationRound(DealStatusMixin, BaseModel):
    __tablename__ = "deal_confrontation_round"
    __table_args__ = {"comment": "Confrontation round"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    round_no: Mapped[int] = mapped_column(Integer)
    pressure_type: Mapped[str] = mapped_column(String(60), index=True)
    buyer_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    advisor_suggestion_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    user_strategy: Mapped[str | None] = mapped_column(String(80), nullable=True)
    external_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    round_result: Mapped[str | None] = mapped_column(String(80), nullable=True)
    risk_delta_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class DealFinalCommunicationScript(DealStatusMixin, BaseModel):
    __tablename__ = "deal_final_communication_script"
    __table_args__ = {"comment": "Final communication script"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    script_type: Mapped[str] = mapped_column(String(60), index=True)
    content: Mapped[str] = mapped_column(Text)
    tone: Mapped[str | None] = mapped_column(String(60), nullable=True)
    must_not_commit_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    alternative_scripts_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    version: Mapped[str] = mapped_column(String(40), default="v1")


class DealIntakeDecisionReport(DealStatusMixin, BaseModel):
    __tablename__ = "deal_intake_decision_report"
    __table_args__ = {"comment": "Intake decision report"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    decision: Mapped[str] = mapped_column(String(60), index=True)
    decision_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    pricing_strategy_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    concession_path_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    risk_redlines_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    communication_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    report_ref: Mapped[str | None] = mapped_column(String(240), nullable=True)


class DealAgentTraceIndex(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_trace_index"
    __table_args__ = {"comment": "Agent trace index"}

    project_id: Mapped[int] = mapped_column(Integer, index=True)
    round_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    agent_run_task_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    trace_type: Mapped[str] = mapped_column(String(60), index=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    mongo_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    related_entity_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    related_entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
