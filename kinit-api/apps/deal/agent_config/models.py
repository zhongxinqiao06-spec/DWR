#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from decimal import Decimal

from db.db_base import BaseModel

from sqlalchemy import JSON, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealPromptTemplate(DealStatusMixin, BaseModel):
    __tablename__ = "deal_prompt_template"
    __table_args__ = {"comment": "Agent prompt template"}

    template_name: Mapped[str] = mapped_column(String(120), index=True)
    template_type: Mapped[str] = mapped_column(String(60), index=True)
    version: Mapped[str] = mapped_column(String(40), default="v1")
    content: Mapped[str] = mapped_column(Text)
    variables_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealToolPermission(DealStatusMixin, BaseModel):
    __tablename__ = "deal_tool_permission"
    __table_args__ = {"comment": "Agent tool permission"}

    tool_name: Mapped[str] = mapped_column(String(120))
    tool_type: Mapped[str] = mapped_column(String(60), index=True)
    permission_scope: Mapped[str] = mapped_column(String(120), index=True)
    config_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealModelParamConfig(DealStatusMixin, BaseModel):
    __tablename__ = "deal_model_param_config"
    __table_args__ = {"comment": "Agent model param config"}

    config_name: Mapped[str] = mapped_column(String(120), index=True)
    model_name: Mapped[str] = mapped_column(String(120))
    model_deployment_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    max_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timeout_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retry_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extra_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class DealOutputSchemaConfig(DealStatusMixin, BaseModel):
    __tablename__ = "deal_output_schema_config"
    __table_args__ = {"comment": "Agent output schema config"}

    schema_name: Mapped[str] = mapped_column(String(120), index=True)
    schema_type: Mapped[str] = mapped_column(String(60), index=True)
    version: Mapped[str] = mapped_column(String(40), default="v1")
    schema_json: Mapped[dict] = mapped_column(JSON)
    example_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealVendorAdvisorAgent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vendor_advisor_agent"
    __table_args__ = {"comment": "Vendor advisor agent config"}

    agent_name: Mapped[str] = mapped_column(String(120), index=True)
    advisor_type: Mapped[str] = mapped_column(String(40), index=True)
    role_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    runtime_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    is_primary: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealBuyerOpponentAgent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_opponent_agent"
    __table_args__ = {"comment": "Buyer opponent agent config"}

    agent_name: Mapped[str] = mapped_column(String(120), index=True)
    buyer_profile_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pressure_types_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    runtime_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    is_primary: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealReviewAgent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_review_agent"
    __table_args__ = {"comment": "Review agent config"}

    agent_name: Mapped[str] = mapped_column(String(120), index=True)
    review_dimensions_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    runtime_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealModelProvider(DealStatusMixin, BaseModel):
    __tablename__ = "deal_model_provider"
    __table_args__ = {"comment": "Agent model provider"}

    provider_code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    provider_name: Mapped[str] = mapped_column(String(120))
    provider_type: Mapped[str] = mapped_column(String(40), index=True)
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    auth_type: Mapped[str] = mapped_column(String(40), default="bearer")
    headers_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)
    health_status: Mapped[str] = mapped_column(String(40), default="unknown")
    last_health_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealModelApiKey(DealStatusMixin, BaseModel):
    __tablename__ = "deal_model_api_key"
    __table_args__ = {"comment": "Agent model API key"}

    provider_id: Mapped[int] = mapped_column(Integer, index=True)
    key_name: Mapped[str] = mapped_column(String(120))
    key_prefix: Mapped[str | None] = mapped_column(String(32), nullable=True)
    key_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    key_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    env_var_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealModelDeployment(DealStatusMixin, BaseModel):
    __tablename__ = "deal_model_deployment"
    __table_args__ = {"comment": "Agent model deployment"}

    model_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    provider_id: Mapped[int] = mapped_column(Integer, index=True)
    api_key_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    model_name: Mapped[str] = mapped_column(String(120))
    model_type: Mapped[str] = mapped_column(String(40), default="chat")
    model_icon_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    supports_stream: Mapped[int] = mapped_column(Integer, default=1)
    supports_tool_call: Mapped[int] = mapped_column(Integer, default=0)
    supports_json_mode: Mapped[int] = mapped_column(Integer, default=0)
    context_window: Mapped[int | None] = mapped_column(Integer, nullable=True)


