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
      'prefer_camp_profile_data_scope'
    ),
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `agent_camp` IN ('vendor','buyer')
  AND `is_delete` = 0;

COMMIT;
