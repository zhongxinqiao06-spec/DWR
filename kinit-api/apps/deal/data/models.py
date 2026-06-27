#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from decimal import Decimal

from db.db_base import BaseModel
from sqlalchemy import JSON, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealRoutePermission(DealStatusMixin, BaseModel):
    __tablename__ = "deal_route_permission"
    __table_args__ = {"comment": "DealWarRoom 菜单路由权限参照表"}

    menu_level_1: Mapped[str] = mapped_column(String(64), comment="一级菜单")
    menu_level_2: Mapped[str] = mapped_column(String(64), comment="二级菜单")
    route_path: Mapped[str] = mapped_column(String(160), index=True, comment="前端路由")
    permission_code: Mapped[str] = mapped_column(String(120), unique=True, comment="权限码")
    stage: Mapped[str] = mapped_column(String(16), default="P0", comment="阶段")
    component_path: Mapped[str | None] = mapped_column(String(200), nullable=True, comment="前端组件路径")


class DealOpportunityProject(DealStatusMixin, BaseModel):
    __tablename__ = "deal_opportunity_project"
    __table_args__ = {"comment": "项目导入与机会项目表"}

    project_name: Mapped[str] = mapped_column(String(160), index=True, comment="项目名称")
    customer_name: Mapped[str] = mapped_column(String(160), index=True, comment="甲方名称")
    customer_industry: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="客户行业")
    customer_type: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="客户类型")
    budget_range: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="预算范围")
    expected_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="乙方预期报价")
    expected_cycle_days: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="预期周期天数")
    project_stage: Mapped[str] = mapped_column(String(40), default="draft", index=True, comment="项目阶段")
    source_channel: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="来源渠道")
    summary: Mapped[str | None] = mapped_column(Text, nullable=True, comment="项目摘要")


class DealProjectMaterial(DealStatusMixin, BaseModel):
    __tablename__ = "deal_project_material"
    __table_args__ = {"comment": "项目材料库"}

    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True, comment="关联项目ID")
    material_type: Mapped[str] = mapped_column(String(40), index=True, comment="材料类型")
    title: Mapped[str] = mapped_column(String(200), index=True, comment="标题")
    source_type: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="来源类型")
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="来源URL")
    bucket: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="MinIO bucket")
    object_name: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="MinIO object name")
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="文件访问地址")
    file_hash: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="文件哈希")
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="文件大小")
    content_type: Mapped[str | None] = mapped_column(String(120), nullable=True, comment="文件类型")
    summary: Mapped[str | None] = mapped_column(Text, nullable=True, comment="摘要")
    parse_status: Mapped[str] = mapped_column(String(40), default="pending", comment="解析状态")
    parsed_text_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="解析文本引用")
    tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="标签")


class DealMaterialParseRecord(DealStatusMixin, BaseModel):
    __tablename__ = "deal_material_parse_record"
    __table_args__ = {"comment": "项目材料解析记录"}

    material_id: Mapped[int] = mapped_column(Integer, index=True, comment="材料ID")
    parser_type: Mapped[str] = mapped_column(String(40), comment="解析器类型")
    parse_status: Mapped[str] = mapped_column(String(40), default="pending", comment="解析状态")
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="页数")
    chunk_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="切块数")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True, comment="错误信息")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="开始时间")
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="完成时间")
    result_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="结果引用")


class DealCrawlerSource(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_source"
    __table_args__ = {"comment": "爬虫数据源"}

    source_name: Mapped[str] = mapped_column(String(160), index=True, comment="数据源名称")
    source_type: Mapped[str] = mapped_column(String(60), comment="数据源类型")
    base_url: Mapped[str] = mapped_column(String(500), comment="基础URL")
    auth_type: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="认证类型")
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="配置")


class DealCrawlerMiningTask(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_mining_task"
    __table_args__ = {"comment": "爬虫挖掘任务"}

    source_id: Mapped[int] = mapped_column(Integer, index=True, comment="数据源ID")
    task_name: Mapped[str] = mapped_column(String(160), index=True, comment="任务名称")
    keywords_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="关键词")
    schedule_type: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="调度类型")
    task_status: Mapped[str] = mapped_column(String(40), default="draft", index=True, comment="任务状态")
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="上次运行时间")
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="下次运行时间")


class DealCrawlerResult(DealStatusMixin, BaseModel):
    __tablename__ = "deal_crawler_result"
    __table_args__ = {"comment": "爬虫挖掘结果"}

    task_id: Mapped[int] = mapped_column(Integer, index=True, comment="任务ID")
    title: Mapped[str] = mapped_column(String(240), index=True, comment="标题")
    source_url: Mapped[str] = mapped_column(String(500), comment="来源URL")
    publish_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="发布时间")
    content_hash: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="内容哈希")
    summary: Mapped[str | None] = mapped_column(Text, nullable=True, comment="摘要")
    raw_ref: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="原文引用")
    tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="标签")


class DealCrawlerLog(BaseModel):
    __tablename__ = "deal_crawler_log"
    __table_args__ = {"comment": "爬虫日志"}

    task_id: Mapped[int] = mapped_column(Integer, index=True, comment="任务ID")
    run_id: Mapped[str] = mapped_column(String(80), index=True, comment="运行ID")
    level: Mapped[str] = mapped_column(String(20), comment="日志级别")
    message: Mapped[str] = mapped_column(Text, comment="日志内容")
    detail_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="详情")
    event_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="事件时间")


