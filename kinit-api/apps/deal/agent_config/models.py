#!/usr/bin/python
# -*- coding: utf-8 -*-

from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealPromptTemplate(DealStatusMixin, BaseModel):
    __tablename__ = "deal_prompt_template"
    __table_args__ = {"comment": "Prompt 模板管理"}

    template_name: Mapped[str] = mapped_column(String(160), index=True, comment="模板名称")
    template_type: Mapped[str] = mapped_column(String(80), index=True, comment="模板类型")
    version: Mapped[str] = mapped_column(String(40), default="v1", comment="版本")
    prompt_text: Mapped[str] = mapped_column(Text, comment="Prompt 内容")
    input_schema_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="输入 Schema")


class DealToolPermission(DealStatusMixin, BaseModel):
    __tablename__ = "deal_tool_permission"
    __table_args__ = {"comment": "Agent 工具权限配置"}

    tool_code: Mapped[str] = mapped_column(String(100), index=True, comment="工具编码")
    tool_name: Mapped[str] = mapped_column(String(160), comment="工具名称")
    agent_type: Mapped[str] = mapped_column(String(80), index=True, comment="Agent 类型")
    permission_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="权限配置")


class DealModelParamConfig(DealStatusMixin, BaseModel):
    __tablename__ = "deal_model_param_config"
    __table_args__ = {"comment": "模型参数配置"}

    config_name: Mapped[str] = mapped_column(String(160), index=True, comment="配置名称")
    model_name: Mapped[str] = mapped_column(String(120), comment="模型名")
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True, comment="温度")
    max_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="最大输出长度")
    timeout_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="超时秒数")
    retry_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="重试次数")
    extra_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="扩展配置")


class DealOutputSchemaConfig(DealStatusMixin, BaseModel):
    __tablename__ = "deal_output_schema_config"
    __table_args__ = {"comment": "输出 Schema 配置"}

    schema_name: Mapped[str] = mapped_column(String(160), index=True, comment="Schema 名称")
    schema_type: Mapped[str] = mapped_column(String(80), index=True, comment="Schema 类型")
    version: Mapped[str] = mapped_column(String(40), default="v1", comment="版本")
    schema_json: Mapped[dict] = mapped_column(JSON, comment="Schema")
    example_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True, comment="示例")


class DealVendorAdvisorAgent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vendor_advisor_agent"
    __table_args__ = {"comment": "乙方顾问 Agent"}

    agent_name: Mapped[str] = mapped_column(String(160), index=True, comment="Agent 名称")
    role_type: Mapped[str] = mapped_column(String(80), index=True, comment="乙方角色类型")
    role_profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="角色画像ID")
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Prompt 模板ID")
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="模型参数ID")
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="输出 Schema ID")
    tool_permission_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="工具权限ID")


class DealBuyerOpponentAgent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_opponent_agent"
    __table_args__ = {"comment": "甲方对抗 Agent"}

    agent_name: Mapped[str] = mapped_column(String(160), index=True, comment="Agent 名称")
    buyer_profile_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="甲方画像模板ID")
    pressure_types_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="压力类型")
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Prompt 模板ID")
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="模型参数ID")
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="输出 Schema ID")
    tool_permission_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="工具权限ID")


class DealReviewAgent(DealStatusMixin, BaseModel):
    __tablename__ = "deal_review_agent"
    __table_args__ = {"comment": "裁判复盘 Agent"}

    agent_name: Mapped[str] = mapped_column(String(160), index=True, comment="Agent 名称")
    review_dimensions_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="复盘维度")
    prompt_template_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Prompt 模板ID")
    model_param_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="模型参数ID")
    output_schema_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="输出 Schema ID")
    tool_permission_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="工具权限ID")

