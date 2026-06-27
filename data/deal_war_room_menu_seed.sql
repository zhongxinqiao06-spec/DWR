-- DealWarRoom kinit menu seed
-- Usage:
--   mysql -uroot -p room_agent < data/deal_war_room_menu_seed.sql
-- Notes:
--   1. Run this after the kinit base tables are initialized.
--   2. This script writes vadmin_auth_menu and grants menus to admin roles.
--   3. 对抗工作台只保留一个页面：/deal/workbench。
SET NAMES utf8mb4;

USE `room_agent`;

DELETE FROM `vadmin_auth_role_menus` WHERE `menu_id` BETWEEN 9001 AND 9099;
DELETE FROM `vadmin_auth_menu` WHERE `id` BETWEEN 9001 AND 9099;

INSERT INTO `vadmin_auth_menu`
(`id`,`title`,`icon`,`redirect`,`component`,`path`,`disabled`,`hidden`,`order`,`menu_type`,`parent_id`,`perms`,`noCache`,`breadcrumb`,`affix`,`noTagsView`,`canTo`,`alwaysShow`,`create_datetime`,`update_datetime`,`delete_datetime`,`is_delete`)
VALUES
(9001,'数据管理','ep:files','/deal/data/materials','#','/deal/data',0,0,10,'0',NULL,NULL,0,1,0,0,0,1,NOW(),NOW(),NULL,0),
(9002,'乙方作战配置','material-symbols:engineering','/deal/vendor/role-profiles','#','/deal/vendor',0,0,20,'0',NULL,NULL,0,1,0,0,0,1,NOW(),NOW(),NULL,0),
(9003,'甲方对抗配置','material-symbols:psychology','/deal/buyer/profile-templates','#','/deal/buyer',0,0,30,'0',NULL,NULL,0,1,0,0,0,1,NOW(),NOW(),NULL,0),
(9004,'Agent 角色配置','carbon:bot','/deal/agent-config/orchestration','#','/deal/agent-config',0,0,40,'0',NULL,NULL,0,1,0,0,0,1,NOW(),NOW(),NULL,0),
(9005,'对抗工作台','fluent:board-20-filled',NULL,'views/DealWarRoom/Workbench/Workbench','/deal/workbench',0,0,50,'1',NULL,'deal:workbench:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),

(9010,'项目材料库',NULL,NULL,'views/DealWarRoom/Data/MaterialLibrary','materials',0,0,10,'1',9001,'deal:data:material:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9011,'爬虫数据挖掘',NULL,NULL,'views/DealWarRoom/Data/CrawlerMining','crawler-mining',0,0,20,'1',9001,'deal:data:crawler-mining:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9012,'历史项目库',NULL,NULL,'views/DealWarRoom/Data/HistoryProject','history-projects',0,0,30,'1',9001,'deal:data:history-project:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9013,'向量库管理',NULL,NULL,'views/DealWarRoom/Data/VectorStore','vector-store',0,0,40,'1',9001,'deal:data:vector-store:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9014,'数据清洗规则',NULL,NULL,'views/DealWarRoom/Data/CleaningRule','cleaning-rules',0,0,50,'1',9001,'deal:data:cleaning-rule:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),

(9020,'乙方角色画像',NULL,NULL,'views/DealWarRoom/VendorConfig/RoleProfile','role-profiles',0,0,10,'1',9002,'deal:vendor:role-profile:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9021,'技术能力配置',NULL,NULL,'views/DealWarRoom/VendorConfig/TechnicalCapability','technical-capabilities',0,0,20,'1',9002,'deal:vendor:technical-capability:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9022,'交付能力配置',NULL,NULL,'views/DealWarRoom/VendorConfig/DeliveryCapability','delivery-capabilities',0,0,30,'1',9002,'deal:vendor:delivery-capability:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9023,'成本报价模型',NULL,NULL,'views/DealWarRoom/VendorConfig/CostPricingModel','cost-pricing-models',0,0,40,'1',9002,'deal:vendor:cost-pricing:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9024,'法务红线配置',NULL,NULL,'views/DealWarRoom/VendorConfig/LegalRedline','legal-redlines',0,0,50,'1',9002,'deal:vendor:legal-redline:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9025,'销售让步策略',NULL,NULL,'views/DealWarRoom/VendorConfig/SalesConcession','sales-concessions',0,0,60,'1',9002,'deal:vendor:sales-concession:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9026,'总经理决策偏好',NULL,NULL,'views/DealWarRoom/VendorConfig/ExecutivePreference','executive-preferences',0,0,70,'1',9002,'deal:vendor:executive-preference:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),

(9030,'甲方画像模板',NULL,NULL,'views/DealWarRoom/BuyerConfig/ProfileTemplate','profile-templates',0,0,10,'1',9003,'deal:buyer:profile-template:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9031,'压价策略配置',NULL,NULL,'views/DealWarRoom/BuyerConfig/PricePressure','price-pressure-strategies',0,0,20,'1',9003,'deal:buyer:price-pressure:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9032,'压周期策略配置',NULL,NULL,'views/DealWarRoom/BuyerConfig/SchedulePressure','schedule-pressure-strategies',0,0,30,'1',9003,'deal:buyer:schedule-pressure:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9033,'扩范围策略配置',NULL,NULL,'views/DealWarRoom/BuyerConfig/ScopeExpansion','scope-expansion-strategies',0,0,40,'1',9003,'deal:buyer:scope-expansion:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9034,'验收施压策略',NULL,NULL,'views/DealWarRoom/BuyerConfig/AcceptancePressure','acceptance-pressure-strategies',0,0,50,'1',9003,'deal:buyer:acceptance-pressure:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9035,'付款施压策略',NULL,NULL,'views/DealWarRoom/BuyerConfig/PaymentPressure','payment-pressure-strategies',0,0,60,'1',9003,'deal:buyer:payment-pressure:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9036,'质疑话术库',NULL,NULL,'views/DealWarRoom/BuyerConfig/ChallengeScript','challenge-scripts',0,0,70,'1',9003,'deal:buyer:challenge-script:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),

(9040,'Agent 编排中心',NULL,NULL,'views/DealWarRoom/AgentConfig/AgentOrchestration','orchestration',0,0,10,'1',9004,'deal:agent-config:orchestration:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9041,'模型与密钥',NULL,NULL,'views/DealWarRoom/AgentConfig/ModelProvider','model-providers',0,0,20,'1',9004,'deal:agent-config:model-provider:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9042,'能力编排中心',NULL,NULL,'views/DealWarRoom/AgentConfig/CapabilityCenter','capabilities',0,0,30,'1',9004,'deal:agent-config:capability:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),

(9043,'乙方顾问 Agent',NULL,NULL,NULL,NULL,0,0,10,'2',9040,'deal:agent-config:vendor-advisor:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9044,'甲方对抗 Agent',NULL,NULL,NULL,NULL,0,0,20,'2',9040,'deal:agent-config:buyer-opponent:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9045,'裁判复盘 Agent',NULL,NULL,NULL,NULL,0,0,30,'2',9040,'deal:agent-config:review-agent:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9046,'Runtime Profile',NULL,NULL,NULL,NULL,0,0,40,'2',9040,'deal:agent-config:runtime-profile:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9047,'模型参数配置',NULL,NULL,NULL,NULL,0,0,10,'2',9041,'deal:agent-config:model-param:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9048,'模型部署配置',NULL,NULL,NULL,NULL,0,0,20,'2',9041,'deal:agent-config:model-deployment:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9049,'模型 Key 配置',NULL,NULL,NULL,NULL,0,0,30,'2',9041,'deal:agent-config:model-api-key:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9050,'Prompt 模板管理',NULL,NULL,NULL,NULL,0,0,10,'2',9042,'deal:agent-config:prompt:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9051,'工具权限配置',NULL,NULL,NULL,NULL,0,0,20,'2',9042,'deal:agent-config:tool-permission:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9052,'输出 Schema 配置',NULL,NULL,NULL,NULL,0,0,30,'2',9042,'deal:agent-config:output-schema:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9053,'Skill DAG 编排',NULL,NULL,NULL,NULL,0,0,40,'2',9042,'deal:agent-config:skill-dag:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9054,'RAG 调度配置',NULL,NULL,NULL,NULL,0,0,50,'2',9042,'deal:agent-config:rag-profile:view',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9055,'管理 MCP 工具',NULL,NULL,NULL,NULL,0,0,60,'2',9042,'deal:agent-config:mcp:manage',0,1,0,0,0,0,NOW(),NOW(),NULL,0),

(9060,'新建项目',NULL,NULL,NULL,NULL,0,0,10,'2',9005,'deal:workbench:create',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9061,'保存进度',NULL,NULL,NULL,NULL,0,0,20,'2',9005,'deal:workbench:update',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9062,'运行初评',NULL,NULL,NULL,NULL,0,0,30,'2',9005,'deal:workbench:assessment:execute',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9063,'运行压力测试',NULL,NULL,NULL,NULL,0,0,40,'2',9005,'deal:workbench:pressure-test:execute',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9064,'生成决策报告',NULL,NULL,NULL,NULL,0,0,50,'2',9005,'deal:workbench:report:generate',0,1,0,0,0,0,NOW(),NOW(),NULL,0),
(9065,'执行工作台动作',NULL,NULL,NULL,NULL,0,0,60,'2',9005,'deal:workbench:execute',0,1,0,0,0,0,NOW(),NOW(),NULL,0);

INSERT INTO `vadmin_auth_role_menus` (`role_id`, `menu_id`)
SELECT r.`id`, m.`id`
FROM `vadmin_auth_role` r
JOIN `vadmin_auth_menu` m ON m.`id` BETWEEN 9001 AND 9099
WHERE r.`is_admin` = 1;
