#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealRequirement(DealStatusMixin, BaseModel):
    __tablename__ = "deal_requirement"
    __table_args__ = {"comment": "Deal requirement workspace"}

    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    requirement_code: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    requirement_title: Mapped[str] = mapped_column(String(200), index=True)
    buyer_name: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    business_scenario: Mapped[str | None] = mapped_column(String(160), nullable=True)
    budget_range: Mapped[str | None] = mapped_column(String(80), nullable=True)
    priority: Mapped[str | None] = mapped_column(String(40), nullable=True)
    requirement_status: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    scope_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    pain_points_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    stakeholders_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True)


class DealProjectMaterial(DealStatusMixin, BaseModel):
    __tablename__ = "deal_project_material"
    __table_args__ = {"comment": "Deal project material library"}

    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    requirement_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    material_category: Mapped[str] = mapped_column(String(40), default="requirement_file", index=True)
    material_type: Mapped[str] = mapped_column(String(40), index=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    source_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    communication_channel: Mapped[str | None] = mapped_column(String(80), nullable=True)
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    participants_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    evidence_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    bucket: Mapped[str | None] = mapped_column(String(80), nullable=True)
    object_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    parse_status: Mapped[str] = mapped_column(String(40), default="pending")
    parsed_text_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True)


class DealMaterialParseRecord(DealStatusMixin, BaseModel):
    __tablename__ = "deal_material_parse_record"
    __table_args__ = {"comment": "Deal material parse record"}

    material_id: Mapped[int] = mapped_column(Integer, index=True)
    parser_type: Mapped[str] = mapped_column(String(40))
    parse_status: Mapped[str] = mapped_column(String(40), default="pending")
    paragraph_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    text_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    result_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)


