-- DealWarRoom vendor/buyer config UI consolidation.
-- Usage:
--   mysql -uroot -p room_agent < data/deal_war_room_config_refactor.sql
-- Notes:
--   1. This patch does not drop or migrate deal_* business tables.
--   2. It keeps role-profile pages visible and consolidates other vendor/buyer config menus into tabbed pages.
--   3. Existing permission codes are preserved as hidden permission items.

SET NAMES utf8mb4;
USE `room_agent`;

START TRANSACTION;

UPDATE `vadmin_auth_menu`
SET `redirect` = '/deal/vendor/role-profiles',
    `alwaysShow` = 1,
    `hidden` = 0,
    `update_datetime` = NOW()
WHERE `id` = 9002;

UPDATE `vadmin_auth_menu`
SET `redirect` = '/deal/buyer/profile-templates',
    `alwaysShow` = 1,
    `hidden` = 0,
    `update_datetime` = NOW()
WHERE `id` = 9003;

UPDATE `vadmin_auth_menu`
SET `title` = '乙方角色画像',
    `component` = 'views/DealWarRoom/VendorConfig/RoleProfile',
    `path` = 'role-profiles',
    `menu_type` = '1',
    `parent_id` = 9002,
    `perms` = 'deal:vendor:role-profile:view',
    `hidden` = 0,
    `disabled` = 0,
    `order` = 10,
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `id` = 9020;

