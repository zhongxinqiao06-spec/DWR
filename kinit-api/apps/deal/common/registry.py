#!/usr/bin/python
# -*- coding: utf-8 -*-

from dataclasses import dataclass
from typing import Any

from apps.deal.agent_config import models as agent_models
from apps.deal.data import models as data_models
from apps.deal.system import models as system_models
from apps.deal.workbench import models as workbench_models


@dataclass(frozen=True)
class DealResourceSpec:
    slug: str
    title: str
    module: str
    model: type[Any]
    search_fields: tuple[str, ...] = ()
    description: str = ""


SYSTEM_RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec(
        "route-permissions",
        "菜单路由权限",
        "system",
        system_models.DealRoutePermission,
        ("menu_level_1", "menu_level_2", "route_path", "permission_code"),
    ),
)

DATA_RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec("requirements", "需求管理", "data", data_models.DealRequirement, ("requirement_title", "buyer_name", "business_scenario", "summary")),
    DealResourceSpec("materials", "需求材料管理", "data", data_models.DealProjectMaterial, ("title", "summary", "source_url", "material_category")),
    DealResourceSpec("material-parse-records", "文档解析记录", "data", data_models.DealMaterialParseRecord, ("parser_type", "parse_status", "error_message")),
    DealResourceSpec("crawler-sources", "数据源管理", "data", data_models.DealCrawlerSource, ("name", "source_type", "base_url")),
    DealResourceSpec("crawler-tasks", "采集任务管理", "data", data_models.DealCrawlerMiningTask, ("task_name", "task_status", "buyer_keyword")),
    DealResourceSpec("crawler-results", "采集结果管理", "data", data_models.DealCrawlerResult, ("title", "summary", "url", "buyer_keyword")),
    DealResourceSpec("buyer-intel-records", "甲方情报记录", "data", data_models.DealBuyerIntelRecord, ("buyer_keyword", "company_name", "title", "summary", "source_url")),
    DealResourceSpec("crawler-logs", "采集日志", "data", data_models.DealCrawlerLog, ("run_id", "level", "message")),
    DealResourceSpec("history-projects", "历史项目库", "data", data_models.DealHistoryProject, ("buyer_name", "project_name", "tender_title", "winning_vendor", "review_summary", "result")),
    DealResourceSpec("history-lessons", "历史项目复盘经验", "data", data_models.DealHistoryProjectLesson, ("title", "description", "suggestion")),
    DealResourceSpec("cleaning-rules", "数据清洗规则", "data", data_models.DealDataCleaningRule, ("rule_name", "rule_type", "target_type")),
    DealResourceSpec("field-mapping-rules", "字段映射规则", "data", data_models.DealFieldMappingRule, ("source_field", "target_field", "transform_type")),
    DealResourceSpec("vector-collections", "向量集合管理", "data", data_models.DealVectorCollection, ("name", "code", "description")),
    DealResourceSpec("vector-documents", "文档入库管理", "data", data_models.DealVectorDocument, ("title", "source_type", "ingest_status")),
    DealResourceSpec("vector-chunks", "向量切块元数据", "data", data_models.DealVectorChunkMeta, ("chunk_key", "text_preview")),
    DealResourceSpec("vector-retrieval-tests", "检索测试", "data", data_models.DealVectorRetrievalTest, ("query_text", "retrieval_backend")),
)

VENDOR_CONFIG_RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec("profiles", "乙方画像配置", "vendor_config", agent_models.DealCampProfile, ("profile_code", "profile_name", "profile_text")),
)

BUYER_CONFIG_RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec("profiles", "甲方画像配置", "buyer_config", agent_models.DealCampProfile, ("profile_code", "profile_name", "profile_text")),
)