class DealCrawlerSource(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_source"
    __table_args__ = {"comment": "Deal crawler source"}

    name: Mapped[str] = mapped_column(String(120), index=True)
    source_type: Mapped[str] = mapped_column(String(40))
    base_url: Mapped[str] = mapped_column(String(500))
    auth_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[int] = mapped_column(Integer, default=1)


class DealCrawlerMiningTask(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_mining_task"
    __table_args__ = {"comment": "Deal crawler mining task"}

    source_id: Mapped[int] = mapped_column(Integer, default=0, index=True)
    task_name: Mapped[str] = mapped_column(String(160), index=True)
    keywords_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    buyer_keyword: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    search_scope: Mapped[str | None] = mapped_column(String(80), nullable=True)
    provider: Mapped[str | None] = mapped_column(String(80), nullable=True)
    crawl_depth: Mapped[int] = mapped_column(Integer, default=1)
    use_model_extract: Mapped[int] = mapped_column(Integer, default=0)
    schedule_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    task_status: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    result_count: Mapped[int] = mapped_column(Integer, default=0)


class DealCrawlerResult(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_result"
    __table_args__ = {"comment": "Deal crawler result"}

    task_id: Mapped[int] = mapped_column(Integer, index=True)
    buyer_keyword: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    source_category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    title: Mapped[str] = mapped_column(String(240), index=True)
    url: Mapped[str] = mapped_column(String(500))
    publish_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    ingest_status: Mapped[str] = mapped_column(String(40), default="collected")
    raw_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    matched_tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True)


class DealBuyerIntelRecord(DealStatusMixin, BaseModel):
    __tablename__ = "deal_buyer_intel_record"
    __table_args__ = {"comment": "Deal buyer public intelligence record"}

    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    buyer_keyword: Mapped[str] = mapped_column(String(160), index=True)
    company_name: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    info_type: Mapped[str] = mapped_column(String(80), default="search_result", index=True)
    title: Mapped[str] = mapped_column(String(240), index=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    publish_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    evidence_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)


class DealCrawlerLog(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_log"
    __table_args__ = {"comment": "Deal crawler log"}

    task_id: Mapped[int] = mapped_column(Integer, index=True)
    run_id: Mapped[str] = mapped_column(String(80), index=True)
    level: Mapped[str] = mapped_column(String(20))
    message: Mapped[str] = mapped_column(String(500))
    detail_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    happened_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealHistoryProject(DealStatusMixin, BaseModel):
    __tablename__ = "deal_history_project"
    __table_args__ = {"comment": "Deal history project"}

    buyer_name: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    project_name: Mapped[str] = mapped_column(String(160), index=True)
    tender_title: Mapped[str | None] = mapped_column(String(240), nullable=True, index=True)
    customer_industry: Mapped[str | None] = mapped_column(String(80), nullable=True)
    customer_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    region: Mapped[str | None] = mapped_column(String(80), nullable=True)
    procurement_method: Mapped[str | None] = mapped_column(String(80), nullable=True)
    project_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    quoted_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    final_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    winning_vendor: Mapped[str | None] = mapped_column(String(160), nullable=True)
    winning_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    publish_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gross_margin: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    delivery_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result: Mapped[str | None] = mapped_column(String(40), nullable=True)
    risk_tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    scoring_criteria_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    key_requirements_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    competitors_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    evidence_json: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    review_summary: Mapped[str | None] = mapped_column(Text, nullable=True)


class DealHistoryProjectLesson(DealStatusMixin, BaseModel):
    __tablename__ = "deal_history_project_lesson"
    __table_args__ = {"comment": "Deal history project lesson"}

    history_project_id: Mapped[int] = mapped_column(Integer, index=True)
    lesson_type: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact: Mapped[str | None] = mapped_column(String(160), nullable=True)
    suggestion: Mapped[str | None] = mapped_column(Text, nullable=True)


class DealDataCleaningRule(DealStatusMixin, BaseModel):
    __tablename__ = "deal_data_cleaning_rule"
    __table_args__ = {"comment": "Deal data cleaning rule"}

    rule_name: Mapped[str] = mapped_column(String(120), index=True)
    rule_type: Mapped[str] = mapped_column(String(40), index=True)
    target_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    version: Mapped[str] = mapped_column(String(40), default="v1")
    enabled: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class DealFieldMappingRule(DealStatusMixin, BaseModel):
    __tablename__ = "deal_field_mapping_rule"
    __table_args__ = {"comment": "Deal field mapping rule"}

    rule_id: Mapped[int] = mapped_column(Integer, index=True)
    source_field: Mapped[str] = mapped_column(String(120))
    target_field: Mapped[str] = mapped_column(String(120))
    transform_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    default_value: Mapped[str | None] = mapped_column(String(240), nullable=True)
    required: Mapped[int] = mapped_column(Integer, default=0)


class DealVectorCollection(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_collection"
    __table_args__ = {"comment": "Deal RedisKV vector collection metadata"}

    name: Mapped[str] = mapped_column(String(120), index=True)
    code: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dimension: Mapped[int] = mapped_column(Integer, default=0)
    storage_backend: Mapped[str] = mapped_column(String(40), default="redis_kv")
    redis_prefix: Mapped[str] = mapped_column(String(160))
    doc_count: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)


class DealVectorDocument(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_document"
    __table_args__ = {"comment": "Deal RedisKV vector document metadata"}

    collection_id: Mapped[int] = mapped_column(Integer, index=True)
    source_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    material_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    ingest_status: Mapped[str] = mapped_column(String(40), default="pending")
    last_ingest_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DealVectorChunkMeta(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_chunk_meta"
    __table_args__ = {"comment": "Deal RedisKV vector chunk metadata"}

    collection_id: Mapped[int] = mapped_column(Integer, index=True)
    document_id: Mapped[int] = mapped_column(Integer, index=True)
    chunk_key: Mapped[str] = mapped_column(String(240), unique=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    text_preview: Mapped[str | None] = mapped_column(String(500), nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class DealVectorRetrievalTest(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_retrieval_test"
    __table_args__ = {"comment": "Deal RedisKV retrieval test"}

    collection_id: Mapped[int] = mapped_column(Integer, index=True)
    query_text: Mapped[str] = mapped_column(String(500))
    top_k: Mapped[int] = mapped_column(Integer, default=5)
    filter_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retrieval_backend: Mapped[str | None] = mapped_column(String(60), nullable=True)