class DealSkillDefinition(DealStatusMixin, BaseModel):
    __tablename__ = "deal_skill_definition"
    __table_args__ = {"comment": "Agent runtime skill definition"}

    skill_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    skill_name: Mapped[str] = mapped_column(String(120))
    skill_type: Mapped[str] = mapped_column(String(40), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_schema_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_schema_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealSkillDag(DealStatusMixin, BaseModel):
    __tablename__ = "deal_skill_dag"
    __table_args__ = {"comment": "Agent runtime skill DAG"}

    dag_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    dag_name: Mapped[str] = mapped_column(String(120))
    agent_camp: Mapped[str] = mapped_column(String(40), default="shared", index=True)
    scenario: Mapped[str] = mapped_column(String(80), default="general", index=True)
    graph_json: Mapped[dict] = mapped_column(JSON)
    enabled: Mapped[int] = mapped_column(Integer, default=1)
    version: Mapped[str] = mapped_column(String(40), default="v1")


class DealMcpServer(DealStatusMixin, BaseModel):
    __tablename__ = "deal_mcp_server"
    __table_args__ = {"comment": "Agent MCP server registry"}

    server_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    server_name: Mapped[str] = mapped_column(String(120))
    transport: Mapped[str] = mapped_column(String(40), default="builtin")
    endpoint: Mapped[str | None] = mapped_column(String(500), nullable=True)
    command: Mapped[str | None] = mapped_column(String(500), nullable=True)
    env_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    auth_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)
    health_status: Mapped[str] = mapped_column(String(40), default="unknown")


class DealMcpTool(DealStatusMixin, BaseModel):
    __tablename__ = "deal_mcp_tool"
    __table_args__ = {"comment": "Agent MCP tool registry"}

    server_id: Mapped[int] = mapped_column(Integer, index=True)
    tool_code: Mapped[str] = mapped_column(String(100), index=True)
    tool_name: Mapped[str] = mapped_column(String(120))
    tool_type: Mapped[str] = mapped_column(String(40), default="builtin", index=True)
    risk_level: Mapped[str] = mapped_column(String(40), default="low")
    input_schema_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_schema_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealMcpPolicy(DealStatusMixin, BaseModel):
    __tablename__ = "deal_mcp_policy"
    __table_args__ = {"comment": "Agent MCP permission policy"}

    policy_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    policy_name: Mapped[str] = mapped_column(String(120))
    agent_camp: Mapped[str] = mapped_column(String(40), default="shared", index=True)
    allowed_tool_codes_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    denied_tool_codes_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    max_risk_level: Mapped[str] = mapped_column(String(40), default="medium")
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealRagProfile(DealStatusMixin, BaseModel):
    __tablename__ = "deal_rag_profile"
    __table_args__ = {"comment": "Agent RAG scheduling profile"}

    profile_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    profile_name: Mapped[str] = mapped_column(String(120))
    collection_ids_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    top_k: Mapped[int] = mapped_column(Integer, default=5)
    query_rewrite_model_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rerank_model_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prompt_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealCampProfile(DealStatusMixin, BaseModel):
    __tablename__ = "deal_camp_profile"
    __table_args__ = {"comment": "Camp-level generated profile version"}

    camp: Mapped[str] = mapped_column(String(40), index=True)
    profile_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    profile_name: Mapped[str] = mapped_column(String(120))
    version: Mapped[str] = mapped_column(String(40), default="v1")
    source_digest: Mapped[str | None] = mapped_column(String(128), nullable=True)
    profile_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    profile_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealCampProfileDataScope(DealStatusMixin, BaseModel):
    __tablename__ = "deal_camp_profile_data_scope"
    __table_args__ = {"comment": "Data assets visible to a camp profile"}

    profile_id: Mapped[int] = mapped_column(Integer, index=True)
    source_type: Mapped[str] = mapped_column(String(80), index=True)
    source_id: Mapped[int] = mapped_column(Integer, index=True)
    purpose: Mapped[str | None] = mapped_column(String(80), nullable=True)
    required: Mapped[int] = mapped_column(Integer, default=0)
    weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True)
    config_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealRoleProfileSnapshot(DealStatusMixin, BaseModel):
    __tablename__ = "deal_role_profile_snapshot"
    __table_args__ = {"comment": "Generated role profile snapshot under a camp profile"}

    profile_id: Mapped[int] = mapped_column(Integer, index=True)
    camp: Mapped[str] = mapped_column(String(40), index=True)
    role_code: Mapped[str] = mapped_column(String(80), index=True)
    role_name: Mapped[str] = mapped_column(String(120))
    role_type: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    profile_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    profile_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    source_digest: Mapped[str | None] = mapped_column(String(128), nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealProfileGenerationRun(DealStatusMixin, BaseModel):
    __tablename__ = "deal_profile_generation_run"
    __table_args__ = {"comment": "Camp profile generation run"}

    profile_id: Mapped[int] = mapped_column(Integer, index=True)
    camp: Mapped[str] = mapped_column(String(40), index=True)
    run_code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    run_status: Mapped[str] = mapped_column(String(40), default="pending", index=True)
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    input_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    output_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealAgentOrchestrationBinding(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_orchestration_binding"
    __table_args__ = {"comment": "Camp profile selected by Agent orchestration"}

    camp: Mapped[str] = mapped_column(String(40), index=True)
    camp_profile_id: Mapped[int] = mapped_column(Integer, index=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealAgentRuntimeProfile(DealStatusMixin, BaseModel):
    __tablename__ = "deal_agent_runtime_profile"
    __table_args__ = {"comment": "Reusable Agent runtime profile"}

    profile_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    profile_name: Mapped[str] = mapped_column(String(120))
    agent_camp: Mapped[str] = mapped_column(String(40), default="shared", index=True)
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    skill_dag_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rag_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mcp_policy_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    runtime_config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)