class DealHistoryProject(DealStatusMixin, BaseModel):
    __tablename__ = "deal_history_project"
    __table_args__ = {"comment": "历史项目库"}

    project_name: Mapped[str] = mapped_column(String(160), index=True, comment="项目名称")
    customer_industry: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="客户行业")
    customer_type: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="客户类型")
    contract_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="合同金额")
    quoted_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="报价金额")
    actual_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True, comment="实际成本")
    gross_margin_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True, comment="毛利率")
    delivery_days: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="交付周期")
    outcome: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="结果")
    risk_tags_json: Mapped[list | None] = mapped_column(JSON, nullable=True, comment="风险标签")
    review_summary: Mapped[str | None] = mapped_column(Text, nullable=True, comment="复盘摘要")


class DealHistoryProjectLesson(DealStatusMixin, BaseModel):
    __tablename__ = "deal_history_project_lesson"
    __table_args__ = {"comment": "历史项目复盘经验"}

    history_project_id: Mapped[int] = mapped_column(Integer, index=True, comment="历史项目ID")
    lesson_type: Mapped[str] = mapped_column(String(60), comment="经验类型")
    title: Mapped[str] = mapped_column(String(160), comment="标题")
    detail: Mapped[str | None] = mapped_column(Text, nullable=True, comment="详情")
    impact: Mapped[str | None] = mapped_column(String(120), nullable=True, comment="影响")
    suggestion: Mapped[str | None] = mapped_column(Text, nullable=True, comment="建议")


class DealDataCleaningRule(DealStatusMixin, BaseModel):
    __tablename__ = "deal_data_cleaning_rule"
    __table_args__ = {"comment": "数据清洗规则"}

    rule_name: Mapped[str] = mapped_column(String(160), index=True, comment="规则名称")
    rule_type: Mapped[str] = mapped_column(String(60), index=True, comment="规则类型")
    target_scope: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="目标范围")
    rule_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="规则")
    version: Mapped[str] = mapped_column(String(40), default="v1", comment="版本")
    is_active: Mapped[int] = mapped_column(Integer, default=1, comment="是否启用")
    remark: Mapped[str | None] = mapped_column(Text, nullable=True, comment="备注")


class DealFieldMappingRule(DealStatusMixin, BaseModel):
    __tablename__ = "deal_field_mapping_rule"
    __table_args__ = {"comment": "字段映射规则"}

    cleaning_rule_id: Mapped[int] = mapped_column(Integer, index=True, comment="清洗规则ID")
    source_field: Mapped[str] = mapped_column(String(120), comment="源字段")
    target_field: Mapped[str] = mapped_column(String(120), comment="目标字段")
    mapping_type: Mapped[str] = mapped_column(String(60), comment="映射类型")
    transform_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="转换配置")
    required: Mapped[int] = mapped_column(Integer, default=0, comment="是否必填")


class DealVectorCollection(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_collection"
    __table_args__ = {"comment": "RedisKV 向量集合元数据"}

    collection_name: Mapped[str] = mapped_column(String(160), index=True, comment="集合名称")
    collection_key: Mapped[str] = mapped_column(String(160), unique=True, comment="RedisKV 集合Key")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="说明")
    embedding_model: Mapped[str | None] = mapped_column(String(120), nullable=True, comment="Embedding 模型")
    dimension: Mapped[int] = mapped_column(Integer, default=0, comment="维度")
    storage_type: Mapped[str] = mapped_column(String(40), default="redis_kv", comment="存储类型")
    redis_prefix: Mapped[str] = mapped_column(String(200), comment="Redis 前缀")
    document_count: Mapped[int] = mapped_column(Integer, default=0, comment="文档数")
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment="切块数")


class DealVectorDocument(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_document"
    __table_args__ = {"comment": "RedisKV 向量文档元数据"}

    collection_id: Mapped[int] = mapped_column(Integer, index=True, comment="集合ID")
    source_type: Mapped[str] = mapped_column(String(60), comment="来源类型")
    source_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="来源ID")
    title: Mapped[str] = mapped_column(String(200), comment="标题")
    object_uri: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="对象URI")
    content_hash: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="内容哈希")
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment="切块数")
    ingest_status: Mapped[str] = mapped_column(String(40), default="pending", comment="入库状态")
    ingest_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="入库时间")


class DealVectorChunkMeta(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_chunk_meta"
    __table_args__ = {"comment": "RedisKV chunk 元数据"}

    collection_id: Mapped[int] = mapped_column(Integer, index=True, comment="集合ID")
    document_id: Mapped[int] = mapped_column(Integer, index=True, comment="文档ID")
    chunk_key: Mapped[str] = mapped_column(String(260), unique=True, comment="Redis chunk key")
    chunk_index: Mapped[int] = mapped_column(Integer, comment="切块序号")
    content_preview: Mapped[str | None] = mapped_column(Text, nullable=True, comment="内容预览")
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Token 数")
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="元数据")


class DealVectorRetrievalTest(DealStatusMixin, BaseModel):
    __tablename__ = "deal_vector_retrieval_test"
    __table_args__ = {"comment": "RedisKV 检索测试"}

    collection_id: Mapped[int] = mapped_column(Integer, index=True, comment="集合ID")
    query_text: Mapped[str] = mapped_column(Text, comment="查询文本")
    top_k: Mapped[int] = mapped_column(Integer, default=5, comment="TopK")
    filters_json: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="过滤条件")
    result_json: Mapped[list | dict | None] = mapped_column(JSON, nullable=True, comment="检索结果")
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="耗时")
    evaluator: Mapped[str | None] = mapped_column(String(80), nullable=True, comment="评估器")
