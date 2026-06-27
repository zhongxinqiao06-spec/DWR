-- DealWarRoom advisor runtime profile expansion.
-- Usage:
--   mysql -uroot -p room_agent < data/deal_war_room_advisor_runtime_profiles.sql
--
-- What this does:
--   1. Creates one reusable runtime profile for each vendor advisor type.
--   2. Binds existing vendor advisor agents to their type-specific runtime profile.
--   3. Adds buyer executive and buyer technical agents with their own runtime profiles.
--   4. Sets vendor executive and buyer executive as primary agents.

SET NAMES utf8mb4;

USE `room_agent`;

START TRANSACTION;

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
SET @buyer_profile_template_id := (
  SELECT `id`
  FROM `deal_buyer_profile_template`
  WHERE `status` = 1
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
  @buyer_profile_template_id,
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
  @buyer_profile_template_id,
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
SET `buyer_profile_template_id` = @buyer_profile_template_id,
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
SET `buyer_profile_template_id` = @buyer_profile_template_id,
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

COMMIT;
