-- DealWarRoom 乙方项目接单与甲方对抗推演 Agent
-- MySQL 8.x seed script
-- Usage:
--   mysql -uroot -p room_agent < data/deal_war_room_seed.sql
-- Notes:
--   1. This script owns only deal_* business tables.
--   2. Vector store is mocked by RedisKV metadata tables; Redis keys are documented at the bottom.
--   3. Business API uses 9090; MinIO object links use 9000.

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `room_agent`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE `room_agent`;

DROP TABLE IF EXISTS `deal_agent_trace_index`;
DROP TABLE IF EXISTS `deal_agent_run_event`;
DROP TABLE IF EXISTS `deal_rag_run`;
DROP TABLE IF EXISTS `deal_intake_decision_report`;
DROP TABLE IF EXISTS `deal_final_communication_script`;
DROP TABLE IF EXISTS `deal_confrontation_round`;
DROP TABLE IF EXISTS `deal_user_intervention`;
DROP TABLE IF EXISTS `deal_buyer_pressure_test`;
DROP TABLE IF EXISTS `deal_vendor_initial_assessment`;
DROP TABLE IF EXISTS `deal_solution_baseline`;
DROP TABLE IF EXISTS `deal_agent_run_task`;
DROP TABLE IF EXISTS `deal_rag_profile`;
DROP TABLE IF EXISTS `deal_mcp_policy`;
DROP TABLE IF EXISTS `deal_mcp_tool`;
DROP TABLE IF EXISTS `deal_mcp_server`;
DROP TABLE IF EXISTS `deal_skill_dag`;
DROP TABLE IF EXISTS `deal_skill_definition`;
DROP TABLE IF EXISTS `deal_agent_runtime_profile`;
DROP TABLE IF EXISTS `deal_agent_orchestration_binding`;
DROP TABLE IF EXISTS `deal_profile_generation_run`;
DROP TABLE IF EXISTS `deal_role_profile_snapshot`;
DROP TABLE IF EXISTS `deal_camp_profile_data_scope`;
DROP TABLE IF EXISTS `deal_camp_profile`;
DROP TABLE IF EXISTS `deal_operation_config_ref`;
DROP TABLE IF EXISTS `deal_operation_data_scope`;
DROP TABLE IF EXISTS `deal_operation_profile`;
DROP TABLE IF EXISTS `deal_buyer_opponent_agent`;
DROP TABLE IF EXISTS `deal_vendor_advisor_agent`;
DROP TABLE IF EXISTS `deal_review_agent`;
DROP TABLE IF EXISTS `deal_output_schema_config`;
DROP TABLE IF EXISTS `deal_model_deployment`;
DROP TABLE IF EXISTS `deal_model_api_key`;
DROP TABLE IF EXISTS `deal_model_provider`;
DROP TABLE IF EXISTS `deal_model_param_config`;
DROP TABLE IF EXISTS `deal_tool_permission`;
DROP TABLE IF EXISTS `deal_prompt_template`;
DROP TABLE IF EXISTS `deal_challenge_script`;
DROP TABLE IF EXISTS `deal_payment_pressure_strategy`;
DROP TABLE IF EXISTS `deal_acceptance_pressure_strategy`;
DROP TABLE IF EXISTS `deal_scope_expansion_strategy`;
DROP TABLE IF EXISTS `deal_schedule_pressure_strategy`;
DROP TABLE IF EXISTS `deal_price_pressure_strategy`;
DROP TABLE IF EXISTS `deal_buyer_profile_template`;
DROP TABLE IF EXISTS `deal_executive_decision_preference`;
DROP TABLE IF EXISTS `deal_sales_concession_strategy`;
DROP TABLE IF EXISTS `deal_legal_redline`;
DROP TABLE IF EXISTS `deal_cost_pricing_model`;
DROP TABLE IF EXISTS `deal_delivery_capability`;
DROP TABLE IF EXISTS `deal_technical_capability`;
DROP TABLE IF EXISTS `deal_vendor_role_profile`;
DROP TABLE IF EXISTS `deal_vector_retrieval_test`;
DROP TABLE IF EXISTS `deal_vector_chunk_meta`;
DROP TABLE IF EXISTS `deal_vector_document`;
DROP TABLE IF EXISTS `deal_vector_collection`;
DROP TABLE IF EXISTS `deal_field_mapping_rule`;
DROP TABLE IF EXISTS `deal_data_cleaning_rule`;
DROP TABLE IF EXISTS `deal_history_project_lesson`;
DROP TABLE IF EXISTS `deal_history_project`;
DROP TABLE IF EXISTS `deal_buyer_intel_record`;
DROP TABLE IF EXISTS `deal_crawler_log`;
DROP TABLE IF EXISTS `deal_crawler_result`;
DROP TABLE IF EXISTS `deal_crawler_mining_task`;
DROP TABLE IF EXISTS `deal_crawler_source`;
DROP TABLE IF EXISTS `deal_material_parse_record`;
DROP TABLE IF EXISTS `deal_project_material`;
DROP TABLE IF EXISTS `deal_requirement`;
DROP TABLE IF EXISTS `deal_workbench_archive`;
DROP TABLE IF EXISTS `deal_opportunity_project`;
DROP TABLE IF EXISTS `deal_route_permission`;

CREATE TABLE `deal_route_permission` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `menu_level_1` VARCHAR(64) NOT NULL COMMENT '一级菜单',
  `menu_level_2` VARCHAR(64) NOT NULL COMMENT '二级菜单',
  `route_path` VARCHAR(160) NOT NULL COMMENT '前端路由',
  `permission_code` VARCHAR(120) NOT NULL COMMENT '权限码',
  `stage` VARCHAR(16) NOT NULL DEFAULT 'P0' COMMENT '阶段',
  `component_path` VARCHAR(200) DEFAULT NULL COMMENT '前端组件建议路径',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_route_permission_code` (`permission_code`),
  KEY `idx_deal_route_permission_route` (`route_path`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='DealWarRoom 菜单路由权限参照表';

CREATE TABLE `deal_opportunity_project` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_name` VARCHAR(160) NOT NULL COMMENT '项目名称',
  `customer_name` VARCHAR(160) NOT NULL COMMENT '甲方名称',
  `customer_industry` VARCHAR(80) DEFAULT NULL COMMENT '客户行业',
  `customer_type` VARCHAR(40) DEFAULT NULL COMMENT '客户类型',
  `budget_range` VARCHAR(80) DEFAULT NULL COMMENT '预算范围',
  `expected_amount` DECIMAL(14,2) DEFAULT NULL COMMENT '乙方预期报价',
  `expected_cycle_days` INT DEFAULT NULL COMMENT '预期周期天数',
  `project_stage` VARCHAR(40) NOT NULL DEFAULT 'draft' COMMENT '项目阶段',
  `source_channel` VARCHAR(80) DEFAULT NULL COMMENT '来源渠道',
  `summary` TEXT COMMENT '项目摘要',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_project_stage` (`project_stage`),
  KEY `idx_deal_project_customer` (`customer_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='项目导入与机会项目表';

