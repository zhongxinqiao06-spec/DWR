-- Update existing DealWarRoom agent-config menu order and labels.
-- Usage:
--   mysql -uroot -p room_agent < data/deal_war_room_menu_order_update.sql
SET NAMES utf8mb4;

USE `room_agent`;

UPDATE `vadmin_auth_menu`
SET `redirect` = '/deal/agent-config/model-providers',
    `update_datetime` = NOW()
WHERE `id` = 9004;

UPDATE `vadmin_auth_menu`
SET `title` = '模型与密钥',
    `order` = 10,
    `update_datetime` = NOW()
WHERE `id` = 9041;

UPDATE `vadmin_auth_menu`
SET `title` = '能力编排中心',
    `order` = 20,
    `update_datetime` = NOW()
WHERE `id` = 9042;

UPDATE `vadmin_auth_menu`
SET `title` = 'Agent 编排中心',
    `order` = 30,
    `update_datetime` = NOW()
WHERE `id` = 9040;

UPDATE `vadmin_auth_menu`
SET `title` = '运行配置档案',
    `update_datetime` = NOW()
WHERE `id` = 9046;

UPDATE `deal_route_permission`
SET `menu_level_2` = '模型与密钥',
    `route_path` = '/deal/agent-config/model-providers',
    `component_path` = 'views/DealWarRoom/AgentConfig/ModelProvider',
    `sort` = 20
WHERE `permission_code` = 'deal:agent-config:model-provider:view';

UPDATE `deal_route_permission`
SET `menu_level_2` = '能力编排中心',
    `route_path` = '/deal/agent-config/capabilities',
    `component_path` = 'views/DealWarRoom/AgentConfig/CapabilityCenter',
    `sort` = 21
WHERE `permission_code` = 'deal:agent-config:capability:view';

UPDATE `deal_route_permission`
SET `menu_level_2` = 'Agent 编排中心',
    `route_path` = '/deal/agent-config/orchestration',
    `component_path` = 'views/DealWarRoom/AgentConfig/AgentOrchestration',
    `sort` = 22
WHERE `permission_code` = 'deal:agent-config:orchestration:view';

UPDATE `deal_route_permission`
SET `menu_level_2` = '运行配置档案权限'
WHERE `permission_code` = 'deal:agent-config:runtime-profile:view';
