#!/usr/bin/python
# -*- coding: utf-8 -*-

from dataclasses import dataclass
from typing import Any

from apps.deal.agent_config import models as agent_models
from apps.deal.buyer_config import models as buyer_models
from apps.deal.data import models as data_models
from apps.deal.vendor_config import models as vendor_models
from apps.deal.workbench import models as workbench_models


@dataclass(frozen=True)
class DealResourceSpec:
    slug: str
    title: str
    module: str
    model: type[Any]
    search_fields: tuple[str, ...] = ()
    description: str = ""


RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec("route-permissions", "菜单路由权限", "system", data_models.DealRoutePermission, ("menu_level_1", "menu_level_2", "route_path", "permission_code")),
    DealResourceSpec("projects", "合同机会项目", "workbench", data_models.DealOpportunityProject, ("project_name", "customer_name", "summary")),
    DealResourceSpec("materials", "项目材料库", "data", data_models.DealProjectMaterial, ("title", "summary", "source_url")),
    DealResourceSpec("material-parse-records", "文档解析记录", "data", data_models.DealMaterialParseRecord, ("parser_type", "parse_status", "error_message")),
    DealResourceSpec("crawler-sources", "数据源管理", "data", data_models.DealCrawlerSource, ("source_name", "source_type", "base_url")),
    DealResourceSpec("crawler-tasks", "采集任务管理", "data", data_models.DealCrawlerMiningTask, ("task_name", "task_status")),
    DealResourceSpec("crawler-results", "采集结果管理", "data", data_models.DealCrawlerResult, ("title", "summary", "source_url")),
    DealResourceSpec("crawler-logs", "采集日志", "data", data_models.DealCrawlerLog, ("run_id", "level", "message")),
    DealResourceSpec("history-projects", "历史项目库", "data", data_models.DealHistoryProject, ("project_name", "review_summary")),
    DealResourceSpec("history-lessons", "历史项目复盘经验", "data", data_models.DealHistoryProjectLesson, ("title", "detail", "suggestion")),
    DealResourceSpec("cleaning-rules", "数据清洗规则", "data", data_models.DealDataCleaningRule, ("rule_name", "rule_type", "target_scope")),
    DealResourceSpec("field-mapping-rules", "字段映射规则", "data", data_models.DealFieldMappingRule, ("source_field", "target_field", "mapping_type")),
    DealResourceSpec("vector-collections", "向量集合管理", "data", data_models.DealVectorCollection, ("collection_name", "collection_key", "description")),
    DealResourceSpec("vector-documents", "文档入库管理", "data", data_models.DealVectorDocument, ("title", "source_type", "ingest_status")),
    DealResourceSpec("vector-chunks", "向量切块元数据", "data", data_models.DealVectorChunkMeta, ("chunk_key", "content_preview")),
    DealResourceSpec("vector-retrieval-tests", "检索测试", "data", data_models.DealVectorRetrievalTest, ("query_text", "evaluator")),
    DealResourceSpec("vendor-role-profiles", "乙方角色画像", "vendor_config", vendor_models.DealVendorRoleProfile, ("role_name", "role_type", "responsibility")),
    DealResourceSpec("technical-capabilities", "技术能力配置", "vendor_config", vendor_models.DealTechnicalCapability, ("capability_name", "capability_level", "risk_notice")),
    DealResourceSpec("delivery-capabilities", "交付能力配置", "vendor_config", vendor_models.DealDeliveryCapability, ("capability_name", "capacity_status")),
    DealResourceSpec("cost-pricing-models", "成本报价模型", "vendor_config", vendor_models.DealCostPricingModel, ("model_name",)),
    DealResourceSpec("legal-redlines", "法务红线配置", "vendor_config", vendor_models.DealLegalRedline, ("redline_name", "redline_type", "severity")),
    DealResourceSpec("sales-concessions", "销售让步策略", "vendor_config", vendor_models.DealSalesConcessionStrategy, ("strategy_name", "trigger_scene", "concession_type")),
    DealResourceSpec("executive-preferences", "总经理决策偏好", "vendor_config", vendor_models.DealExecutiveDecisionPreference, ("preference_name",)),
    DealResourceSpec("buyer-profile-templates", "甲方画像模板", "buyer_config", buyer_models.DealBuyerProfileTemplate, ("template_name", "customer_type", "procurement_style")),
    DealResourceSpec("price-pressure-strategies", "压价策略配置", "buyer_config", buyer_models.DealPricePressureStrategy, ("strategy_name", "pressure_script", "counter_advice")),
    DealResourceSpec("schedule-pressure-strategies", "压周期策略配置", "buyer_config", buyer_models.DealSchedulePressureStrategy, ("strategy_name", "delivery_risk_notice")),
    DealResourceSpec("scope-expansion-strategies", "扩范围策略配置", "buyer_config", buyer_models.DealScopeExpansionStrategy, ("strategy_name", "hidden_requirement_notice", "boundary_conflict")),
    DealResourceSpec("acceptance-pressure-strategies", "验收施压策略", "buyer_config", buyer_models.DealAcceptancePressureStrategy, ("strategy_name", "acceptance_pattern", "pressure_script")),
    DealResourceSpec("payment-pressure-strategies", "付款施压策略", "buyer_config", buyer_models.DealPaymentPressureStrategy, ("strategy_name", "payment_pattern", "risk_notice")),
    DealResourceSpec("challenge-scripts", "质疑话术库", "buyer_config", buyer_models.DealChallengeScript, ("challenge_type", "script_text", "recommended_response")),
    DealResourceSpec("prompt-templates", "Prompt 模板管理", "agent_config", agent_models.DealPromptTemplate, ("template_name", "template_type", "prompt_text")),
    DealResourceSpec("tool-permissions", "工具权限配置", "agent_config", agent_models.DealToolPermission, ("tool_code", "tool_name", "agent_type")),
    DealResourceSpec("model-params", "模型参数配置", "agent_config", agent_models.DealModelParamConfig, ("config_name", "model_name")),
    DealResourceSpec("output-schemas", "输出 Schema 配置", "agent_config", agent_models.DealOutputSchemaConfig, ("schema_name", "schema_type", "version")),
    DealResourceSpec("vendor-advisor-agents", "乙方顾问 Agent", "agent_config", agent_models.DealVendorAdvisorAgent, ("agent_name", "role_type")),
    DealResourceSpec("buyer-opponent-agents", "甲方对抗 Agent", "agent_config", agent_models.DealBuyerOpponentAgent, ("agent_name",)),
    DealResourceSpec("review-agents", "裁判复盘 Agent", "agent_config", agent_models.DealReviewAgent, ("agent_name",)),
    DealResourceSpec("agent-run-tasks", "Agent 运行任务", "workbench", workbench_models.DealAgentRunTask, ("agent_type", "task_type", "task_status")),
    DealResourceSpec("solution-baselines", "方案与底线管理", "workbench", workbench_models.DealSolutionBaseline, ("version",)),
    DealResourceSpec("vendor-assessments", "乙方初评", "workbench", workbench_models.DealVendorInitialAssessment, ("source",)),
    DealResourceSpec("pressure-tests", "甲方压力测试", "workbench", workbench_models.DealBuyerPressureTest, ("pressure_level", "source")),
    DealResourceSpec("interventions", "用户介入记录", "workbench", workbench_models.DealUserIntervention, ("intervention_type", "buyer_feedback", "selected_strategy")),
    DealResourceSpec("rounds", "对抗回合记录", "workbench", workbench_models.DealConfrontationRound, ("pressure_type", "buyer_message", "external_reply", "round_result")),
    DealResourceSpec("final-scripts", "最终沟通话术", "workbench", workbench_models.DealFinalCommunicationScript, ("script_type", "content", "tone")),
    DealResourceSpec("decision-reports", "决策报告", "workbench", workbench_models.DealIntakeDecisionReport, ("decision", "communication_summary")),
    DealResourceSpec("agent-traces", "Agent Trace", "workbench", workbench_models.DealAgentTraceIndex, ("trace_type", "summary", "trace_ref")),
)

RESOURCE_MAP = {item.slug: item for item in RESOURCE_SPECS}