CREATE TABLE `deal_workbench_archive` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT 'Project ID',
  `archive_name` VARCHAR(160) NOT NULL COMMENT 'Archive name',
  `archive_desc` TEXT COMMENT 'Archive description',
  `project_stage` VARCHAR(40) DEFAULT NULL COMMENT 'Project stage',
  `snapshot_json` JSON NOT NULL COMMENT 'Workbench snapshot',
  `row_counts_json` JSON DEFAULT NULL COMMENT 'Snapshot row counts',
  `archive_status` VARCHAR(40) NOT NULL DEFAULT 'saved' COMMENT 'Archive status',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Create time',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Update time',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Delete time',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  KEY `idx_deal_workbench_archive_project` (`project_id`),
  KEY `idx_deal_workbench_archive_name` (`archive_name`),
  KEY `idx_deal_workbench_archive_stage` (`project_stage`),
  KEY `idx_deal_workbench_archive_status` (`archive_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='DealWarRoom workbench archive';

CREATE TABLE `deal_requirement` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '关联项目/机会ID',
  `requirement_code` VARCHAR(80) DEFAULT NULL COMMENT '需求编号',
  `requirement_title` VARCHAR(200) NOT NULL COMMENT '需求标题',
  `buyer_name` VARCHAR(160) DEFAULT NULL COMMENT '甲方名称',
  `business_scenario` VARCHAR(160) DEFAULT NULL COMMENT '业务场景',
  `budget_range` VARCHAR(80) DEFAULT NULL COMMENT '预算范围',
  `priority` VARCHAR(40) DEFAULT NULL COMMENT '优先级',
  `requirement_status` VARCHAR(40) NOT NULL DEFAULT 'draft' COMMENT '需求状态',
  `summary` TEXT COMMENT '摘要',
  `scope_json` JSON DEFAULT NULL COMMENT '需求范围JSON',
  `pain_points_json` JSON DEFAULT NULL COMMENT '痛点JSON',
  `stakeholders_json` JSON DEFAULT NULL COMMENT '干系人JSON',
  `tags_json` JSON DEFAULT NULL COMMENT '标签JSON',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_requirement_project` (`project_id`),
  KEY `idx_deal_requirement_code` (`requirement_code`),
  KEY `idx_deal_requirement_title` (`requirement_title`),
  KEY `idx_deal_requirement_buyer` (`buyer_name`),
  KEY `idx_deal_requirement_status` (`requirement_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='需求管理卡片';

CREATE TABLE `deal_project_material` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '关联项目ID',
  `requirement_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '关联需求ID',
  `material_category` VARCHAR(40) NOT NULL DEFAULT 'requirement_file' COMMENT '材料分类',
  `material_type` VARCHAR(40) NOT NULL COMMENT '材料类型',
  `title` VARCHAR(200) NOT NULL COMMENT '标题',
  `source_type` VARCHAR(40) DEFAULT NULL COMMENT '来源类型',
  `source_url` VARCHAR(500) DEFAULT NULL COMMENT '来源URL',
  `communication_channel` VARCHAR(80) DEFAULT NULL COMMENT '沟通渠道',
  `occurred_at` DATETIME DEFAULT NULL COMMENT '发生时间',
  `participants_json` JSON DEFAULT NULL COMMENT '参与人JSON',
  `evidence_json` JSON DEFAULT NULL COMMENT '证据JSON',
  `bucket` VARCHAR(80) DEFAULT NULL COMMENT 'MinIO bucket',
  `object_name` VARCHAR(300) DEFAULT NULL COMMENT 'MinIO object name',
  `file_url` VARCHAR(500) DEFAULT NULL COMMENT '文件访问地址',
  `file_hash` VARCHAR(128) DEFAULT NULL COMMENT '文件Hash',
  `file_size` BIGINT DEFAULT NULL COMMENT '文件大小',
  `content_type` VARCHAR(120) DEFAULT NULL COMMENT '内容类型',
  `summary` TEXT COMMENT '摘要',
  `parse_status` VARCHAR(40) NOT NULL DEFAULT 'pending' COMMENT '解析状态',
  `parsed_text_id` VARCHAR(120) DEFAULT NULL COMMENT '解析长文本引用',
  `tags_json` JSON DEFAULT NULL COMMENT '标签JSON',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_material_project` (`project_id`),
  KEY `idx_deal_material_requirement` (`requirement_id`),
  KEY `idx_deal_material_category` (`material_category`),
  KEY `idx_deal_material_type` (`material_type`),
  KEY `idx_deal_material_parse_status` (`parse_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='项目材料库';

CREATE TABLE `deal_material_parse_record` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `material_id` BIGINT UNSIGNED NOT NULL COMMENT '材料ID',
  `parser_type` VARCHAR(40) NOT NULL COMMENT '解析器类型',
  `parse_status` VARCHAR(40) NOT NULL COMMENT '解析状态',
  `paragraph_count` INT DEFAULT 0 COMMENT '段落数量',
  `text_length` INT DEFAULT 0 COMMENT '文本长度',
  `error_message` TEXT COMMENT '错误信息',
  `started_at` DATETIME DEFAULT NULL COMMENT '开始时间',
  `finished_at` DATETIME DEFAULT NULL COMMENT '完成时间',
  `result_ref` VARCHAR(200) DEFAULT NULL COMMENT '结果引用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_parse_material` (`material_id`),
  KEY `idx_deal_parse_status` (`parse_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='项目材料解析记录';

CREATE TABLE `deal_crawler_source` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `name` VARCHAR(120) NOT NULL COMMENT '数据源名称',
  `source_type` VARCHAR(40) NOT NULL COMMENT '数据源类型',
  `base_url` VARCHAR(500) DEFAULT NULL COMMENT '基础URL',
  `auth_type` VARCHAR(40) DEFAULT 'none' COMMENT '认证类型',
  `config_json` JSON DEFAULT NULL COMMENT '配置JSON',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='爬虫数据源';

CREATE TABLE `deal_crawler_mining_task` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `source_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '数据源ID',
  `task_name` VARCHAR(160) NOT NULL COMMENT '任务名称',
  `keywords_json` JSON DEFAULT NULL COMMENT '关键词',
  `buyer_keyword` VARCHAR(160) DEFAULT NULL COMMENT '甲方关键词',
  `search_scope` VARCHAR(80) DEFAULT NULL COMMENT '搜索范围',
  `provider` VARCHAR(80) DEFAULT NULL COMMENT '搜索适配器',
  `crawl_depth` INT NOT NULL DEFAULT 1 COMMENT '采集深度',
  `use_model_extract` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否模型抽取',
  `schedule_type` VARCHAR(40) DEFAULT 'manual' COMMENT '调度类型',
  `task_status` VARCHAR(40) DEFAULT 'not_started' COMMENT '任务状态',
  `last_run_at` DATETIME DEFAULT NULL COMMENT '上次运行',
  `next_run_at` DATETIME DEFAULT NULL COMMENT '下次运行',
  `result_count` INT NOT NULL DEFAULT 0 COMMENT '结果数',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_crawler_task_source` (`source_id`),
  KEY `idx_deal_crawler_task_buyer` (`buyer_keyword`),
  KEY `idx_deal_crawler_task_status` (`task_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='爬虫挖掘任务';

CREATE TABLE `deal_crawler_result` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `task_id` BIGINT UNSIGNED NOT NULL COMMENT '任务ID',
  `buyer_keyword` VARCHAR(160) DEFAULT NULL COMMENT '甲方关键词',
  `source_category` VARCHAR(80) DEFAULT NULL COMMENT '来源类型',
  `title` VARCHAR(240) NOT NULL COMMENT '标题',
  `url` VARCHAR(500) DEFAULT NULL COMMENT 'URL',
  `publish_time` DATETIME DEFAULT NULL COMMENT '发布时间',
  `content_hash` VARCHAR(128) DEFAULT NULL COMMENT '内容Hash',
  `summary` TEXT COMMENT '摘要',
  `content_markdown` MEDIUMTEXT COMMENT '正文/Markdown',
  `extracted_json` JSON DEFAULT NULL COMMENT '结构化抽取',
  `confidence_score` DECIMAL(6,4) DEFAULT NULL COMMENT '置信度',
  `ingest_status` VARCHAR(40) NOT NULL DEFAULT 'collected' COMMENT '入库状态',
  `raw_ref` VARCHAR(200) DEFAULT NULL COMMENT '原始内容引用',
  `matched_tags_json` JSON DEFAULT NULL COMMENT '命中标签',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_crawler_result_task` (`task_id`),
  KEY `idx_deal_crawler_result_buyer` (`buyer_keyword`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='爬虫挖掘结果';

CREATE TABLE `deal_buyer_intel_record` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `task_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '采集任务ID',
  `buyer_keyword` VARCHAR(160) NOT NULL COMMENT '甲方关键词',
  `company_name` VARCHAR(160) DEFAULT NULL COMMENT '公司名称',
  `info_type` VARCHAR(80) NOT NULL DEFAULT 'search_result' COMMENT '情报类型',
  `title` VARCHAR(240) NOT NULL COMMENT '标题',
  `source_url` VARCHAR(500) DEFAULT NULL COMMENT '来源URL',
  `publish_time` DATETIME DEFAULT NULL COMMENT '发布时间',
  `summary` TEXT COMMENT '摘要',
  `extracted_json` JSON DEFAULT NULL COMMENT '结构化抽取',
  `confidence_score` DECIMAL(6,4) DEFAULT NULL COMMENT '置信度',
  `evidence_json` JSON DEFAULT NULL COMMENT '证据JSON',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_buyer_intel_task` (`task_id`),
  KEY `idx_deal_buyer_intel_keyword` (`buyer_keyword`),
  KEY `idx_deal_buyer_intel_company` (`company_name`),
  KEY `idx_deal_buyer_intel_type` (`info_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='甲方公开情报记录';

CREATE TABLE `deal_crawler_log` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `task_id` BIGINT UNSIGNED NOT NULL COMMENT '任务ID',
  `run_id` VARCHAR(80) NOT NULL COMMENT '运行批次',
  `level` VARCHAR(20) DEFAULT 'info' COMMENT '日志级别',
  `message` VARCHAR(500) NOT NULL COMMENT '日志消息',
  `detail_json` JSON DEFAULT NULL COMMENT '详情',
  `happened_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发生时间',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_crawler_log_task` (`task_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='爬虫日志';

CREATE TABLE `deal_history_project` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `buyer_name` VARCHAR(160) DEFAULT NULL COMMENT '甲方名称',
  `project_name` VARCHAR(160) NOT NULL COMMENT '历史项目名称',
  `tender_title` VARCHAR(240) DEFAULT NULL COMMENT '项目/标的公告名称',
  `customer_industry` VARCHAR(80) DEFAULT NULL COMMENT '客户行业',
  `customer_type` VARCHAR(40) DEFAULT NULL COMMENT '客户类型',
  `region` VARCHAR(80) DEFAULT NULL COMMENT '地区',
  `procurement_method` VARCHAR(80) DEFAULT NULL COMMENT '采购方式',
  `project_amount` DECIMAL(14,2) DEFAULT NULL COMMENT '项目金额',
  `quoted_amount` DECIMAL(14,2) DEFAULT NULL COMMENT '初始报价',
  `final_amount` DECIMAL(14,2) DEFAULT NULL COMMENT '最终金额',
  `winning_vendor` VARCHAR(160) DEFAULT NULL COMMENT '中标/成交供应商',
  `winning_amount` DECIMAL(14,2) DEFAULT NULL COMMENT '中标/成交金额',
  `publish_time` DATETIME DEFAULT NULL COMMENT '发布时间',
  `source_url` VARCHAR(500) DEFAULT NULL COMMENT '来源URL',
  `gross_margin` DECIMAL(6,4) DEFAULT NULL COMMENT '毛利率',
  `delivery_days` INT DEFAULT NULL COMMENT '交付周期',
  `result` VARCHAR(40) DEFAULT NULL COMMENT '结果',
  `risk_tags_json` JSON DEFAULT NULL COMMENT '风险标签',
  `scoring_criteria_json` JSON DEFAULT NULL COMMENT '评分规则JSON',
  `key_requirements_json` JSON DEFAULT NULL COMMENT '核心需求JSON',
  `competitors_json` JSON DEFAULT NULL COMMENT '竞争对手JSON',
  `evidence_json` JSON DEFAULT NULL COMMENT '证据引用JSON',
  `review_summary` TEXT COMMENT '复盘摘要',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_history_buyer` (`buyer_name`),
  KEY `idx_deal_history_project_name` (`project_name`),
  KEY `idx_deal_history_tender_title` (`tender_title`),
  KEY `idx_deal_history_customer_type` (`customer_type`),
  KEY `idx_deal_history_result` (`result`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='历史项目库';

CREATE TABLE `deal_history_project_lesson` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `history_project_id` BIGINT UNSIGNED NOT NULL COMMENT '历史项目ID',
  `lesson_type` VARCHAR(40) NOT NULL COMMENT '经验类型',
  `title` VARCHAR(160) NOT NULL COMMENT '标题',
  `description` TEXT COMMENT '描述',
  `impact` VARCHAR(160) DEFAULT NULL COMMENT '影响',
  `suggestion` TEXT COMMENT '建议',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_history_lesson_project` (`history_project_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='历史项目复盘经验';

CREATE TABLE `deal_data_cleaning_rule` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `rule_name` VARCHAR(120) NOT NULL COMMENT '规则名称',
  `rule_type` VARCHAR(40) NOT NULL COMMENT '规则类型',
  `target_type` VARCHAR(40) NOT NULL COMMENT '目标类型',
  `config_json` JSON DEFAULT NULL COMMENT '规则配置',
  `version` VARCHAR(40) DEFAULT 'v1' COMMENT '版本',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `description` TEXT COMMENT '描述',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据清洗规则';

CREATE TABLE `deal_field_mapping_rule` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `rule_id` BIGINT UNSIGNED NOT NULL COMMENT '清洗规则ID',
  `source_field` VARCHAR(120) NOT NULL COMMENT '来源字段',
  `target_field` VARCHAR(120) NOT NULL COMMENT '目标字段',
  `transform_type` VARCHAR(40) DEFAULT 'copy' COMMENT '转换类型',
  `default_value` VARCHAR(240) DEFAULT NULL COMMENT '默认值',
  `required` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否必填',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_field_mapping_rule` (`rule_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='字段映射规则';

CREATE TABLE `deal_vector_collection` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `name` VARCHAR(120) NOT NULL COMMENT '集合名称',
  `code` VARCHAR(80) NOT NULL COMMENT '集合编码',
  `description` TEXT COMMENT '描述',
  `embedding_model` VARCHAR(120) DEFAULT 'mock-embedding' COMMENT 'Embedding模型',
  `dimension` INT DEFAULT 0 COMMENT '向量维度',
  `storage_backend` VARCHAR(40) NOT NULL DEFAULT 'redis_kv' COMMENT '存储后端',
  `redis_prefix` VARCHAR(160) NOT NULL COMMENT 'Redis前缀',
  `doc_count` INT NOT NULL DEFAULT 0 COMMENT '文档数',
  `chunk_count` INT NOT NULL DEFAULT 0 COMMENT '切块数',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_vector_collection_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='RedisKV 向量集合元数据';

CREATE TABLE `deal_vector_document` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `collection_id` BIGINT UNSIGNED NOT NULL COMMENT '集合ID',
  `source_type` VARCHAR(40) NOT NULL COMMENT '来源类型',
  `source_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '来源ID',
  `title` VARCHAR(200) NOT NULL COMMENT '标题',
  `material_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '材料ID',
  `content_hash` VARCHAR(128) DEFAULT NULL COMMENT '内容Hash',
  `chunk_count` INT NOT NULL DEFAULT 0 COMMENT '切块数量',
  `ingest_status` VARCHAR(40) DEFAULT 'pending' COMMENT '入库状态',
  `last_ingest_at` DATETIME DEFAULT NULL COMMENT '最后入库时间',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_vector_doc_collection` (`collection_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='RedisKV 向量文档元数据';

CREATE TABLE `deal_vector_chunk_meta` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `collection_id` BIGINT UNSIGNED NOT NULL COMMENT '集合ID',
  `document_id` BIGINT UNSIGNED NOT NULL COMMENT '文档ID',
  `chunk_key` VARCHAR(240) NOT NULL COMMENT 'Redis chunk key',
  `chunk_index` INT NOT NULL COMMENT '切块序号',
  `text_preview` VARCHAR(500) DEFAULT NULL COMMENT '文本预览',
  `token_count` INT DEFAULT 0 COMMENT 'Token数量',
  `metadata_json` JSON DEFAULT NULL COMMENT '元数据',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_vector_chunk_key` (`chunk_key`),
  KEY `idx_deal_vector_chunk_doc` (`document_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='RedisKV chunk 元数据';

CREATE TABLE `deal_vector_retrieval_test` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `collection_id` BIGINT UNSIGNED NOT NULL COMMENT '集合ID',
  `query_text` VARCHAR(500) NOT NULL COMMENT '查询文本',
  `top_k` INT NOT NULL DEFAULT 5 COMMENT '返回数量',
  `filter_json` JSON DEFAULT NULL COMMENT '过滤条件',
  `result_json` JSON DEFAULT NULL COMMENT '检索结果',
  `latency_ms` INT DEFAULT NULL COMMENT '延迟毫秒',
  `retrieval_backend` VARCHAR(60) DEFAULT 'redis_kv_mock' COMMENT '检索后端',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_vector_test_collection` (`collection_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='RedisKV 检索测试';

CREATE TABLE `deal_prompt_template` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `template_name` VARCHAR(120) NOT NULL COMMENT '模板名称',
  `template_type` VARCHAR(60) NOT NULL COMMENT '模板类型',
  `version` VARCHAR(40) NOT NULL DEFAULT 'v1' COMMENT '版本',
  `content` TEXT NOT NULL COMMENT '模板内容',
  `variables_json` JSON DEFAULT NULL COMMENT '变量',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_prompt_type` (`template_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Prompt 模板管理';

CREATE TABLE `deal_tool_permission` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tool_name` VARCHAR(120) NOT NULL COMMENT '工具名称',
  `tool_type` VARCHAR(60) NOT NULL COMMENT '工具类型',
  `permission_scope` VARCHAR(120) NOT NULL COMMENT '权限范围',
  `config_json` JSON DEFAULT NULL COMMENT '配置',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent 工具权限配置';

CREATE TABLE `deal_model_provider` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `provider_code` VARCHAR(80) NOT NULL COMMENT '供应商编码',
  `provider_name` VARCHAR(120) NOT NULL COMMENT '供应商名称',
  `provider_type` VARCHAR(40) NOT NULL COMMENT '供应商类型',
  `base_url` VARCHAR(500) DEFAULT NULL COMMENT '基础地址',
  `auth_type` VARCHAR(40) NOT NULL DEFAULT 'bearer' COMMENT '认证类型',
  `headers_json` JSON DEFAULT NULL COMMENT '扩展请求头',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `health_status` VARCHAR(40) NOT NULL DEFAULT 'unknown' COMMENT '健康状态',
  `last_health_at` DATETIME DEFAULT NULL COMMENT '最近健康检查',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_model_provider_code` (`provider_code`),
  KEY `idx_deal_model_provider_type` (`provider_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='模型供应商配置';

CREATE TABLE `deal_model_api_key` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `provider_id` BIGINT UNSIGNED NOT NULL COMMENT '供应商ID',
  `key_name` VARCHAR(120) NOT NULL COMMENT '密钥名称',
  `key_prefix` VARCHAR(32) DEFAULT NULL COMMENT '密钥前缀',
  `key_hash` VARCHAR(128) DEFAULT NULL COMMENT '密钥Hash',
  `key_ciphertext` TEXT DEFAULT NULL COMMENT '密钥密文',
  `env_var_name` VARCHAR(120) DEFAULT NULL COMMENT '环境变量名',
  `last_used_at` DATETIME DEFAULT NULL COMMENT '最近使用时间',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_model_api_key_provider` (`provider_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='模型 API Key';

CREATE TABLE `deal_model_deployment` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `model_code` VARCHAR(100) NOT NULL COMMENT '模型部署编码',
  `provider_id` BIGINT UNSIGNED NOT NULL COMMENT '供应商ID',
  `api_key_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'API Key ID',
  `model_name` VARCHAR(120) NOT NULL COMMENT '模型名',
  `model_type` VARCHAR(40) NOT NULL DEFAULT 'chat' COMMENT '模型类型',
  `model_icon_url` VARCHAR(500) DEFAULT NULL COMMENT '模型图片',
  `supports_stream` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '支持流式',
  `supports_tool_call` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '支持工具调用',
  `supports_json_mode` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '支持JSON模式',
  `context_window` INT DEFAULT NULL COMMENT '上下文窗口',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_model_deployment_code` (`model_code`),
  KEY `idx_deal_model_deployment_provider` (`provider_id`),
  KEY `idx_deal_model_deployment_key` (`api_key_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='模型部署配置';

CREATE TABLE `deal_model_param_config` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `config_name` VARCHAR(120) NOT NULL COMMENT '配置名称',
  `model_name` VARCHAR(120) NOT NULL COMMENT '模型名',
  `model_deployment_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '模型部署ID',
  `temperature` DECIMAL(4,2) DEFAULT 0.30 COMMENT '温度',
  `max_tokens` INT DEFAULT 2000 COMMENT '最大输出',
  `timeout_seconds` INT DEFAULT 60 COMMENT '超时秒',
  `retry_count` INT DEFAULT 1 COMMENT '重试次数',
  `extra_json` JSON DEFAULT NULL COMMENT '扩展配置',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_model_param_deployment` (`model_deployment_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='模型参数配置';

CREATE TABLE `deal_output_schema_config` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `schema_name` VARCHAR(120) NOT NULL COMMENT 'Schema名称',
  `schema_type` VARCHAR(60) NOT NULL COMMENT 'Schema类型',
  `version` VARCHAR(40) NOT NULL DEFAULT 'v1' COMMENT '版本',
  `schema_json` JSON NOT NULL COMMENT 'JSON Schema',
  `example_json` JSON DEFAULT NULL COMMENT '示例',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='输出 Schema 配置';

CREATE TABLE `deal_vendor_advisor_agent` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `agent_name` VARCHAR(120) NOT NULL COMMENT 'Agent名称',
  `advisor_type` VARCHAR(40) NOT NULL COMMENT '顾问类型',
  `role_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '角色画像ID',
  `prompt_template_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Prompt模板ID',
  `model_param_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '模型参数ID',
  `output_schema_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '输出SchemaID',
  `runtime_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '运行配置档案ID',
  `is_primary` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否主Agent',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_vendor_agent_type` (`advisor_type`),
  KEY `idx_deal_vendor_agent_runtime` (`runtime_profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='乙方顾问 Agent';

CREATE TABLE `deal_buyer_opponent_agent` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `agent_name` VARCHAR(120) NOT NULL COMMENT 'Agent名称',
  `buyer_profile_template_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '甲方画像模板ID',
  `pressure_types_json` JSON DEFAULT NULL COMMENT '压力类型',
  `prompt_template_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Prompt模板ID',
  `model_param_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '模型参数ID',
  `output_schema_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '输出SchemaID',
  `runtime_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '运行配置档案ID',
  `is_primary` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否主Agent',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_buyer_agent_runtime` (`runtime_profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='甲方对抗 Agent';

CREATE TABLE `deal_review_agent` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `agent_name` VARCHAR(120) NOT NULL COMMENT 'Agent名称',
  `review_dimensions_json` JSON DEFAULT NULL COMMENT '复盘维度',
  `prompt_template_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Prompt模板ID',
  `model_param_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '模型参数ID',
  `output_schema_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '输出SchemaID',
  `runtime_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '运行配置档案ID',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_review_agent_runtime` (`runtime_profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='裁判复盘 Agent';

CREATE TABLE `deal_skill_definition` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `skill_code` VARCHAR(100) NOT NULL COMMENT 'Skill编码',
  `skill_name` VARCHAR(120) NOT NULL COMMENT 'Skill名称',
  `skill_type` VARCHAR(40) NOT NULL COMMENT 'Skill类型',
  `description` TEXT DEFAULT NULL COMMENT '说明',
  `input_schema_json` JSON DEFAULT NULL COMMENT '输入Schema',
  `output_schema_json` JSON DEFAULT NULL COMMENT '输出Schema',
  `config_json` JSON DEFAULT NULL COMMENT '配置',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_skill_code` (`skill_code`),
  KEY `idx_deal_skill_type` (`skill_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Skill 定义';

CREATE TABLE `deal_skill_dag` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `dag_code` VARCHAR(100) NOT NULL COMMENT 'DAG编码',
  `dag_name` VARCHAR(120) NOT NULL COMMENT 'DAG名称',
  `agent_camp` VARCHAR(40) NOT NULL DEFAULT 'shared' COMMENT '适用阵营',
  `scenario` VARCHAR(80) NOT NULL DEFAULT 'general' COMMENT '业务场景',
  `graph_json` JSON NOT NULL COMMENT 'DAG图',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `version` VARCHAR(40) NOT NULL DEFAULT 'v1' COMMENT '版本',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_skill_dag_code` (`dag_code`),
  KEY `idx_deal_skill_dag_camp` (`agent_camp`),
  KEY `idx_deal_skill_dag_scenario` (`scenario`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Skill DAG 编排';

CREATE TABLE `deal_mcp_server` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `server_code` VARCHAR(100) NOT NULL COMMENT 'Server编码',
  `server_name` VARCHAR(120) NOT NULL COMMENT 'Server名称',
  `transport` VARCHAR(40) NOT NULL DEFAULT 'builtin' COMMENT '传输方式',
  `endpoint` VARCHAR(500) DEFAULT NULL COMMENT 'HTTP地址',
  `command` VARCHAR(500) DEFAULT NULL COMMENT 'stdio命令',
  `env_json` JSON DEFAULT NULL COMMENT '环境变量',
  `auth_json` JSON DEFAULT NULL COMMENT '认证配置',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `health_status` VARCHAR(40) NOT NULL DEFAULT 'unknown' COMMENT '健康状态',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_mcp_server_code` (`server_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='MCP Server 注册';

CREATE TABLE `deal_mcp_tool` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `server_id` BIGINT UNSIGNED NOT NULL COMMENT 'Server ID',
  `tool_code` VARCHAR(100) NOT NULL COMMENT 'Tool编码',
  `tool_name` VARCHAR(120) NOT NULL COMMENT 'Tool名称',
  `tool_type` VARCHAR(40) NOT NULL DEFAULT 'builtin' COMMENT 'Tool类型',
  `risk_level` VARCHAR(40) NOT NULL DEFAULT 'low' COMMENT '风险等级',
  `input_schema_json` JSON DEFAULT NULL COMMENT '输入Schema',
  `output_schema_json` JSON DEFAULT NULL COMMENT '输出Schema',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_mcp_tool_server` (`server_id`),
  KEY `idx_deal_mcp_tool_code` (`tool_code`),
  KEY `idx_deal_mcp_tool_type` (`tool_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='MCP Tool 注册';

CREATE TABLE `deal_mcp_policy` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `policy_code` VARCHAR(100) NOT NULL COMMENT '策略编码',
  `policy_name` VARCHAR(120) NOT NULL COMMENT '策略名称',
  `agent_camp` VARCHAR(40) NOT NULL DEFAULT 'shared' COMMENT '适用阵营',
  `allowed_tool_codes_json` JSON DEFAULT NULL COMMENT '允许工具',
  `denied_tool_codes_json` JSON DEFAULT NULL COMMENT '拒绝工具',
  `max_risk_level` VARCHAR(40) NOT NULL DEFAULT 'medium' COMMENT '最高风险等级',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_mcp_policy_code` (`policy_code`),
  KEY `idx_deal_mcp_policy_camp` (`agent_camp`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='MCP 权限策略';

CREATE TABLE `deal_rag_profile` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `profile_code` VARCHAR(100) NOT NULL COMMENT 'RAG配置编码',
  `profile_name` VARCHAR(120) NOT NULL COMMENT 'RAG配置名称',
  `collection_ids_json` JSON DEFAULT NULL COMMENT '集合ID列表',
  `top_k` INT NOT NULL DEFAULT 5 COMMENT '召回数量',
  `query_rewrite_model_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Query改写模型',
  `rerank_model_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Rerank模型',
  `prompt_template` TEXT DEFAULT NULL COMMENT '上下文模板',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_rag_profile_code` (`profile_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='RAG 调度配置';

CREATE TABLE `deal_camp_profile` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `camp` VARCHAR(40) NOT NULL COMMENT 'vendor/buyer',
  `profile_code` VARCHAR(100) NOT NULL COMMENT 'Profile code',
  `profile_name` VARCHAR(120) NOT NULL COMMENT 'Profile name',
  `version` VARCHAR(40) NOT NULL DEFAULT 'v1' COMMENT 'Version',
  `source_digest` VARCHAR(128) DEFAULT NULL COMMENT 'Data scope digest',
  `profile_text` TEXT DEFAULT NULL COMMENT 'Generated editable camp profile',
  `profile_json` JSON DEFAULT NULL COMMENT 'Structured profile',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_camp_profile_code` (`profile_code`),
  KEY `idx_deal_camp_profile_camp` (`camp`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Camp profile version';

CREATE TABLE `deal_camp_profile_data_scope` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `profile_id` BIGINT UNSIGNED NOT NULL COMMENT 'Camp profile ID',
  `source_type` VARCHAR(80) NOT NULL COMMENT 'Source type',
  `source_id` BIGINT UNSIGNED NOT NULL COMMENT 'Source ID',
  `purpose` VARCHAR(80) DEFAULT NULL COMMENT 'Purpose',
  `required` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Required',
  `weight` DECIMAL(6,3) DEFAULT NULL COMMENT 'Weight',
  `config_json` JSON DEFAULT NULL COMMENT 'Config',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  KEY `idx_deal_camp_profile_data_scope_profile` (`profile_id`),
  KEY `idx_deal_camp_profile_data_scope_source` (`source_type`,`source_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Data assets visible to camp profile';

CREATE TABLE `deal_role_profile_snapshot` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `profile_id` BIGINT UNSIGNED NOT NULL COMMENT 'Camp profile ID',
  `camp` VARCHAR(40) NOT NULL COMMENT 'vendor/buyer',
  `role_code` VARCHAR(80) NOT NULL COMMENT 'Role code',
  `role_name` VARCHAR(120) NOT NULL COMMENT 'Role name',
  `role_type` VARCHAR(80) DEFAULT NULL COMMENT 'Role type',
  `profile_text` TEXT DEFAULT NULL COMMENT 'Generated editable role profile',
  `profile_json` JSON DEFAULT NULL COMMENT 'Structured role profile',
  `source_digest` VARCHAR(128) DEFAULT NULL COMMENT 'Data digest',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  KEY `idx_deal_role_profile_snapshot_profile` (`profile_id`),
  KEY `idx_deal_role_profile_snapshot_role` (`camp`,`role_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Role profile snapshot under camp profile';

CREATE TABLE `deal_profile_generation_run` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `profile_id` BIGINT UNSIGNED NOT NULL COMMENT 'Camp profile ID',
  `camp` VARCHAR(40) NOT NULL COMMENT 'vendor/buyer',
  `run_code` VARCHAR(80) NOT NULL COMMENT 'Run code',
  `run_status` VARCHAR(40) NOT NULL DEFAULT 'pending' COMMENT 'Run status',
  `model_param_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Model param ID',
  `input_json` JSON DEFAULT NULL COMMENT 'Input',
  `output_json` JSON DEFAULT NULL COMMENT 'Output',
  `error_message` TEXT DEFAULT NULL COMMENT 'Error',
  `started_at` DATETIME DEFAULT NULL COMMENT 'Started at',
  `finished_at` DATETIME DEFAULT NULL COMMENT 'Finished at',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_profile_generation_run_code` (`run_code`),
  KEY `idx_deal_profile_generation_run_profile` (`profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Camp profile generation run';

CREATE TABLE `deal_agent_orchestration_binding` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `camp` VARCHAR(40) NOT NULL COMMENT 'vendor/buyer',
  `camp_profile_id` BIGINT UNSIGNED NOT NULL COMMENT 'Camp profile ID',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  KEY `idx_deal_agent_orchestration_binding_camp` (`camp`),
  KEY `idx_deal_agent_orchestration_binding_profile` (`camp_profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Camp profile selected by Agent orchestration';

CREATE TABLE `deal_agent_runtime_profile` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `profile_code` VARCHAR(100) NOT NULL COMMENT '运行档案编码',
  `profile_name` VARCHAR(120) NOT NULL COMMENT '运行档案名称',
  `agent_camp` VARCHAR(40) NOT NULL DEFAULT 'shared' COMMENT '适用阵营',
  `model_param_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '模型参数ID',
  `prompt_template_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Prompt模板ID',
  `output_schema_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '输出SchemaID',
  `skill_dag_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'SkillDAG ID',
  `rag_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'RAG 调度ID',
  `mcp_policy_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'MCP 策略ID',
  `runtime_config_json` JSON DEFAULT NULL COMMENT '运行配置',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_runtime_profile_code` (`profile_code`),
  KEY `idx_deal_runtime_profile_camp` (`agent_camp`),
  KEY `idx_deal_runtime_profile_model_param` (`model_param_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent 运行配置档案';

CREATE TABLE `deal_agent_run_task` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `run_code` VARCHAR(80) DEFAULT NULL COMMENT '运行编码',
  `project_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '项目ID',
  `agent_type` VARCHAR(60) NOT NULL COMMENT 'Agent类型',
  `agent_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Agent ID',
  `scenario` VARCHAR(80) DEFAULT NULL COMMENT '运行场景',
  `runtime_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '运行配置档案ID',
  `task_status` VARCHAR(40) NOT NULL DEFAULT 'pending' COMMENT '任务状态',
  `input_ref` VARCHAR(200) DEFAULT NULL COMMENT '输入引用',
  `output_ref` VARCHAR(200) DEFAULT NULL COMMENT '输出引用',
  `mock_result_json` JSON DEFAULT NULL COMMENT 'Mock结果',
  `final_output_json` JSON DEFAULT NULL COMMENT '最终输出',
  `error_message` TEXT DEFAULT NULL COMMENT '错误信息',
  `stream_enabled` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否流式',
  `started_at` DATETIME DEFAULT NULL COMMENT '开始时间',
  `finished_at` DATETIME DEFAULT NULL COMMENT '完成时间',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_agent_run_code` (`run_code`),
  KEY `idx_deal_agent_run_project` (`project_id`),
  KEY `idx_deal_agent_run_type` (`agent_type`),
  KEY `idx_deal_agent_run_scenario` (`scenario`),
  KEY `idx_deal_agent_run_runtime` (`runtime_profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent 运行任务';

CREATE TABLE `deal_agent_run_event` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `run_id` BIGINT UNSIGNED NOT NULL COMMENT '运行任务ID',
  `run_code` VARCHAR(80) NOT NULL COMMENT '运行编码',
  `project_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '项目ID',
  `event_type` VARCHAR(40) NOT NULL COMMENT '事件类型',
  `node_id` VARCHAR(100) DEFAULT NULL COMMENT '节点ID',
  `sequence` INT NOT NULL DEFAULT 0 COMMENT '事件序号',
  `content` TEXT DEFAULT NULL COMMENT 'Token或文本',
  `payload_json` JSON DEFAULT NULL COMMENT '事件载荷',
  `trace_id` VARCHAR(120) DEFAULT NULL COMMENT 'Trace ID',
  `happened_at` DATETIME DEFAULT NULL COMMENT '发生时间',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_run_event_run` (`run_id`),
  KEY `idx_deal_run_event_code` (`run_code`),
  KEY `idx_deal_run_event_project` (`project_id`),
  KEY `idx_deal_run_event_type` (`event_type`),
  KEY `idx_deal_run_event_node` (`node_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent 运行事件';

CREATE TABLE `deal_rag_run` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `run_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '运行任务ID',
  `run_code` VARCHAR(80) DEFAULT NULL COMMENT '运行编码',
  `profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'RAG 调度ID',
  `project_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '项目ID',
  `query_text` VARCHAR(500) NOT NULL COMMENT '检索问题',
  `collection_ids_json` JSON DEFAULT NULL COMMENT '集合ID',
  `hits_json` JSON DEFAULT NULL COMMENT '检索命中',
  `latency_ms` INT DEFAULT NULL COMMENT '耗时毫秒',
  `retrieval_backend` VARCHAR(60) NOT NULL DEFAULT 'redis_kv_mysql_fallback' COMMENT '检索后端',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_rag_run_run` (`run_id`),
  KEY `idx_deal_rag_run_code` (`run_code`),
  KEY `idx_deal_rag_run_project` (`project_id`),
  KEY `idx_deal_rag_run_profile` (`profile_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='RAG 检索运行记录';

CREATE TABLE `deal_solution_baseline` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `quote_floor` DECIMAL(14,2) DEFAULT NULL COMMENT '报价底线',
  `quote_target` DECIMAL(14,2) DEFAULT NULL COMMENT '目标报价',
  `cycle_floor_days` INT DEFAULT NULL COMMENT '周期底线',
  `scope_boundary_json` JSON DEFAULT NULL COMMENT '范围边界',
  `payment_baseline_json` JSON DEFAULT NULL COMMENT '付款底线',
  `acceptance_baseline_json` JSON DEFAULT NULL COMMENT '验收底线',
  `legal_redline_json` JSON DEFAULT NULL COMMENT '法务红线',
  `version` VARCHAR(40) NOT NULL DEFAULT 'v1' COMMENT '版本',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_baseline_project` (`project_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='方案与底线管理';

CREATE TABLE `deal_vendor_initial_assessment` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `technical_result_json` JSON DEFAULT NULL COMMENT '技术评估',
  `delivery_result_json` JSON DEFAULT NULL COMMENT '交付评估',
  `finance_result_json` JSON DEFAULT NULL COMMENT '财务评估',
  `legal_result_json` JSON DEFAULT NULL COMMENT '法务评估',
  `sales_result_json` JSON DEFAULT NULL COMMENT '销售评估',
  `executive_result_json` JSON DEFAULT NULL COMMENT '总经理评估',
  `overall_score` DECIMAL(6,2) DEFAULT NULL COMMENT '综合评分',
  `assessment_status` VARCHAR(40) NOT NULL DEFAULT 'mocked' COMMENT '评估状态',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_assessment_project` (`project_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='乙方初评';

CREATE TABLE `deal_buyer_pressure_test` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `buyer_profile_template_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '甲方画像模板ID',
  `pressure_types_json` JSON DEFAULT NULL COMMENT '压力类型',
  `pressure_result_json` JSON DEFAULT NULL COMMENT '压力测试结果',
  `risk_level` VARCHAR(40) DEFAULT NULL COMMENT '风险等级',
  `test_status` VARCHAR(40) NOT NULL DEFAULT 'mocked' COMMENT '测试状态',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_pressure_project` (`project_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='甲方压力测试';

CREATE TABLE `deal_user_intervention` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `round_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '回合ID',
  `intervention_type` VARCHAR(60) NOT NULL COMMENT '介入类型',
  `buyer_feedback` TEXT COMMENT '甲方反馈',
  `baseline_changes_json` JSON DEFAULT NULL COMMENT '底线变化',
  `selected_strategy` VARCHAR(80) DEFAULT NULL COMMENT '乙方策略',
  `edited_reply` TEXT COMMENT '编辑后的外发回复',
  `operator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '操作人ID',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_intervention_project` (`project_id`),
  KEY `idx_deal_intervention_round` (`round_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户介入面板记录';

CREATE TABLE `deal_confrontation_round` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `round_no` INT NOT NULL COMMENT '回合序号',
  `pressure_type` VARCHAR(60) NOT NULL COMMENT '压力类型',
  `buyer_action` TEXT COMMENT '甲方动作',
  `advisor_suggestion_json` JSON DEFAULT NULL COMMENT '乙方顾问建议',
  `user_strategy` VARCHAR(80) DEFAULT NULL COMMENT '用户选择策略',
  `external_reply` TEXT COMMENT '对外回复',
  `round_result` VARCHAR(80) DEFAULT NULL COMMENT '回合结果',
  `risk_delta_json` JSON DEFAULT NULL COMMENT '风险变化',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_round_project_no` (`project_id`,`round_no`),
  KEY `idx_deal_round_pressure` (`pressure_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对抗回合记录';

CREATE TABLE `deal_final_communication_script` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `script_type` VARCHAR(60) NOT NULL COMMENT '话术类型',
  `content` TEXT NOT NULL COMMENT '话术内容',
  `tone` VARCHAR(60) DEFAULT NULL COMMENT '语气',
  `must_not_commit_json` JSON DEFAULT NULL COMMENT '不可承诺点',
  `alternative_scripts_json` JSON DEFAULT NULL COMMENT '备选话术',
  `version` VARCHAR(40) NOT NULL DEFAULT 'v1' COMMENT '版本',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_final_script_project` (`project_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='最终沟通话术';

CREATE TABLE `deal_intake_decision_report` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
  `decision` VARCHAR(60) NOT NULL COMMENT '接单建议',
  `decision_score` DECIMAL(6,2) DEFAULT NULL COMMENT '决策分',
  `pricing_strategy_json` JSON DEFAULT NULL COMMENT '报价策略',
  `concession_path_json` JSON DEFAULT NULL COMMENT '让步路径',
  `risk_redlines_json` JSON DEFAULT NULL COMMENT '风险红线',
  `communication_summary` TEXT COMMENT '沟通摘要',
  `report_ref` VARCHAR(240) DEFAULT NULL COMMENT '报告文件引用',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_decision_project` (`project_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='项目接单决策报告';

CREATE TABLE `deal_agent_trace_index` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `project_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '项目ID',
  `round_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '回合ID',
  `agent_run_task_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Agent任务ID',
  `trace_type` VARCHAR(60) NOT NULL COMMENT 'Trace类型',
  `summary` TEXT COMMENT '摘要',
  `mongo_ref` VARCHAR(200) DEFAULT NULL COMMENT 'Mongo引用',
  `related_entity_type` VARCHAR(80) DEFAULT NULL COMMENT '关联实体类型',
  `related_entity_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '关联实体ID',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '更新人',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT '删除时间',
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否软删除',
  PRIMARY KEY (`id`),
  KEY `idx_deal_trace_project` (`project_id`),
  KEY `idx_deal_trace_round` (`round_id`),
  KEY `idx_deal_trace_task` (`agent_run_task_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent Trace 索引';

DELETE FROM `deal_route_permission`;
INSERT INTO `deal_route_permission`
(`id`,`menu_level_1`,`menu_level_2`,`route_path`,`permission_code`,`stage`,`component_path`,`sort`)
VALUES
(1,'数据管理','需求管理','/deal/data/requirements','deal:data:requirements:view','P0','views/DealWarRoom/Data/RequirementManagement',1),
(2,'数据管理','数据挖掘','/deal/data/mining','deal:data:mining:view','P0','views/DealWarRoom/Data/DataMining',2),
(6,'乙方画像配置','乙方画像配置','/deal/vendor/profile-settings','deal:vendor:profile:view','P0','views/DealWarRoom/VendorConfig/OperationSettings',6),
(7,'甲方画像配置','甲方画像配置','/deal/buyer/profile-settings','deal:buyer:profile:view','P0','views/DealWarRoom/BuyerConfig/OperationSettings',7),
(8,'Agent 角色配置','模型与密钥','/deal/agent-config/model-providers','deal:agent-config:model-provider:view','P0','views/DealWarRoom/AgentConfig/ModelProvider',8),
(9,'Agent 角色配置','能力编排中心','/deal/agent-config/capabilities','deal:agent-config:capability:view','P0','views/DealWarRoom/AgentConfig/CapabilityCenter',9),
(10,'Agent 角色配置','Agent 编排中心','/deal/agent-config/orchestration','deal:agent-config:orchestration:view','P0','views/DealWarRoom/AgentConfig/AgentOrchestration',10),
(11,'Agent 角色配置','阵营画像绑定权限','/deal/agent-config/orchestration','deal:agent-config:orchestration-binding:view','P0','views/DealWarRoom/AgentConfig/AgentOrchestration',11),
(12,'Agent 角色配置','模型参数权限','/deal/agent-config/model-providers','deal:agent-config:model-param:view','P0','views/DealWarRoom/AgentConfig/ModelProvider',12),
(13,'Agent 角色配置','Prompt 权限','/deal/agent-config/capabilities','deal:agent-config:prompt:view','P0','views/DealWarRoom/AgentConfig/CapabilityCenter',13),
(14,'Agent 角色配置','输出 Schema 权限','/deal/agent-config/capabilities','deal:agent-config:output-schema:view','P0','views/DealWarRoom/AgentConfig/CapabilityCenter',14),
(15,'Agent 角色配置','Skill DAG 权限','/deal/agent-config/capabilities','deal:agent-config:skill-dag:view','P0','views/DealWarRoom/AgentConfig/CapabilityCenter',15),
(16,'Agent 角色配置','RAG 调度权限','/deal/agent-config/capabilities','deal:agent-config:rag-profile:view','P0','views/DealWarRoom/AgentConfig/CapabilityCenter',16),
(17,'Agent 角色配置','MCP 管理权限','/deal/agent-config/capabilities','deal:agent-config:mcp:manage','P0','views/DealWarRoom/AgentConfig/CapabilityCenter',17),
(18,'对抗工作台','对抗工作台','/deal/workbench','deal:workbench:view','P0','views/DealWarRoom/Workbench/Workbench',18),
(19,'对抗工作台','执行工作台动作','/deal/workbench','deal:workbench:execute','P0','views/DealWarRoom/Workbench/Workbench',19);

INSERT INTO `deal_opportunity_project`
(`id`,`project_name`,`customer_name`,`customer_industry`,`customer_type`,`budget_range`,`expected_amount`,`expected_cycle_days`,`project_stage`,`source_channel`,`summary`,`sort`)
VALUES
(1,'华东制造集团供应链协同平台一期','华东制造集团','制造业','strategic_customer','80万-120万',1180000.00,90,'reported','销售转介绍','甲方希望建设供应链协同平台一期，包含供应商门户、订单协同、基础报表和对接 ERP。甲方预算紧、希望 60 天上线，并要求验收后付款比例较高。',1),
(2,'北城连锁零售会员数据看板','北城连锁零售','零售业','normal_customer','30万-50万',480000.00,45,'draft','官网线索','客户希望先做会员数据看板，材料尚不完整，等待补充接口清单。',2);

INSERT INTO `deal_requirement`
(`id`,`project_id`,`requirement_code`,`requirement_title`,`buyer_name`,`business_scenario`,`budget_range`,`priority`,`requirement_status`,`summary`,`scope_json`,`pain_points_json`,`stakeholders_json`,`tags_json`,`sort`)
VALUES
(1,1,'REQ-2026-001','供应链协同平台一期需求','华东制造集团','供应链协同与 ERP 对接','80万-120万','high','confirmed','一期范围包括供应商门户、订单协同、基础报表和 ERP 对接，甲方希望 60 天上线。','["供应商门户","订单协同","基础报表","ERP 对接"]','["预算紧","上线周期短","验收边界需拆分"]','[{"role":"采购","name":"采购经理"},{"role":"业务","name":"供应链负责人"},{"role":"IT","name":"信息化负责人"}]','["制造业","供应链","ERP","高优先级"]',1),
(2,2,'REQ-2026-002','会员数据看板初始需求','北城连锁零售','会员运营数据分析','30万-50万','medium','analyzing','客户先做会员数据看板，数据源与指标口径仍待补充。','["会员数据看板","指标口径梳理","数据源对接"]','["数据源不完整","指标定义未冻结"]','[{"role":"业务","name":"会员运营负责人"},{"role":"IT","name":"数据接口负责人"}]','["零售","数据看板","待补充"]',2);

INSERT INTO `deal_project_material`
(`id`,`project_id`,`requirement_id`,`material_category`,`material_type`,`title`,`source_type`,`source_url`,`communication_channel`,`occurred_at`,`participants_json`,`evidence_json`,`bucket`,`object_name`,`file_url`,`file_hash`,`file_size`,`content_type`,`summary`,`parse_status`,`parsed_text_id`,`tags_json`,`sort`)
VALUES
(1,1,1,'requirement_file','requirement_doc','供应链协同平台一期需求说明','upload',NULL,NULL,NULL,'[]','[{"field":"scope","source":"requirement.docx"}]','deal-war-room','materials/2026/demo/project-1/requirement.docx','http://127.0.0.1:9000/deal-war-room/materials/2026/demo/project-1/requirement.docx','sha256-demo-req-001',256000,'application/vnd.openxmlformats-officedocument.wordprocessingml.document','需求包含供应商门户、订单协同、报表和 ERP 对接。甲方希望 60 天上线。','parsed','mongo:material_text:1','["需求","范围","ERP","60天"]',1),
(2,1,1,'communication_record','buyer_feedback','甲方第一轮反馈纪要','manual',NULL,'会议纪要','2026-06-24 16:00:00','[{"name":"采购经理","role":"甲方采购"},{"name":"销售负责人","role":"乙方销售"}]','[{"field":"price_pressure","quote":"总价降到 95 万以内"}]',NULL,NULL,NULL,NULL,NULL,'text/plain','甲方认为报价偏高，要求总价降到 95 万以内，同时增加移动端审批。','parsed','mongo:material_text:2','["压价","扩范围","移动端"]',2),
(3,1,1,'communication_record','budget_hint','预算与付款偏好线索','manual',NULL,'电话沟通','2026-06-25 11:20:00','[{"name":"采购经理","role":"甲方采购"}]','[{"field":"budget","quote":"预算上限约 100 万"}]',NULL,NULL,NULL,NULL,NULL,'text/plain','采购口头透露预算上限约 100 万，付款倾向 10%-40%-50%，尾款验收后 120 天。','parsed','mongo:material_text:3','["预算","付款","尾款"]',3),
(4,2,2,'requirement_file','requirement_doc','会员数据看板初始需求','upload',NULL,NULL,NULL,'[]','[{"field":"scope","source":"requirement.pdf"}]','deal-war-room','materials/2026/demo/project-2/requirement.pdf','http://127.0.0.1:9000/deal-war-room/materials/2026/demo/project-2/requirement.pdf','sha256-demo-req-002',128000,'application/pdf','客户只提供了看板目标，缺少数据源和指标口径。','pending',NULL,'["看板","数据源待补充"]',4);

INSERT INTO `deal_material_parse_record`
(`id`,`material_id`,`parser_type`,`parse_status`,`paragraph_count`,`text_length`,`error_message`,`started_at`,`finished_at`,`result_ref`)
VALUES
(1,1,'docx_parser','succeeded',42,12600,NULL,'2026-06-27 09:10:00','2026-06-27 09:10:08','mongo:material_text:1'),
(2,2,'plain_text','succeeded',8,1200,NULL,'2026-06-27 09:12:00','2026-06-27 09:12:01','mongo:material_text:2'),
(3,3,'plain_text','succeeded',6,820,NULL,'2026-06-27 09:13:00','2026-06-27 09:13:01','mongo:material_text:3');

INSERT INTO `deal_crawler_source`
(`id`,`name`,`source_type`,`base_url`,`auth_type`,`config_json`,`enabled`,`sort`)
VALUES
(1,'公开招投标公告站','public_tender','https://example-tender.local','none','{"rateLimitPerMinute": 20, "allowedDomains": ["example-tender.local"]}',1,1);

INSERT INTO `deal_crawler_mining_task`
(`id`,`source_id`,`task_name`,`keywords_json`,`buyer_keyword`,`search_scope`,`provider`,`crawl_depth`,`use_model_extract`,`schedule_type`,`task_status`,`last_run_at`,`next_run_at`,`result_count`,`sort`)
VALUES
(1,1,'华东制造集团公开情报挖掘','["华东制造集团","供应链协同","制造业","ERP对接","验收"]','华东制造集团','tender','searxng',1,1,'manual','succeeded','2026-06-27 08:50:00',NULL,1,1);

INSERT INTO `deal_crawler_result`
(`id`,`task_id`,`buyer_keyword`,`source_category`,`title`,`url`,`publish_time`,`content_hash`,`summary`,`content_markdown`,`extracted_json`,`confidence_score`,`ingest_status`,`raw_ref`,`matched_tags_json`,`sort`)
VALUES
(1,1,'华东制造集团','tender_award','某制造企业供应链协同平台采购公告','https://example-tender.local/case/2026/001','2026-06-20 10:00:00','sha256-crawler-result-001','同类项目要求 90 天交付，付款为 30%-40%-30%，验收标准按模块验收。','同类项目公开公告显示，制造业供应链协同平台常见周期为 90 天，付款为 30%-40%-30%。','{"company_name":"华东制造集团","info_type":"tender_award","profile_fields":{"historical_deals":"供应链协同平台常见周期为 90 天，付款为 30%-40%-30%。","evidence_source":"https://example-tender.local/case/2026/001"},"procurement_signals":["公开招标","成交"]}',0.7800,'collected','mongo:crawler_raw:1','["同类项目","付款参考","周期参考"]',1);

INSERT INTO `deal_buyer_intel_record`
(`id`,`task_id`,`buyer_keyword`,`company_name`,`info_type`,`title`,`source_url`,`publish_time`,`summary`,`extracted_json`,`confidence_score`,`evidence_json`,`sort`)
VALUES
(1,1,'华东制造集团','华东制造集团','tender_award','某制造企业供应链协同平台采购公告','https://example-tender.local/case/2026/001','2026-06-20 10:00:00','同类项目要求 90 天交付，付款为 30%-40%-30%，验收标准按模块验收。','{"company_basic_info":"","historical_deals":"供应链协同平台常见周期为 90 天，付款为 30%-40%-30%。","procurement_preference":["公开招标","模块验收"],"budget_sensitivity":"关注总价与尾款账期"}',0.7800,'[{"title":"某制造企业供应链协同平台采购公告","url":"https://example-tender.local/case/2026/001"}]',1);

INSERT INTO `deal_crawler_log`
(`id`,`task_id`,`run_id`,`level`,`message`,`detail_json`,`happened_at`)
VALUES
(1,1,'run-20260627-085000','info','采集完成，命中 1 条同类项目公告','{"fetched": 12, "matched": 1, "deduped": 0}','2026-06-27 08:50:15');

INSERT INTO `deal_history_project`
(`id`,`buyer_name`,`project_name`,`tender_title`,`customer_industry`,`customer_type`,`region`,`procurement_method`,`project_amount`,`quoted_amount`,`final_amount`,`winning_vendor`,`winning_amount`,`publish_time`,`source_url`,`gross_margin`,`delivery_days`,`result`,`risk_tags_json`,`scoring_criteria_json`,`key_requirements_json`,`competitors_json`,`evidence_json`,`review_summary`,`sort`)
VALUES
(1,'华南汽配集团','华南汽配供应商门户项目','华南汽配集团供应商门户建设项目','制造业','strategic_customer','华南','公开招标',980000.00,1120000.00,980000.00,'本方公司',980000.00,'2025-11-18 10:00:00','https://example-tender.local/history/001',0.2850,95,'accepted','["压价","ERP对接","验收边界"]','{"price":35,"technical":35,"delivery":20,"service":10}','["供应商门户","ERP 对接","分模块验收"]','[{"name":"竞品A","strategy":"低价"},{"name":"竞品B","strategy":"本地服务"}]','[{"title":"中标公告","url":"https://example-tender.local/history/001"}]','最终接受 12.5% 降价，但换取 30% 预付款和分模块验收，避免尾款过度后置。',1),
(2,'西部装备集团','西部装备售后服务平台','西部装备售后服务平台升级项目','制造业','normal_customer','西部','竞争性磋商',760000.00,820000.00,690000.00,'竞品A',690000.00,'2025-09-12 10:00:00','https://example-tender.local/history/002',0.1200,70,'loss_warning','["低毛利","范围蔓延","尾款拖延"]','{"price":45,"technical":30,"delivery":15,"service":10}','["售后服务流程","移动端工单","接口扩展"]','[{"name":"竞品A","strategy":"压低首期价格"}]','[{"title":"成交公告","url":"https://example-tender.local/history/002"}]','报价让步未绑定范围冻结，后期新增接口导致毛利大幅下降。',2);

INSERT INTO `deal_history_project_lesson`
(`id`,`history_project_id`,`lesson_type`,`title`,`description`,`impact`,`suggestion`,`sort`)
VALUES
(1,1,'payment','降价必须换付款节点','战略客户可以让价，但必须绑定预付款或里程碑验收。','保护现金流','压价超过 10% 时要求预付款不低于 30%。',1),
(2,2,'scope','免费新增需求会吞掉毛利','未冻结范围导致交付团队额外投入 20 人天。','毛利下降','任何新增模块必须进入变更单或二期范围。',2);

INSERT INTO `deal_data_cleaning_rule`
(`id`,`rule_name`,`rule_type`,`target_type`,`config_json`,`version`,`enabled`,`description`,`sort`)
VALUES
(1,'项目材料基础清洗规则','chunking','project_material','{"removeEmptyLines": true, "normalizeWhitespace": true, "chunkSize": 800, "overlap": 120}','v1',1,'用于项目材料入 RedisKV 前的简单文本清洗和切块。',1);

INSERT INTO `deal_field_mapping_rule`
(`id`,`rule_id`,`source_field`,`target_field`,`transform_type`,`default_value`,`required`,`sort`)
VALUES
(1,1,'客户名称','customer_name','copy',NULL,1,1),
(2,1,'预算范围','budget_range','copy','未知',0,2),
(3,1,'交付周期','expected_cycle_days','number_extract',NULL,0,3);

INSERT INTO `deal_vector_collection`
(`id`,`name`,`code`,`description`,`embedding_model`,`dimension`,`storage_backend`,`redis_prefix`,`doc_count`,`chunk_count`,`sort`)
VALUES
(1,'项目材料 RedisKV 临时知识库','project_materials_demo','第一阶段以 RedisKV 保存切块、关键词倒排和占位 embedding。','mock-embedding-v1',0,'redis_kv','deal:vector:project_materials_demo',2,3,1);

INSERT INTO `deal_vector_document`
(`id`,`collection_id`,`source_type`,`source_id`,`title`,`material_id`,`content_hash`,`chunk_count`,`ingest_status`,`last_ingest_at`,`sort`)
VALUES
(1,1,'project_material',1,'供应链协同平台一期需求说明',1,'sha256-demo-req-001',2,'succeeded','2026-06-27 09:20:00',1),
(2,1,'crawler_result',1,'某制造企业供应链协同平台采购公告',NULL,'sha256-crawler-result-001',1,'succeeded','2026-06-27 09:21:00',2);

INSERT INTO `deal_vector_chunk_meta`
(`id`,`collection_id`,`document_id`,`chunk_key`,`chunk_index`,`text_preview`,`token_count`,`metadata_json`,`sort`)
VALUES
(1,1,1,'deal:vector:project_materials_demo:chunk:req-001-0001',1,'一期范围包括供应商门户、订单协同、基础报表和 ERP 对接。甲方希望 60 天上线。',96,'{"tokens":["范围","ERP","60天"],"source":"requirement_doc","projectId":1}',1),
(2,1,1,'deal:vector:project_materials_demo:chunk:req-001-0002',2,'验收方式要求一次性整体验收，乙方建议拆分为模块验收。',72,'{"tokens":["验收","模块验收"],"source":"requirement_doc","projectId":1}',2),
(3,1,2,'deal:vector:project_materials_demo:chunk:crawler-001-0001',1,'同类项目公开公告显示，制造业供应链协同平台常见周期为 90 天，付款为 30%-40%-30%。',88,'{"tokens":["同类项目","90天","付款"],"source":"crawler_result","projectId":1}',3);

INSERT INTO `deal_vector_retrieval_test`
(`id`,`collection_id`,`query_text`,`top_k`,`filter_json`,`result_json`,`latency_ms`,`retrieval_backend`,`sort`)
VALUES
(1,1,'制造业供应链项目合理交付周期和付款比例',3,'{"projectId":1}','[{"chunkKey":"deal:vector:project_materials_demo:chunk:crawler-001-0001","score":0.83},{"chunkKey":"deal:vector:project_materials_demo:chunk:req-001-0001","score":0.71}]',8,'redis_kv_mock',1);





























INSERT INTO `deal_prompt_template`
(`id`,`template_name`,`template_type`,`version`,`content`,`variables_json`,`enabled`,`sort`)
VALUES
(1,'乙方顾问初评 Prompt','vendor_advisor','v1','你是乙方{advisor_type}顾问，请基于项目材料、乙方配置和底线输出结构化初评，不要替乙方做正式承诺。','["advisor_type","project","materials","baseline"]',1,1),
(2,'甲方对抗施压 Prompt','buyer_opponent','v1','你是模拟甲方对抗 Agent，请基于甲方画像和压力策略生成压价、压周期、扩范围、验收、付款或质疑报价动作。','["buyer_profile","pressure_strategy","project"]',1,2),
(3,'裁判复盘 Prompt','review_agent','v1','你是裁判复盘 Agent，请评估利润、交付、法务、现金流、成交概率和沟通质量，只输出可追溯结论。','["rounds","interventions","baseline","assessment"]',1,3);

INSERT INTO `deal_tool_permission`
(`id`,`tool_name`,`tool_type`,`permission_scope`,`config_json`,`enabled`,`sort`)
VALUES
(1,'project_material_reader','reader','vendor_advisor,buyer_opponent,review_agent','{"read":["deal_requirement","deal_project_material","deal_buyer_intel_record","deal_history_project","deal_vector_*"]}',1,1),
(2,'baseline_reader','reader','vendor_advisor,review_agent','{"read":["deal_solution_baseline","deal_legal_redline"]}',1,2),
(3,'report_writer','writer','review_agent','{"write":["deal_intake_decision_report","deal_final_communication_script"]}',1,3);

INSERT INTO `deal_model_provider`
(`id`,`provider_code`,`provider_name`,`provider_type`,`base_url`,`auth_type`,`headers_json`,`enabled`,`health_status`,`sort`)
VALUES
(1,'mock','Mock 本地模型','mock',NULL,'none',NULL,0,'ok',99),
(2,'deepseek','DeepSeek OpenAI Compatible','deepseek','https://api.deepseek.com','bearer',NULL,1,'unknown',2),
(3,'zhipu','智谱 GLM OpenAI Compatible','zhipu','https://open.bigmodel.cn/api/paas/v4','bearer',NULL,1,'unknown',3),
(4,'dashscope','通义千问兼容模式','dashscope','https://dashscope.aliyuncs.com/compatible-mode/v1','bearer',NULL,1,'unknown',4),
(5,'vllm_local','本地 vLLM','vllm','http://127.0.0.1:8000','bearer',NULL,0,'unknown',5),
(6,'ollama','本地 Ollama','ollama','http://127.0.0.1:11434','none',NULL,1,'unknown',6),
(7,'open-ainext','open-ainext','openai_next','https://api.openai-next.com/v1','bearer',NULL,1,'unknown',1);

INSERT INTO `deal_model_api_key`
(`id`,`provider_id`,`key_name`,`key_prefix`,`key_hash`,`key_ciphertext`,`env_var_name`,`status`,`sort`)
VALUES
(1,2,'DeepSeek 环境变量 Key',NULL,NULL,NULL,'DEEPSEEK_API_KEY',1,1),
(2,3,'智谱 GLM 环境变量 Key',NULL,NULL,NULL,'ZHIPU_API_KEY',1,2),
(3,4,'通义兼容模式环境变量 Key',NULL,NULL,NULL,'DASHSCOPE_API_KEY',1,3),
(4,7,'open-ainext 环境变量 Key',NULL,NULL,NULL,'OPENAINEXT_API_KEY',1,4);

INSERT INTO `deal_model_deployment`
(`id`,`model_code`,`provider_id`,`api_key_id`,`model_name`,`model_type`,`model_icon_url`,`supports_stream`,`supports_tool_call`,`supports_json_mode`,`context_window`,`status`,`sort`)
VALUES
(1,'zhipu_glm4.7',3,2,'glm-4.7','chat',NULL,1,1,1,128000,1,1),
(2,'ollama_deepseek_r1',6,NULL,'deepseek-r1:latest','chat',NULL,1,0,0,8192,1,2),
(3,'zhipu_glm5.1',3,2,'glm-5.1','chat',NULL,1,1,1,128000,1,3),
(4,'deepseek-v4-flash',2,1,'deepseek-v4-flash','chat',NULL,1,1,1,128000,1,4),
(5,'deepseek-v4-pro',2,1,'deepseek-v4-pro','chat',NULL,1,1,1,128000,1,5),
(6,'gpt-5.5',7,4,'gpt-5.5','chat',NULL,1,1,1,128000,1,6),
(7,'gpt-5.4',7,4,'gpt-5.4','chat',NULL,1,1,1,128000,1,7),
(8,'gpt-5.4-pro',7,4,'gpt-5.4-pro','chat',NULL,1,1,1,128000,1,8),
(9,'gpt-5.4-mini',7,4,'gpt-5.4-mini','chat',NULL,1,1,1,128000,1,9),
(10,'gpt-5.3-codex',7,4,'gpt-5.3-codex','chat',NULL,1,1,1,128000,1,10),
(11,'gpt-5.2',7,4,'gpt-5.2','chat',NULL,1,1,1,128000,1,11),
(12,'gpt-5',7,4,'gpt-5','chat',NULL,1,1,1,128000,1,12),
(13,'gpt-4.1',7,4,'gpt-4.1','chat',NULL,1,1,1,128000,1,13),
(14,'gpt-4o',7,4,'gpt-4o','chat',NULL,1,1,1,128000,1,14),
(15,'claude-opus-4-7',7,4,'claude-opus-4-7','chat',NULL,1,1,1,200000,1,15),
(16,'claude-sonnet-4-6',7,4,'claude-sonnet-4-6','chat',NULL,1,1,1,200000,1,16),
(17,'gemini-3.1-pro-preview',7,4,'gemini-3.1-pro-preview','chat',NULL,1,1,1,128000,1,17),
(18,'gemini-2.5-pro',7,4,'gemini-2.5-pro','chat',NULL,1,1,1,128000,1,18),
(19,'qwen-plus-compatible',4,3,'qwen-plus','chat',NULL,1,1,1,128000,0,19),
(20,'vllm-local-chat',5,NULL,'local-chat','chat',NULL,1,1,1,32768,0,20);

INSERT INTO `deal_model_param_config`
(`id`,`config_name`,`model_name`,`model_deployment_id`,`temperature`,`max_tokens`,`timeout_seconds`,`retry_count`,`extra_json`,`sort`)
VALUES
(1,'稳健结构化输出','gpt-5.5',6,0.20,1800,60,1,'{"responseFormat":"json","defaultModel":"gpt-5.5","provider":"open-ainext"}',1),
(2,'甲方施压生成','gpt-5.5',6,0.60,1200,60,1,'{"responseFormat":"json","defaultModel":"gpt-5.5","provider":"open-ainext"}',2);

INSERT INTO `deal_output_schema_config`
(`id`,`schema_name`,`schema_type`,`version`,`schema_json`,`example_json`,`enabled`,`sort`)
VALUES
(1,'乙方顾问初评 Schema','vendor_assessment','v1','{"type":"object","required":["summary","riskLevel","suggestions"],"properties":{"summary":{"type":"string"},"riskLevel":{"type":"string"},"suggestions":{"type":"array"}}}','{"summary":"可承接但需条件约束","riskLevel":"medium","suggestions":["冻结范围"]}',1,1),
(2,'甲方压力测试 Schema','pressure_test','v1','{"type":"object","required":["pressureType","buyerAction","riskHint"],"properties":{"pressureType":{"type":"string"},"buyerAction":{"type":"string"},"riskHint":{"type":"string"}}}','{"pressureType":"price","buyerAction":"要求降价","riskHint":"低毛利"}',1,2),
(3,'裁判复盘报告 Schema','review_report','v1','{"type":"object","required":["decision","score","riskRedlines"],"properties":{"decision":{"type":"string"},"score":{"type":"number"},"riskRedlines":{"type":"array"}}}','{"decision":"conditional_accept","score":76,"riskRedlines":["尾款账期"]}',1,3);

INSERT INTO `deal_skill_definition`
(`id`,`skill_code`,`skill_name`,`skill_type`,`description`,`input_schema_json`,`output_schema_json`,`config_json`,`enabled`,`sort`)
VALUES
(1,'vendor_initial_assessment','乙方初评 Skill','skill','汇总技术、交付、财务、法务、销售、总经理视角。','{"type":"object"}','{"type":"object"}','{"camp":"vendor"}',1,1),
(2,'buyer_pressure_simulation','甲方压力模拟 Skill','skill','模拟压价、压周期、扩范围、卡验收、压付款、质疑报价。','{"type":"object"}','{"type":"object"}','{"camp":"buyer"}',1,2),
(3,'decision_review','裁判复盘 Skill','skill','输出接单决策、报价策略、让步路径和沟通话术。','{"type":"object"}','{"type":"object"}','{"camp":"review"}',1,3);

INSERT INTO `deal_skill_dag`
(`id`,`dag_code`,`dag_name`,`agent_camp`,`scenario`,`graph_json`,`enabled`,`version`,`sort`)
VALUES
(1,'vendor_assessment_default','乙方初评默认 DAG','vendor','vendor_assessment','{"nodes":[{"id":"rag_context","type":"rag","label":"检索项目上下文"},{"id":"cost_calc","type":"mcp_tool","tool_code":"cost_pricing_calc","label":"计算成本报价"},{"id":"llm_assessment","type":"llm","label":"生成乙方初评"},{"id":"structured_output","type":"output","label":"结构化初评结果"}],"edges":[{"from":"rag_context","to":"cost_calc"},{"from":"cost_calc","to":"llm_assessment"},{"from":"llm_assessment","to":"structured_output"}]}',1,'v1',1),
(2,'buyer_pressure_default','甲方压力默认 DAG','buyer','pressure_test','{"nodes":[{"id":"rag_context","type":"rag","label":"检索历史压力场景"},{"id":"concession_match","type":"mcp_tool","tool_code":"sales_concession_match","label":"匹配让步策略"},{"id":"llm_pressure","type":"llm","label":"生成甲方压力动作"},{"id":"structured_output","type":"output","label":"结构化压力测试结果"}],"edges":[{"from":"rag_context","to":"concession_match"},{"from":"concession_match","to":"llm_pressure"},{"from":"llm_pressure","to":"structured_output"}]}',1,'v1',2),
(3,'review_report_default','裁判复盘默认 DAG','review','decision_report','{"nodes":[{"id":"rag_context","type":"rag","label":"检索复盘上下文"},{"id":"legal_check","type":"mcp_tool","tool_code":"legal_redline_check","label":"检查法务红线"},{"id":"llm_review","type":"llm","label":"生成接单决策"},{"id":"structured_output","type":"output","label":"结构化决策报告"}],"edges":[{"from":"rag_context","to":"legal_check"},{"from":"legal_check","to":"llm_review"},{"from":"llm_review","to":"structured_output"}]}',1,'v1',3);

INSERT INTO `deal_mcp_server`
(`id`,`server_code`,`server_name`,`transport`,`endpoint`,`command`,`env_json`,`auth_json`,`enabled`,`health_status`,`sort`)
VALUES
(1,'deal_builtin','DealWarRoom 内置业务工具','builtin',NULL,NULL,NULL,NULL,1,'ok',1),
(2,'external_http_demo','外部 HTTP MCP 示例','http','http://127.0.0.1:7010/mcp/tools/call',NULL,NULL,'{"type":"none"}',0,'unknown',2);

INSERT INTO `deal_mcp_tool`
(`id`,`server_id`,`tool_code`,`tool_name`,`tool_type`,`risk_level`,`input_schema_json`,`output_schema_json`,`enabled`,`sort`)
VALUES
(1,1,'project_summary','项目摘要','builtin','low','{"type":"object","properties":{"project_id":{"type":"integer"}}}','{"type":"object"}',1,1),
(2,1,'history_project_search','历史项目检索','builtin','low','{"type":"object","properties":{"keyword":{"type":"string"}}}','{"type":"object"}',1,2),
(3,1,'cost_pricing_calc','成本报价计算','builtin','medium','{"type":"object","properties":{"person_days":{"type":"number"}}}','{"type":"object"}',1,3),
(4,1,'legal_redline_check','法务红线检查','builtin','medium','{"type":"object"}','{"type":"object"}',1,4),
(5,1,'sales_concession_match','让步策略匹配','builtin','medium','{"type":"object"}','{"type":"object"}',1,5),
(6,1,'rag_search','RAG 检索','builtin','low','{"type":"object","properties":{"query":{"type":"string"}}}','{"type":"object"}',1,6);

INSERT INTO `deal_mcp_policy`
(`id`,`policy_code`,`policy_name`,`agent_camp`,`allowed_tool_codes_json`,`denied_tool_codes_json`,`max_risk_level`,`enabled`,`sort`)
VALUES
(1,'vendor_default_policy','乙方顾问默认 MCP 策略','vendor','["project_summary","history_project_search","cost_pricing_calc","legal_redline_check","sales_concession_match","rag_search"]','[]','medium',1,1),
(2,'buyer_default_policy','甲方对抗默认 MCP 策略','buyer','["project_summary","history_project_search","sales_concession_match","rag_search"]','["cost_pricing_calc"]','medium',1,2),
(3,'review_default_policy','裁判复盘默认 MCP 策略','review','["project_summary","history_project_search","cost_pricing_calc","legal_redline_check","sales_concession_match","rag_search"]','[]','high',1,3);

INSERT INTO `deal_rag_profile`
(`id`,`profile_code`,`profile_name`,`collection_ids_json`,`top_k`,`query_rewrite_model_id`,`rerank_model_id`,`prompt_template`,`enabled`,`sort`)
VALUES
(1,'project_materials_default','项目材料与历史项目默认 RAG','[1]',5,NULL,NULL,'请只引用项目材料、历史项目和切块检索命中的事实，不要编造合同条件。',1,1);

INSERT INTO `deal_camp_profile`
(`id`,`camp`,`profile_code`,`profile_name`,`version`,`source_digest`,`profile_text`,`profile_json`,`enabled`,`status`,`sort`)
VALUES
(1,'vendor','vendor_profile_default','乙方默认画像','v1','seed-vendor','乙方整体画像：以需求卡片、需求材料、甲方情报、采集结果、历史项目、向量集合和清洗规则作为可用事实资产。乙方目标是在不编造规则的前提下，由各角色围绕技术可行性、交付边界、报价依据、法务风险、销售沟通和最终接单决策进行分析。','{"camp":"vendor","source":"seed","principle":"only use selected data scopes"}',1,1,1),
(2,'buyer','buyer_profile_default','甲方默认画像','v1','seed-buyer','甲方整体画像：以需求卡片、需求材料、甲方情报、历史项目、采集结果和向量集合为事实来源，模拟采购、业务、技术、财务和总经理视角的预算、周期、范围、验收和付款压力。','{"camp":"buyer","source":"seed","principle":"only use selected data scopes"}',1,1,1);

INSERT INTO `deal_camp_profile_data_scope`
(`profile_id`,`source_type`,`source_id`,`purpose`,`required`,`weight`,`enabled`,`status`,`sort`)
VALUES
(1,'requirement',1,'profile_context',1,1.000,1,1,1),
(1,'project_material',1,'profile_context',1,1.000,1,1,2),
(1,'project_material',2,'profile_context',0,0.800,1,1,3),
(1,'buyer_intel',1,'profile_context',0,0.800,1,1,4),
(1,'crawler_result',1,'profile_context',0,0.600,1,1,5),
(1,'history_project',1,'profile_context',0,0.800,1,1,6),
(1,'history_project',2,'profile_context',0,0.800,1,1,7),
(1,'vector_collection',1,'profile_context',1,1.000,1,1,8),
(1,'cleaning_rule',1,'profile_context',0,0.500,1,1,9),
(2,'requirement',1,'profile_context',1,1.000,1,1,1),
(2,'project_material',1,'profile_context',1,1.000,1,1,2),
(2,'project_material',2,'profile_context',0,0.800,1,1,3),
(2,'buyer_intel',1,'profile_context',1,1.000,1,1,4),
(2,'crawler_result',1,'profile_context',0,0.800,1,1,5),
(2,'history_project',1,'profile_context',0,0.800,1,1,6),
(2,'history_project',2,'profile_context',0,0.800,1,1,7),
(2,'vector_collection',1,'profile_context',1,1.000,1,1,8),
(2,'cleaning_rule',1,'profile_context',0,0.500,1,1,9);

INSERT INTO `deal_role_profile_snapshot`
(`id`,`profile_id`,`camp`,`role_code`,`role_name`,`role_type`,`profile_text`,`profile_json`,`source_digest`,`enabled`,`status`,`sort`)
VALUES
(1,1,'vendor','technical','乙方技术顾问','advisor','技术顾问只读取乙方默认画像授权的数据，重点判断接口、架构、数据安全和可承接范围。','{"roleCode":"technical","camp":"vendor"}','seed-vendor',1,1,1),
(2,1,'vendor','delivery','乙方交付顾问','advisor','交付顾问只读取乙方默认画像授权的数据，重点判断周期、里程碑、资源投入和验收路径。','{"roleCode":"delivery","camp":"vendor"}','seed-vendor',1,1,2),
(3,1,'vendor','finance','乙方财务顾问','advisor','财务顾问只读取乙方默认画像授权的数据，重点判断成本、报价依据、现金流和付款风险。','{"roleCode":"finance","camp":"vendor"}','seed-vendor',1,1,3),
(4,1,'vendor','legal','乙方法务顾问','advisor','法务顾问只读取乙方默认画像授权的数据，重点判断责任边界、验收条款、付款条件和知识产权风险。','{"roleCode":"legal","camp":"vendor"}','seed-vendor',1,1,4),
(5,1,'vendor','sales','乙方销售顾问','advisor','销售顾问只读取乙方默认画像授权的数据，重点组织客户沟通、让步交换和推进节奏。','{"roleCode":"sales","camp":"vendor"}','seed-vendor',1,1,5),
(6,1,'vendor','executive','乙方总经理决策','primary','总经理主 Agent 读取全部乙方子 Agent 输出和画像授权数据，负责形成最终清单和是否发出的判断。','{"roleCode":"executive","camp":"vendor","primary":true}','seed-vendor',1,1,6),
(7,2,'buyer','procurement','甲方采购经理','opponent','采购经理只读取甲方默认画像授权的数据，重点模拟价格、付款和供应商比较压力。','{"roleCode":"procurement","camp":"buyer"}','seed-buyer',1,1,1),
(8,2,'buyer','business','甲方业务负责人','opponent','业务负责人只读取甲方默认画像授权的数据，重点模拟范围、上线目标和业务满意度压力。','{"roleCode":"business","camp":"buyer"}','seed-buyer',1,1,2),
(9,2,'buyer','technical','甲方技术评审','opponent','技术评审只读取甲方默认画像授权的数据，重点模拟接口、架构、验收标准和技术风险质疑。','{"roleCode":"technical","camp":"buyer"}','seed-buyer',1,1,3),
(10,2,'buyer','finance','甲方财务预算','opponent','财务预算角色只读取甲方默认画像授权的数据，重点模拟预算冻结、账期和付款比例压力。','{"roleCode":"finance","camp":"buyer"}','seed-buyer',1,1,4),
(11,2,'buyer','executive','甲方总经理决策','primary','甲方主 Agent 读取全部甲方子 Agent 输出和画像授权数据，负责形成最终认可、继续压测或终止判断。','{"roleCode":"executive","camp":"buyer","primary":true}','seed-buyer',1,1,5);

INSERT INTO `deal_agent_orchestration_binding`
(`id`,`camp`,`camp_profile_id`,`enabled`,`status`,`sort`)
VALUES
(1,'vendor',1,1,1,1),
(2,'buyer',2,1,1,2);

INSERT INTO `deal_agent_runtime_profile`
(`id`,`profile_code`,`profile_name`,`agent_camp`,`model_param_id`,`prompt_template_id`,`output_schema_id`,`skill_dag_id`,`rag_profile_id`,`mcp_policy_id`,`runtime_config_json`,`enabled`,`sort`)
VALUES
(1,'vendor_default_runtime','乙方顾问默认运行配置','vendor',1,1,1,1,1,1,'{"stream":true,"jsonMode":true}',1,1),
(2,'buyer_default_runtime','甲方对抗默认运行配置','buyer',2,2,2,2,1,2,'{"stream":true,"pressureTypes":["price","schedule","scope","acceptance","payment","challenge"]}',1,2),
(3,'review_default_runtime','裁判复盘默认运行配置','review',1,3,3,3,1,3,'{"stream":true,"jsonMode":true}',1,3);

INSERT INTO `deal_vendor_advisor_agent`
(`id`,`agent_name`,`advisor_type`,`role_profile_id`,`prompt_template_id`,`model_param_id`,`output_schema_id`,`runtime_profile_id`,`is_primary`,`enabled`,`sort`)
VALUES
(1,'技术顾问 Agent','technical',1,1,1,1,1,0,1,1),
(2,'交付顾问 Agent','delivery',2,1,1,1,1,0,1,2),
(3,'财务顾问 Agent','finance',3,1,1,1,1,0,1,3),
(4,'法务顾问 Agent','legal',4,1,1,1,1,0,1,4),
(5,'销售顾问 Agent','sales',5,1,1,1,1,0,1,5),
(6,'总经理决策 Agent','executive',6,1,1,1,1,1,1,6);

INSERT INTO `deal_buyer_opponent_agent`
(`id`,`agent_name`,`buyer_profile_template_id`,`pressure_types_json`,`prompt_template_id`,`model_param_id`,`output_schema_id`,`runtime_profile_id`,`is_primary`,`enabled`,`sort`)
VALUES
(1,'强势采购甲方对抗 Agent',NULL,'["price","schedule","scope","acceptance","payment","quotation_challenge"]',2,2,2,2,1,1,1);

INSERT INTO `deal_review_agent`
(`id`,`agent_name`,`review_dimensions_json`,`prompt_template_id`,`model_param_id`,`output_schema_id`,`runtime_profile_id`,`enabled`,`sort`)
VALUES
(1,'项目接单裁判复盘 Agent','["profit","delivery","legal","cashflow","deal_probability","communication_quality"]',3,1,3,3,1,1);


-- BEGIN merged advisor runtime profile expansion
-- Source: data/deal_war_room_advisor_runtime_profiles.sql
SET @vendor_prompt_id := (
  SELECT `id`
  FROM `deal_prompt_template`
  WHERE `template_type` = 'vendor_advisor'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @buyer_prompt_id := (
  SELECT `id`
  FROM `deal_prompt_template`
  WHERE `template_type` = 'buyer_opponent'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @vendor_model_param_id := (
  SELECT `id`
  FROM `deal_model_param_config`
  WHERE `config_name` = '稳健结构化输出'
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @buyer_model_param_id := (
  SELECT `id`
  FROM `deal_model_param_config`
  WHERE `config_name` = '甲方施压生成'
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @vendor_schema_id := (
  SELECT `id`
  FROM `deal_output_schema_config`
  WHERE `schema_type` = 'vendor_assessment'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @buyer_schema_id := (
  SELECT `id`
  FROM `deal_output_schema_config`
  WHERE `schema_type` = 'pressure_test'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @vendor_dag_id := (
  SELECT `id`
  FROM `deal_skill_dag`
  WHERE `dag_code` = 'vendor_assessment_default'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @buyer_dag_id := (
  SELECT `id`
  FROM `deal_skill_dag`
  WHERE `dag_code` = 'buyer_pressure_default'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @rag_profile_id := (
  SELECT `id`
  FROM `deal_rag_profile`
  WHERE `profile_code` = 'project_materials_default'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @vendor_mcp_policy_id := (
  SELECT `id`
  FROM `deal_mcp_policy`
  WHERE `policy_code` = 'vendor_default_policy'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);
SET @buyer_mcp_policy_id := (
  SELECT `id`
  FROM `deal_mcp_policy`
  WHERE `policy_code` = 'buyer_default_policy'
    AND `enabled` = 1
    AND `status` = 1
    AND `is_delete` = 0
  ORDER BY `sort`, `id`
  LIMIT 1
);


INSERT INTO `deal_agent_runtime_profile`
(`profile_code`,`profile_name`,`agent_camp`,`model_param_id`,`prompt_template_id`,`output_schema_id`,`skill_dag_id`,`rag_profile_id`,`mcp_policy_id`,`runtime_config_json`,`enabled`,`status`,`sort`,`create_datetime`,`update_datetime`,`is_delete`)
VALUES
('vendor_technical_runtime','乙方技术顾问运行配置','vendor',@vendor_model_param_id,@vendor_prompt_id,@vendor_schema_id,@vendor_dag_id,@rag_profile_id,@vendor_mcp_policy_id,'{"stream":true,"jsonMode":true,"advisorType":"technical","roleFocus":["技术可行性","ERP接口","系统边界","数据安全"],"decisionRole":false}',1,1,11,NOW(),NOW(),0),
('vendor_delivery_runtime','乙方交付顾问运行配置','vendor',@vendor_model_param_id,@vendor_prompt_id,@vendor_schema_id,@vendor_dag_id,@rag_profile_id,@vendor_mcp_policy_id,'{"stream":true,"jsonMode":true,"advisorType":"delivery","roleFocus":["交付周期","里程碑","资源投入","验收路径"],"decisionRole":false}',1,1,12,NOW(),NOW(),0),
('vendor_finance_runtime','乙方财务顾问运行配置','vendor',@vendor_model_param_id,@vendor_prompt_id,@vendor_schema_id,@vendor_dag_id,@rag_profile_id,@vendor_mcp_policy_id,'{"stream":true,"jsonMode":true,"advisorType":"finance","roleFocus":["报价底线","毛利风险","现金流","付款条件"],"decisionRole":false}',1,1,13,NOW(),NOW(),0),
('vendor_legal_runtime','乙方法务顾问运行配置','vendor',@vendor_model_param_id,@vendor_prompt_id,@vendor_schema_id,@vendor_dag_id,@rag_profile_id,@vendor_mcp_policy_id,'{"stream":true,"jsonMode":true,"advisorType":"legal","roleFocus":["合同红线","验收条款","责任上限","知识产权"],"decisionRole":false}',1,1,14,NOW(),NOW(),0),
('vendor_sales_runtime','乙方销售顾问运行配置','vendor',@vendor_model_param_id,@vendor_prompt_id,@vendor_schema_id,@vendor_dag_id,@rag_profile_id,@vendor_mcp_policy_id,'{"stream":true,"jsonMode":true,"advisorType":"sales","roleFocus":["客户关系","成交概率","让步交换","沟通话术"],"decisionRole":false}',1,1,15,NOW(),NOW(),0),
('vendor_executive_runtime','乙方总经理决策运行配置','vendor',@vendor_model_param_id,@vendor_prompt_id,@vendor_schema_id,@vendor_dag_id,@rag_profile_id,@vendor_mcp_policy_id,'{"stream":true,"jsonMode":true,"advisorType":"executive","roleFocus":["利润","战略客户","交付风险","现金流","最终接单决策"],"decisionRole":true}',1,1,16,NOW(),NOW(),0),
('buyer_executive_runtime','甲方总经理决策运行配置','buyer',@buyer_model_param_id,@buyer_prompt_id,@buyer_schema_id,@buyer_dag_id,@rag_profile_id,@buyer_mcp_policy_id,'{"stream":true,"pressureTypes":["decision","budget","approval","risk"],"buyerRole":"executive","roleFocus":["预算拍板","风险取舍","内部审批","最终供应商选择"],"decisionRole":true}',1,1,21,NOW(),NOW(),0),
('buyer_technical_runtime','甲方技术评审运行配置','buyer',@buyer_model_param_id,@buyer_prompt_id,@buyer_schema_id,@buyer_dag_id,@rag_profile_id,@buyer_mcp_policy_id,'{"stream":true,"pressureTypes":["scope","schedule","acceptance","technical_risk"],"buyerRole":"technical","roleFocus":["接口风险","技术方案","验收标准","上线可行性"],"decisionRole":false}',1,1,22,NOW(),NOW(),0)
ON DUPLICATE KEY UPDATE
  `profile_name` = VALUES(`profile_name`),
  `agent_camp` = VALUES(`agent_camp`),
  `model_param_id` = VALUES(`model_param_id`),
  `prompt_template_id` = VALUES(`prompt_template_id`),
  `output_schema_id` = VALUES(`output_schema_id`),
  `skill_dag_id` = VALUES(`skill_dag_id`),
  `rag_profile_id` = VALUES(`rag_profile_id`),
  `mcp_policy_id` = VALUES(`mcp_policy_id`),
  `runtime_config_json` = VALUES(`runtime_config_json`),
  `enabled` = VALUES(`enabled`),
  `status` = VALUES(`status`),
  `sort` = VALUES(`sort`),
  `update_datetime` = NOW(),
  `is_delete` = 0;

SET @vendor_technical_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'vendor_technical_runtime' LIMIT 1);
SET @vendor_delivery_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'vendor_delivery_runtime' LIMIT 1);
SET @vendor_finance_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'vendor_finance_runtime' LIMIT 1);
SET @vendor_legal_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'vendor_legal_runtime' LIMIT 1);
SET @vendor_sales_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'vendor_sales_runtime' LIMIT 1);
SET @vendor_executive_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'vendor_executive_runtime' LIMIT 1);
SET @buyer_executive_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'buyer_executive_runtime' LIMIT 1);
SET @buyer_technical_runtime_id := (SELECT `id` FROM `deal_agent_runtime_profile` WHERE `profile_code` = 'buyer_technical_runtime' LIMIT 1);

UPDATE `deal_vendor_advisor_agent`
SET `runtime_profile_id` = CASE `advisor_type`
    WHEN 'technical' THEN @vendor_technical_runtime_id
    WHEN 'delivery' THEN @vendor_delivery_runtime_id
    WHEN 'finance' THEN @vendor_finance_runtime_id
    WHEN 'legal' THEN @vendor_legal_runtime_id
    WHEN 'sales' THEN @vendor_sales_runtime_id
    WHEN 'executive' THEN @vendor_executive_runtime_id
    ELSE `runtime_profile_id`
  END,
  `update_datetime` = NOW()
WHERE `advisor_type` IN ('technical','delivery','finance','legal','sales','executive')
  AND `is_delete` = 0;

UPDATE `deal_vendor_advisor_agent`
SET `is_primary` = CASE WHEN `advisor_type` = 'executive' THEN 1 ELSE 0 END,
    `enabled` = 1,
    `status` = 1,
    `update_datetime` = NOW()
WHERE `advisor_type` IN ('technical','delivery','finance','legal','sales','executive')
  AND `is_delete` = 0;

INSERT INTO `deal_buyer_opponent_agent`
(`agent_name`,`buyer_profile_template_id`,`pressure_types_json`,`prompt_template_id`,`model_param_id`,`output_schema_id`,`runtime_profile_id`,`is_primary`,`enabled`,`status`,`sort`,`create_datetime`,`update_datetime`,`is_delete`)
SELECT
  '甲方总经理决策 Agent',
  NULL,
  '["decision","budget","approval","risk"]',
  @buyer_prompt_id,
  @buyer_model_param_id,
  @buyer_schema_id,
  @buyer_executive_runtime_id,
  1,
  1,
  1,
  2,
  NOW(),
  NOW(),
  0
WHERE NOT EXISTS (
  SELECT 1
  FROM `deal_buyer_opponent_agent`
  WHERE `agent_name` = '甲方总经理决策 Agent'
    AND `is_delete` = 0
);

INSERT INTO `deal_buyer_opponent_agent`
(`agent_name`,`buyer_profile_template_id`,`pressure_types_json`,`prompt_template_id`,`model_param_id`,`output_schema_id`,`runtime_profile_id`,`is_primary`,`enabled`,`status`,`sort`,`create_datetime`,`update_datetime`,`is_delete`)
SELECT
  '甲方技术评审 Agent',
  NULL,
  '["scope","schedule","acceptance","technical_risk"]',
  @buyer_prompt_id,
  @buyer_model_param_id,
  @buyer_schema_id,
  @buyer_technical_runtime_id,
  0,
  1,
  1,
  3,
  NOW(),
  NOW(),
  0
WHERE NOT EXISTS (
  SELECT 1
  FROM `deal_buyer_opponent_agent`
  WHERE `agent_name` = '甲方技术评审 Agent'
    AND `is_delete` = 0
);

UPDATE `deal_buyer_opponent_agent`
SET `buyer_profile_template_id` = NULL,
    `pressure_types_json` = '["decision","budget","approval","risk"]',
    `prompt_template_id` = @buyer_prompt_id,
    `model_param_id` = @buyer_model_param_id,
    `output_schema_id` = @buyer_schema_id,
    `runtime_profile_id` = @buyer_executive_runtime_id,
    `is_primary` = 1,
    `enabled` = 1,
    `status` = 1,
    `sort` = 2,
    `update_datetime` = NOW()
WHERE `agent_name` = '甲方总经理决策 Agent'
  AND `is_delete` = 0;

UPDATE `deal_buyer_opponent_agent`
SET `buyer_profile_template_id` = NULL,
    `pressure_types_json` = '["scope","schedule","acceptance","technical_risk"]',
    `prompt_template_id` = @buyer_prompt_id,
    `model_param_id` = @buyer_model_param_id,
    `output_schema_id` = @buyer_schema_id,
    `runtime_profile_id` = @buyer_technical_runtime_id,
    `is_primary` = 0,
    `enabled` = 1,
    `status` = 1,
    `sort` = 3,
    `update_datetime` = NOW()
WHERE `agent_name` = '甲方技术评审 Agent'
  AND `is_delete` = 0;

UPDATE `deal_buyer_opponent_agent`
SET `is_primary` = 0,
    `update_datetime` = NOW()
WHERE `agent_name` <> '甲方总经理决策 Agent'
  AND `is_delete` = 0;

UPDATE `deal_buyer_opponent_agent`
SET `is_primary` = 1,
    `update_datetime` = NOW()
WHERE `agent_name` = '甲方总经理决策 Agent'
  AND `is_delete` = 0;
-- END merged advisor runtime profile expansion

INSERT INTO `deal_solution_baseline`
(`id`,`project_id`,`quote_floor`,`quote_target`,`cycle_floor_days`,`scope_boundary_json`,`payment_baseline_json`,`acceptance_baseline_json`,`legal_redline_json`,`version`,`sort`)
VALUES
(1,1,1050000.00,1180000.00,75,'{"phase1":["供应商门户","订单协同","基础报表","单ERP对接"],"excluded":["移动端审批","领导驾驶舱","多ERP同步"]}','{"minPrepayRate":0.30,"maxTailRate":0.20,"maxTailDays":60}','{"mode":"module_acceptance","defaultConfirmDays":7,"rejectOverallOnly":true}','{"liabilityCap":"100% contract amount","noUnlimitedLiability":true,"sourceCodeDelivery":"custom code only"}','v1',1);

INSERT INTO `deal_vendor_initial_assessment`
(`id`,`project_id`,`technical_result_json`,`delivery_result_json`,`finance_result_json`,`legal_result_json`,`sales_result_json`,`executive_result_json`,`overall_score`,`assessment_status`,`sort`)
VALUES
(1,1,
'{"riskLevel":"medium","summary":"标准 Web 范围可承接，ERP 对接需甲方接口资源前置。","suggestions":["移动端审批进二期","ERP字段冻结"]}',
'{"riskLevel":"high","summary":"甲方要求60天全范围上线风险较高，建议90天或60天MVP。","suggestions":["冻结范围","模块验收","甲方接口人驻场"]}',
'{"riskLevel":"medium","summary":"118万目标报价毛利可接受，若降到95万将接近毛利红线。","suggestions":["条件价不低于108万","预付款30%"]}',
'{"riskLevel":"high","summary":"一次性整体验收和尾款120天不可接受。","suggestions":["模块验收","尾款不超过20%","责任上限不超过合同总额"]}',
'{"riskLevel":"medium","summary":"战略客户值得推进，但让步必须换付款和范围。","suggestions":["108万条件价","移动端二期"]}',
'{"riskLevel":"medium","summary":"建议有条件接单，不接受无条件降价和60天全范围承诺。","suggestions":["条件性接单","高风险条款升级审批"]}',
76.00,'mocked',1);

INSERT INTO `deal_buyer_pressure_test`
(`id`,`project_id`,`buyer_profile_template_id`,`pressure_types_json`,`pressure_result_json`,`risk_level`,`test_status`,`sort`)
VALUES
(1,1,NULL,'["price","schedule","scope","acceptance","payment","quotation_challenge"]',
'[{"pressureType":"price","buyerAction":"要求总价压到95万以内","riskHint":"低于报价底线"},{"pressureType":"schedule","buyerAction":"要求60天全范围上线","riskHint":"交付风险高"},{"pressureType":"scope","buyerAction":"要求免费增加移动端审批","riskHint":"范围蔓延"},{"pressureType":"payment","buyerAction":"尾款50%验收后120天","riskHint":"现金流风险高"}]',
'high','mocked',1);

INSERT INTO `deal_agent_run_task`
(`id`,`run_code`,`project_id`,`agent_type`,`agent_id`,`scenario`,`runtime_profile_id`,`task_status`,`input_ref`,`output_ref`,`mock_result_json`,`final_output_json`,`stream_enabled`,`started_at`,`finished_at`,`sort`)
VALUES
(1,'deal-run-seed-vendor',1,'vendor_advisor',1,'vendor_assessment',1,'succeeded','runtime://seed/vendor/input','runtime://seed/vendor/output','{"runtime":"real","provider":"mock"}','{"summary":"技术可承接但需要冻结ERP接口字段"}',1,'2026-06-27 09:30:00','2026-06-27 09:30:02',1),
(2,'deal-run-seed-buyer',1,'buyer_opponent',1,'pressure_test',2,'succeeded','runtime://seed/buyer/input','runtime://seed/buyer/output','{"runtime":"real","provider":"mock"}','{"pressureType":"price","buyerAction":"压到95万"}',1,'2026-06-27 09:35:00','2026-06-27 09:35:02',2),
(3,'deal-run-seed-review',1,'review_agent',1,'decision_report',3,'succeeded','runtime://seed/review/input','runtime://seed/review/output','{"runtime":"real","provider":"mock"}','{"decision":"conditional_accept","score":76}',1,'2026-06-27 10:10:00','2026-06-27 10:10:02',3);

INSERT INTO `deal_agent_run_event`
(`id`,`run_id`,`run_code`,`project_id`,`event_type`,`node_id`,`sequence`,`content`,`payload_json`,`trace_id`,`happened_at`,`sort`)
VALUES
(1,1,'deal-run-seed-vendor',1,'run_started',NULL,1,NULL,'{"scenario":"vendor_assessment"}','deal-run-seed-vendor','2026-06-27 09:30:00',1),
(2,1,'deal-run-seed-vendor',1,'retrieval','rag_context',2,NULL,'{"hits":[{"chunk_key":"deal:vector:project_materials_demo:chunk:req-001-0001","text":"一期范围包括供应商门户、订单协同、基础报表和 ERP 对接。"}]}','deal-run-seed-vendor','2026-06-27 09:30:01',2),
(3,1,'deal-run-seed-vendor',1,'token','llm_assessment',3,'乙方初评：有条件可承接。',NULL,'deal-run-seed-vendor','2026-06-27 09:30:02',3),
(4,1,'deal-run-seed-vendor',1,'done',NULL,4,NULL,'{"output":{"decision":"conditional_accept"}}','deal-run-seed-vendor','2026-06-27 09:30:02',4);

INSERT INTO `deal_rag_run`
(`id`,`run_id`,`run_code`,`profile_id`,`project_id`,`query_text`,`collection_ids_json`,`hits_json`,`latency_ms`,`retrieval_backend`,`sort`)
VALUES
(1,1,'deal-run-seed-vendor',1,1,'供应链协同平台 60 天上线 验收 付款','[1]','[{"chunk_key":"deal:vector:project_materials_demo:chunk:req-001-0001","text":"一期范围包括供应商门户、订单协同、基础报表和 ERP 对接。"}]',12,'redis_kv_mysql_fallback',1);

INSERT INTO `deal_confrontation_round`
(`id`,`project_id`,`round_no`,`pressure_type`,`buyer_action`,`advisor_suggestion_json`,`user_strategy`,`external_reply`,`round_result`,`risk_delta_json`,`sort`)
VALUES
(1,1,1,'price','甲方要求 118 万报价压到 95 万以内，并声称竞品更便宜。',
'{"finance":"95万接近毛利红线，建议条件价108万","sales":"可释放战略客户优惠，但必须换预付款和范围冻结","legal":"不得把责任和验收条件作为降价赠品"}',
'conditional_concession','我们可以基于一期范围给到 108 万条件价：甲方确认 30% 预付款、移动端审批纳入二期、验收按模块分批确认。','buyer_considering','{"marginRisk":"+medium","cashflowRisk":"-low","scopeRisk":"controlled"}',1),
(2,1,2,'schedule','甲方要求 60 天全部上线，同时免费增加移动端审批。',
'{"delivery":"60天只能承诺MVP，不建议承诺全范围","technical":"移动端审批涉及审批流和消息，必须拆二期","executive":"若客户坚持全范围60天，应升级为不建议接单"}',
'trade_off','60 天我们可以保障供应商门户、订单协同和基础报表 MVP 上线；ERP 深度联调和移动端审批建议进入二期或增加 20 天和 16 万预算。','scope_split_proposed','{"deliveryRisk":"reduced","scopeRisk":"controlled","dealProbability":"+0.08"}',2);

INSERT INTO `deal_user_intervention`
(`id`,`project_id`,`round_id`,`intervention_type`,`buyer_feedback`,`baseline_changes_json`,`selected_strategy`,`edited_reply`,`operator_id`,`sort`)
VALUES
(1,1,1,'baseline_update','甲方反馈最高只能到 105 万，但可以接受预付款提高。','{"quote_floor":{"from":1050000,"to":1030000},"payment_baseline":{"minPrepayRate":{"from":0.30,"to":0.35}}}','conditional_concession','如果甲方预付款提高至 35%，并确认移动端审批进入二期，我们可以将一期条件价调整为 105 万。',1,1),
(2,1,2,'reply_edit','甲方希望把移动端审批视为简单页面，不愿二期拆分。','{"scope_boundary":{"mobileApproval":"phase2_or_change_order"}}','hold_baseline','移动端审批不是简单页面，涉及流程、权限和消息闭环。我们建议先完成一期 Web 协同，移动端审批以变更单或二期方式推进。',1,2);

INSERT INTO `deal_final_communication_script`
(`id`,`project_id`,`script_type`,`content`,`tone`,`must_not_commit_json`,`alternative_scripts_json`,`version`,`sort`)
VALUES
(1,1,'final_reply','感谢贵方反馈。结合一期目标，我们建议采用 105 万条件价：一期聚焦供应商门户、订单协同、基础报表和单 ERP 对接；贵方确认 35% 预付款、模块验收和 7 日默认确认机制。移动端审批建议作为二期或变更单推进，以确保 60 天 MVP 上线质量。','firm_but_cooperative','["不承诺95万全范围","不承诺60天全范围上线","不接受尾款50%且120天"]','["若坚持95万：建议减少ERP深度联调和报表范围。","若坚持移动端：增加16万预算并延长20天。"]','v1',1);

INSERT INTO `deal_intake_decision_report`
(`id`,`project_id`,`decision`,`decision_score`,`pricing_strategy_json`,`concession_path_json`,`risk_redlines_json`,`communication_summary`,`report_ref`,`sort`)
VALUES
(1,1,'conditional_accept',76.00,
'{"targetQuote":1180000,"conditionalQuote":1050000,"lowestAcceptableQuote":1030000,"mustExchange":["35%预付款","模块验收","移动端二期"]}',
'[{"round":1,"concession":"价格从118万到108万","exchange":"30%预付款+范围冻结"},{"round":2,"concession":"条件价105万","exchange":"35%预付款+移动端二期"}]',
'["禁止无限责任","尾款不超过20%或账期不超过60天","60天只承诺MVP","移动端审批不免费纳入一期"]',
'建议有条件接单。对外沟通保持合作态度，但坚持价格、范围、付款、验收四条底线。','minio://deal-war-room/reports/demo/project-1/intake-decision-report-v1.docx',1);

INSERT INTO `deal_agent_trace_index`
(`id`,`project_id`,`round_id`,`agent_run_task_id`,`trace_type`,`summary`,`mongo_ref`,`related_entity_type`,`related_entity_id`,`sort`)
VALUES
(1,1,NULL,1,'vendor_assessment','技术顾问基于需求说明输出可承接但需冻结 ERP 接口字段。','mongo:trace:vendor-assessment:1','deal_vendor_initial_assessment',1,1),
(2,1,1,2,'buyer_pressure','甲方压价到95万，并以竞品报价作为施压理由。','mongo:trace:buyer-pressure:1','deal_confrontation_round',1,2),
(3,1,1,NULL,'user_intervention','用户将条件价调整为105万，并要求35%预付款。','mongo:trace:user-intervention:1','deal_user_intervention',1,3),
(4,1,2,NULL,'round_record','第二轮坚持移动端二期或变更单，避免范围蔓延。','mongo:trace:round:2','deal_confrontation_round',2,4),
(5,1,NULL,3,'decision_report','裁判复盘输出条件性接单，评分76。','mongo:trace:decision-report:1','deal_intake_decision_report',1,5);

-- RedisKV seed reference. Run these in redis-cli if you want mock chunk content too:
-- HSET deal:vector:project_materials_demo:chunk:req-001-0001 text "一期范围包括供应商门户、订单协同、基础报表和 ERP 对接。甲方希望 60 天上线。" metadata_json "{\"projectId\":1,\"source\":\"requirement_doc\",\"tokens\":[\"范围\",\"ERP\",\"60天\"]}" embedding_json "[]"
-- HSET deal:vector:project_materials_demo:chunk:req-001-0002 text "验收方式要求一次性整体验收，乙方建议拆分为模块验收。" metadata_json "{\"projectId\":1,\"source\":\"requirement_doc\",\"tokens\":[\"验收\",\"模块验收\"]}" embedding_json "[]"
-- HSET deal:vector:project_materials_demo:chunk:crawler-001-0001 text "同类项目公开公告显示，制造业供应链协同平台常见周期为 90 天，付款为 30%-40%-30%。" metadata_json "{\"projectId\":1,\"source\":\"crawler_result\",\"tokens\":[\"同类项目\",\"90天\",\"付款\"]}" embedding_json "[]"
-- RPUSH deal:vector:project_materials_demo:doc:1:chunks req-001-0001 req-001-0002
-- SADD deal:vector:project_materials_demo:token:付款 crawler-001-0001
-- SADD deal:vector:project_materials_demo:token:验收 req-001-0002 crawler-001-0001
-- HSET deal:vector:project_materials_demo:meta doc_count 2 chunk_count 3 updated_at "2026-06-27T09:21:00+08:00"

SET FOREIGN_KEY_CHECKS = 1;