INSERT INTO `vadmin_auth_menu`
(`id`,`title`,`icon`,`redirect`,`component`,`path`,`disabled`,`hidden`,`order`,`menu_type`,`parent_id`,`perms`,`noCache`,`breadcrumb`,`affix`,`noTagsView`,`canTo`,`alwaysShow`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
(9027,'乙方作战参数',NULL,NULL,'views/DealWarRoom/VendorConfig/OperationSettings','operation-settings',0,0,20,'1',9002,'deal:vendor:operation-settings:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0)
ON DUPLICATE KEY UPDATE
  `title` = VALUES(`title`),
  `component` = VALUES(`component`),
  `path` = VALUES(`path`),
  `disabled` = VALUES(`disabled`),
  `hidden` = VALUES(`hidden`),
  `order` = VALUES(`order`),
  `menu_type` = VALUES(`menu_type`),
  `parent_id` = VALUES(`parent_id`),
  `perms` = VALUES(`perms`),
  `breadcrumb` = VALUES(`breadcrumb`),
  `update_datetime` = NOW(),
  `is_delete` = 0;

UPDATE `vadmin_auth_menu`
SET `menu_type` = '2',
    `parent_id` = 9027,
    `component` = NULL,
    `path` = NULL,
    `redirect` = NULL,
    `hidden` = 1,
    `disabled` = 0,
    `noTagsView` = 1,
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `id` IN (9021,9022,9023,9024,9025,9026);

UPDATE `vadmin_auth_menu`
SET `title` = CASE `id`
    WHEN 9021 THEN '技术能力权限'
    WHEN 9022 THEN '交付能力权限'
    WHEN 9023 THEN '成本报价权限'
    WHEN 9024 THEN '法务红线权限'
    WHEN 9025 THEN '销售让步权限'
    WHEN 9026 THEN '总经理偏好权限'
    ELSE `title`
  END,
  `order` = CASE `id`
    WHEN 9021 THEN 10
    WHEN 9022 THEN 20
    WHEN 9023 THEN 30
    WHEN 9024 THEN 40
    WHEN 9025 THEN 50
    WHEN 9026 THEN 60
    ELSE `order`
  END,
  `update_datetime` = NOW()
WHERE `id` IN (9021,9022,9023,9024,9025,9026);

UPDATE `vadmin_auth_menu`
SET `title` = '甲方画像模板',
    `component` = 'views/DealWarRoom/BuyerConfig/ProfileTemplate',
    `path` = 'profile-templates',
    `menu_type` = '1',
    `parent_id` = 9003,
    `perms` = 'deal:buyer:profile-template:view',
    `hidden` = 0,
    `disabled` = 0,
    `order` = 10,
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `id` = 9030;

INSERT INTO `vadmin_auth_menu`
(`id`,`title`,`icon`,`redirect`,`component`,`path`,`disabled`,`hidden`,`order`,`menu_type`,`parent_id`,`perms`,`noCache`,`breadcrumb`,`affix`,`noTagsView`,`canTo`,`alwaysShow`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
(9037,'甲方施压策略',NULL,NULL,'views/DealWarRoom/BuyerConfig/OperationSettings','operation-settings',0,0,20,'1',9003,'deal:buyer:operation-settings:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0)
ON DUPLICATE KEY UPDATE
  `title` = VALUES(`title`),
  `component` = VALUES(`component`),
  `path` = VALUES(`path`),
  `disabled` = VALUES(`disabled`),
  `hidden` = VALUES(`hidden`),
  `order` = VALUES(`order`),
  `menu_type` = VALUES(`menu_type`),
  `parent_id` = VALUES(`parent_id`),
  `perms` = VALUES(`perms`),
  `breadcrumb` = VALUES(`breadcrumb`),
  `update_datetime` = NOW(),
  `is_delete` = 0;

UPDATE `vadmin_auth_menu`
SET `menu_type` = '2',
    `parent_id` = 9037,
    `component` = NULL,
    `path` = NULL,
    `redirect` = NULL,
    `hidden` = 1,
    `disabled` = 0,
    `noTagsView` = 1,
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `id` IN (9031,9032,9033,9034,9035,9036);

UPDATE `vadmin_auth_menu`
SET `title` = CASE `id`
    WHEN 9031 THEN '压价策略权限'
    WHEN 9032 THEN '压周期策略权限'
    WHEN 9033 THEN '扩范围策略权限'
    WHEN 9034 THEN '验收施压权限'
    WHEN 9035 THEN '付款施压权限'
    WHEN 9036 THEN '质疑话术权限'
    ELSE `title`
  END,
  `order` = CASE `id`
    WHEN 9031 THEN 10
    WHEN 9032 THEN 20
    WHEN 9033 THEN 30
    WHEN 9034 THEN 40
    WHEN 9035 THEN 50
    WHEN 9036 THEN 60
    ELSE `order`
  END,
  `update_datetime` = NOW()
WHERE `id` IN (9031,9032,9033,9034,9035,9036);

INSERT INTO `vadmin_auth_role_menus` (`role_id`, `menu_id`)
SELECT r.`id`, 9027
FROM `vadmin_auth_role` r
WHERE (
    r.`is_admin` = 1
    OR EXISTS (
      SELECT 1
      FROM `vadmin_auth_role_menus` legacy
      WHERE legacy.`role_id` = r.`id`
        AND legacy.`menu_id` IN (9021,9022,9023,9024,9025,9026)
    )
  )
  AND NOT EXISTS (
    SELECT 1
    FROM `vadmin_auth_role_menus` rm
    WHERE rm.`role_id` = r.`id`
      AND rm.`menu_id` = 9027
  );

INSERT INTO `vadmin_auth_role_menus` (`role_id`, `menu_id`)
SELECT r.`id`, 9037
FROM `vadmin_auth_role` r
WHERE (
    r.`is_admin` = 1
    OR EXISTS (
      SELECT 1
      FROM `vadmin_auth_role_menus` legacy
      WHERE legacy.`role_id` = r.`id`
        AND legacy.`menu_id` IN (9031,9032,9033,9034,9035,9036)
    )
  )
  AND NOT EXISTS (
    SELECT 1
    FROM `vadmin_auth_role_menus` rm
    WHERE rm.`role_id` = r.`id`
      AND rm.`menu_id` = 9037
  );

INSERT INTO `deal_route_permission`
(`menu_level_1`,`menu_level_2`,`route_path`,`permission_code`,`stage`,`component_path`,`status`,`sort`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
('乙方作战配置','乙方作战参数','/deal/vendor/operation-settings','deal:vendor:operation-settings:view','P0','views/DealWarRoom/VendorConfig/OperationSettings',1,7,NOW(),NOW(),NULL,0),
('甲方对抗配置','甲方施压策略','/deal/buyer/operation-settings','deal:buyer:operation-settings:view','P0','views/DealWarRoom/BuyerConfig/OperationSettings',1,14,NOW(),NOW(),NULL,0)
ON DUPLICATE KEY UPDATE
  `menu_level_1` = VALUES(`menu_level_1`),
  `menu_level_2` = VALUES(`menu_level_2`),
  `route_path` = VALUES(`route_path`),
  `component_path` = VALUES(`component_path`),
  `status` = VALUES(`status`),
  `sort` = VALUES(`sort`),
  `update_datetime` = NOW(),
  `is_delete` = 0;

UPDATE `deal_route_permission`
SET `menu_level_2` = '乙方作战参数',
    `route_path` = '/deal/vendor/operation-settings',
    `component_path` = 'views/DealWarRoom/VendorConfig/OperationSettings',
    `status` = 1,
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `permission_code` IN (
  'deal:vendor:technical-capability:view',
  'deal:vendor:delivery-capability:view',
  'deal:vendor:cost-pricing:view',
  'deal:vendor:legal-redline:view',
  'deal:vendor:sales-concession:view',
  'deal:vendor:executive-preference:view'
);

UPDATE `deal_route_permission`
SET `menu_level_2` = '甲方施压策略',
    `route_path` = '/deal/buyer/operation-settings',
    `component_path` = 'views/DealWarRoom/BuyerConfig/OperationSettings',
    `status` = 1,
    `update_datetime` = NOW(),
    `is_delete` = 0
WHERE `permission_code` IN (
  'deal:buyer:price-pressure:view',
  'deal:buyer:schedule-pressure:view',
  'deal:buyer:scope-expansion:view',
  'deal:buyer:acceptance-pressure:view',
  'deal:buyer:payment-pressure:view',
  'deal:buyer:challenge-script:view'
);

UPDATE `deal_prompt_template`
SET `content` = '你是乙方{advisor_type}顾问，请基于项目材料、乙方配置上下文 config_context 和运行时底线输出结构化初评。必须优先采纳技术能力、交付能力、成本报价模型、法务红线、销售让步策略和总经理决策偏好；硬红线和报价底线高于成交话术，不要替乙方做正式承诺。',
    `variables_json` = JSON_ARRAY('advisor_type','project','materials','baseline','config_context','applied_config_refs'),
    `update_datetime` = NOW()
WHERE `template_type` = 'vendor_advisor'
  AND `is_delete` = 0;

UPDATE `deal_prompt_template`
SET `content` = '你是模拟甲方对抗 Agent，请基于甲方画像、施压策略和 config_context 生成压价、压周期、扩范围、验收、付款或质疑报价动作。必须优先采纳已启用的甲方画像模板、压力策略和质疑话术，同时输出可追溯的配置依据。',
    `variables_json` = JSON_ARRAY('buyer_profile','pressure_strategy','project','config_context','applied_config_refs'),
    `update_datetime` = NOW()
WHERE `template_type` = 'buyer_opponent'
  AND `is_delete` = 0;

UPDATE `deal_agent_runtime_profile`
SET `runtime_config_json` = JSON_SET(
      COALESCE(`runtime_config_json`, JSON_OBJECT()),
      '$.adoptConfigContext',
      JSON_EXTRACT('true', '$'),
      '$.configContextPolicy',
      'prefer_business_config_redlines_first'
    ),
    `update_datetime` = NOW()
WHERE `agent_camp` IN ('vendor','buyer')
  AND `is_delete` = 0;

COMMIT;
