-- DealWarRoom OpenAI-Next runtime switch.
-- Usage:
--   mysql -uroot -p room_agent < data/deal_war_room_openainext_runtime.sql
-- Notes:
--   1. This patch does not store a plaintext API key.
--   2. Runtime reads the key from OPENAINEXT_API_KEY in the backend environment.
--   3. Default model is gpt-5.5. Rerun after changing the deployment if needed.

SET NAMES utf8mb4;
USE `room_agent`;

START TRANSACTION;

CREATE TABLE IF NOT EXISTS `deal_operation_profile` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `profile_code` VARCHAR(100) NOT NULL COMMENT 'Profile code',
  `profile_name` VARCHAR(120) NOT NULL COMMENT 'Profile name',
  `camp` VARCHAR(40) NOT NULL COMMENT 'Agent camp',
  `scenario` VARCHAR(80) NOT NULL DEFAULT 'general' COMMENT 'Runtime scenario',
  `description` TEXT DEFAULT NULL COMMENT 'Description',
  `enabled` TINYINT NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_deal_operation_profile_code` (`profile_code`),
  KEY `idx_deal_operation_profile_camp` (`camp`),
  KEY `idx_deal_operation_profile_scenario` (`scenario`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent operation profile';

CREATE TABLE IF NOT EXISTS `deal_operation_data_scope` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `profile_id` BIGINT UNSIGNED NOT NULL COMMENT 'Operation profile ID',
  `source_type` VARCHAR(80) NOT NULL COMMENT 'Source type',
  `source_id` BIGINT UNSIGNED NOT NULL COMMENT 'Source ID',
  `purpose` VARCHAR(80) DEFAULT NULL COMMENT 'Purpose',
  `required` TINYINT NOT NULL DEFAULT 0 COMMENT 'Required',
  `weight` DECIMAL(6,3) DEFAULT NULL COMMENT 'Weight',
  `config_json` JSON DEFAULT NULL COMMENT 'Config',
  `enabled` TINYINT NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  KEY `idx_deal_operation_data_scope_profile` (`profile_id`),
  KEY `idx_deal_operation_data_scope_source` (`source_type`,`source_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent operation data scope';