AGENT_CONFIG_RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec("vendor-advisor-agents", "乙方顾问 Agent", "agent_config", agent_models.DealVendorAdvisorAgent, ("agent_name", "advisor_type")),
    DealResourceSpec("buyer-opponent-agents", "甲方对抗 Agent", "agent_config", agent_models.DealBuyerOpponentAgent, ("agent_name",)),
    DealResourceSpec("review-agents", "裁判复盘 Agent", "agent_config", agent_models.DealReviewAgent, ("agent_name",)),
    DealResourceSpec("prompt-templates", "Prompt 模板管理", "agent_config", agent_models.DealPromptTemplate, ("template_name", "template_type", "content")),
    DealResourceSpec("tool-permissions", "工具权限配置", "agent_config", agent_models.DealToolPermission, ("tool_name", "tool_type", "permission_scope")),
    DealResourceSpec("model-params", "模型参数配置", "agent_config", agent_models.DealModelParamConfig, ("config_name", "model_name")),
    DealResourceSpec("output-schemas", "输出 Schema 配置", "agent_config", agent_models.DealOutputSchemaConfig, ("schema_name", "schema_type", "version")),
    DealResourceSpec("model-providers", "模型与密钥", "agent_config", agent_models.DealModelProvider, ("provider_code", "provider_name", "provider_type", "base_url")),
    DealResourceSpec("model-api-keys", "模型 API Key", "agent_config", agent_models.DealModelApiKey, ("key_name", "key_prefix", "env_var_name")),
    DealResourceSpec("model-deployments", "模型部署配置", "agent_config", agent_models.DealModelDeployment, ("model_code", "model_name", "model_type")),
    DealResourceSpec("runtime-profiles", "运行配置档案", "agent_config", agent_models.DealAgentRuntimeProfile, ("profile_code", "profile_name", "agent_camp")),
    DealResourceSpec("orchestration-bindings", "阵营画像绑定", "agent_config", agent_models.DealAgentOrchestrationBinding, ("camp",)),
    DealResourceSpec("skills", "Skill 定义", "agent_config", agent_models.DealSkillDefinition, ("skill_code", "skill_name", "skill_type")),
    DealResourceSpec("skill-dags", "Skill DAG 编排", "agent_config", agent_models.DealSkillDag, ("dag_code", "dag_name", "agent_camp", "scenario")),
    DealResourceSpec("mcp-servers", "MCP Server", "agent_config", agent_models.DealMcpServer, ("server_code", "server_name", "transport", "endpoint")),
    DealResourceSpec("mcp-tools", "MCP Tool", "agent_config", agent_models.DealMcpTool, ("tool_code", "tool_name", "tool_type", "risk_level")),
    DealResourceSpec("mcp-policies", "MCP 权限策略", "agent_config", agent_models.DealMcpPolicy, ("policy_code", "policy_name", "agent_camp")),
    DealResourceSpec("rag-profiles", "RAG 调度配置", "agent_config", agent_models.DealRagProfile, ("profile_code", "profile_name", "prompt_template")),
)

WORKBENCH_RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    DealResourceSpec("projects", "项目导入", "workbench", workbench_models.DealOpportunityProject, ("project_name", "customer_name", "summary")),
    DealResourceSpec("archives", "谈判存档", "workbench", workbench_models.DealWorkbenchArchive, ("archive_name", "archive_desc", "archive_status")),
    DealResourceSpec("agent-run-tasks", "Agent 运行任务", "workbench", workbench_models.DealAgentRunTask, ("run_code", "agent_type", "task_status", "scenario")),
    DealResourceSpec("solution-baselines", "方案与底线管理", "workbench", workbench_models.DealSolutionBaseline, ("version",)),
    DealResourceSpec("vendor-assessments", "乙方初评", "workbench", workbench_models.DealVendorInitialAssessment, ("assessment_status",)),
    DealResourceSpec("pressure-tests", "甲方压力测试", "workbench", workbench_models.DealBuyerPressureTest, ("risk_level", "test_status")),
    DealResourceSpec("interventions", "用户介入记录", "workbench", workbench_models.DealUserIntervention, ("intervention_type", "buyer_feedback", "selected_strategy")),
    DealResourceSpec("rounds", "对抗回合记录", "workbench", workbench_models.DealConfrontationRound, ("pressure_type", "buyer_action", "external_reply", "round_result")),
    DealResourceSpec("final-scripts", "最终沟通话术", "workbench", workbench_models.DealFinalCommunicationScript, ("script_type", "content", "tone")),
    DealResourceSpec("decision-reports", "决策报告", "workbench", workbench_models.DealIntakeDecisionReport, ("decision", "communication_summary")),
    DealResourceSpec("agent-traces", "Agent Trace", "workbench", workbench_models.DealAgentTraceIndex, ("trace_type", "summary", "mongo_ref")),
    DealResourceSpec("agent-run-events", "Agent 运行事件", "workbench", workbench_models.DealAgentRunEvent, ("run_code", "event_type", "node_id", "content")),
    DealResourceSpec("rag-runs", "RAG 检索记录", "workbench", workbench_models.DealRagRun, ("run_code", "query_text", "retrieval_backend")),
)

MODULE_RESOURCE_SPECS: dict[str, tuple[DealResourceSpec, ...]] = {
    "system": SYSTEM_RESOURCE_SPECS,
    "data": DATA_RESOURCE_SPECS,
    "vendor_config": VENDOR_CONFIG_RESOURCE_SPECS,
    "buyer_config": BUYER_CONFIG_RESOURCE_SPECS,
    "agent_config": AGENT_CONFIG_RESOURCE_SPECS,
    "workbench": WORKBENCH_RESOURCE_SPECS,
}

RESOURCE_SPECS: tuple[DealResourceSpec, ...] = (
    *SYSTEM_RESOURCE_SPECS,
    *DATA_RESOURCE_SPECS,
    *VENDOR_CONFIG_RESOURCE_SPECS,
    *BUYER_CONFIG_RESOURCE_SPECS,
    *AGENT_CONFIG_RESOURCE_SPECS,
    *WORKBENCH_RESOURCE_SPECS,
)

RESOURCE_MAP = {item.slug: item for item in RESOURCE_SPECS}