CREATE TABLE IF NOT EXISTS `deal_operation_config_ref` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Primary key',
  `profile_id` BIGINT UNSIGNED NOT NULL COMMENT 'Operation profile ID',
  `resource_key` VARCHAR(100) NOT NULL COMMENT 'Resource key',
  `resource_id` BIGINT UNSIGNED NOT NULL COMMENT 'Resource ID',
  `purpose` VARCHAR(80) DEFAULT NULL COMMENT 'Purpose',
  `weight` DECIMAL(6,3) DEFAULT NULL COMMENT 'Weight',
  `config_json` JSON DEFAULT NULL COMMENT 'Config',
  `enabled` TINYINT NOT NULL DEFAULT 1 COMMENT 'Enabled',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT 'Status',
  `sort` INT NOT NULL DEFAULT 0 COMMENT 'Sort',
  `creator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Creator',
  `modifier_id` BIGINT UNSIGNED DEFAULT NULL COMMENT 'Modifier',
  `create_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created at',
  `update_datetime` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated at',
  `delete_datetime` DATETIME DEFAULT NULL COMMENT 'Deleted at',
  `is_delete` TINYINT NOT NULL DEFAULT 0 COMMENT 'Soft delete',
  PRIMARY KEY (`id`),
  KEY `idx_deal_operation_config_ref_profile` (`profile_id`),
  KEY `idx_deal_operation_config_ref_resource` (`resource_key`,`resource_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent operation config refs';

SET @add_operation_profile_column := (
  SELECT IF(
    COUNT(*) = 0,
    'ALTER TABLE `deal_agent_runtime_profile` ADD COLUMN `operation_profile_id` BIGINT UNSIGNED DEFAULT NULL COMMENT ''Operation profile ID'' AFTER `mcp_policy_id`',
    'SELECT 1'
  )
  FROM information_schema.columns
  WHERE table_schema = DATABASE()
    AND table_name = 'deal_agent_runtime_profile'
    AND column_name = 'operation_profile_id'
);
PREPARE add_operation_profile_column_stmt FROM @add_operation_profile_column;
EXECUTE add_operation_profile_column_stmt;
DEALLOCATE PREPARE add_operation_profile_column_stmt;

SET @add_operation_profile_index := (
  SELECT IF(
    COUNT(*) = 0,
    'ALTER TABLE `deal_agent_runtime_profile` ADD KEY `idx_deal_runtime_profile_operation_profile` (`operation_profile_id`)',
    'SELECT 1'
  )
  FROM information_schema.statistics
  WHERE table_schema = DATABASE()
    AND table_name = 'deal_agent_runtime_profile'
    AND index_name = 'idx_deal_runtime_profile_operation_profile'
);
PREPARE add_operation_profile_index_stmt FROM @add_operation_profile_index;
EXECUTE add_operation_profile_index_stmt;
DEALLOCATE PREPARE add_operation_profile_index_stmt;

INSERT INTO `deal_model_provider`
(`id`,`provider_code`,`provider_name`,`provider_type`,`base_url`,`auth_type`,`headers_json`,`enabled`,`health_status`,`sort`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
(7,'open-ainext','open-ainext','openai_next','https://api.openai-next.com/v1','bearer',NULL,1,'unknown',1,NOW(),NOW(),NULL,0)
ON DUPLICATE KEY UPDATE
  `provider_name` = 'open-ainext',
  `provider_type` = 'openai_next',
  `base_url` = 'https://api.openai-next.com/v1',
  `auth_type` = 'bearer',
  `headers_json` = NULL,
  `enabled` = 1,
  `health_status` = 'unknown',
  `sort` = 1,
  `update_datetime` = NOW(),
  `is_delete` = 0;

SET @openainext_provider_id := (
  SELECT `id`
  FROM `deal_model_provider`
  WHERE `provider_code` = 'open-ainext'
    AND `is_delete` = 0
  LIMIT 1
);

INSERT INTO `deal_model_api_key`
(`id`,`provider_id`,`key_name`,`key_prefix`,`key_hash`,`key_ciphertext`,`env_var_name`,`status`,`sort`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
(4,@openainext_provider_id,'open-ainext 环境变量 Key',NULL,NULL,NULL,'OPENAINEXT_API_KEY',1,4,NOW(),NOW(),NULL,0)
ON DUPLICATE KEY UPDATE
  `provider_id` = @openainext_provider_id,
  `key_name` = 'open-ainext 环境变量 Key',
  `key_prefix` = NULL,
  `key_hash` = NULL,
  `key_ciphertext` = NULL,
  `env_var_name` = 'OPENAINEXT_API_KEY',
  `status` = 1,
  `sort` = 4,
  `update_datetime` = NOW(),
  `is_delete` = 0;

SET @openainext_key_id := (
  SELECT `id`
  FROM `deal_model_api_key`
  WHERE `provider_id` = @openainext_provider_id
    AND `env_var_name` = 'OPENAINEXT_API_KEY'
    AND `is_delete` = 0
  ORDER BY `id`
  LIMIT 1
);

INSERT INTO `deal_model_deployment`
(`id`,`model_code`,`provider_id`,`api_key_id`,`model_name`,`model_type`,`model_icon_url`,`supports_stream`,`supports_tool_call`,`supports_json_mode`,`context_window`,`status`,`sort`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
(6,'gpt-5.5',@openainext_provider_id,@openainext_key_id,'gpt-5.5','chat',NULL,1,1,1,128000,1,6,NOW(),NOW(),NULL,0),
(7,'gpt-5.4',@openainext_provider_id,@openainext_key_id,'gpt-5.4','chat',NULL,1,1,1,128000,1,7,NOW(),NOW(),NULL,0),
(9,'gpt-5.4-mini',@openainext_provider_id,@openainext_key_id,'gpt-5.4-mini','chat',NULL,1,1,1,128000,1,9,NOW(),NOW(),NULL,0),
(12,'gpt-5',@openainext_provider_id,@openainext_key_id,'gpt-5','chat',NULL,1,1,1,128000,1,12,NOW(),NOW(),NULL,0),
(14,'gpt-4o',@openainext_provider_id,@openainext_key_id,'gpt-4o','chat',NULL,1,1,1,128000,1,14,NOW(),NOW(),NULL,0)
ON DUPLICATE KEY UPDATE
  `provider_id` = @openainext_provider_id,
  `api_key_id` = @openainext_key_id,
  `model_name` = `model_code`,
  `model_type` = 'chat',
  `supports_stream` = 1,
  `supports_tool_call` = 1,
  `supports_json_mode` = 1,
  `context_window` = 128000,
  `status` = 1,
  `sort` = `id`,
  `update_datetime` = NOW(),
  `is_delete` = 0;

SET @default_openainext_deployment_id := (
  SELECT `id`
  FROM `deal_model_deployment`
  WHERE `model_code` = 'gpt-5.5'
    AND `provider_id` = @openainext_provider_id
    AND `is_delete` = 0
  LIMIT 1
);

UPDATE `deal_model_param_config`
SET `model_name` = 'gpt-5.5',
    `model_deployment_id` = @default_openainext_deployment_id,
    `extra_json` = JSON_SET(
      COALESCE(`extra_json`, JSON_OBJECT()),
      '$.responseFormat',
      'json',
      '$.defaultModel',
      'gpt-5.5',
      '$.provider',
      'open-ainext'
    ),
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `config_name` IN ('稳健结构化输出','甲方施压生成')
  AND `is_delete` = 0;

UPDATE `deal_agent_runtime_profile`
SET `enabled` = 1,
    `status` = 1,
    `runtime_config_json` = JSON_SET(
      COALESCE(`runtime_config_json`, JSON_OBJECT()),
      '$.provider',
      'open-ainext',
      '$.defaultModel',
      'gpt-5.5',
      '$.adoptConfigContext',
      JSON_EXTRACT('true', '$'),
      '$.configContextPolicy',
      'prefer_business_config_redlines_first'
    ),
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `agent_camp` IN ('vendor','buyer')
  AND `is_delete` = 0;

COMMIT;
