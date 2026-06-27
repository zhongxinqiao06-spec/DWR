-- Existing database patch for primary Agent support.
-- Run once if the database was created before is_primary was added.

ALTER TABLE `deal_vendor_advisor_agent`
  ADD COLUMN `is_primary` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否主Agent' AFTER `runtime_profile_id`;

ALTER TABLE `deal_buyer_opponent_agent`
  ADD COLUMN `is_primary` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否主Agent' AFTER `runtime_profile_id`;

UPDATE `deal_vendor_advisor_agent`
SET `is_primary` = CASE
  WHEN `advisor_type` = 'executive' OR `agent_name` = '总经理决策 Agent' THEN 1
  ELSE 0
END
WHERE `is_delete` = 0;

UPDATE `deal_buyer_opponent_agent`
SET `is_primary` = CASE
  WHEN `id` = (
    SELECT `primary_buyer`.`id`
    FROM (
      SELECT `id`
      FROM `deal_buyer_opponent_agent`
      WHERE `is_delete` = 0 AND `enabled` = 1 AND `status` = 1
      ORDER BY `sort` ASC, `id` ASC
      LIMIT 1
    ) AS `primary_buyer`
  ) THEN 1
  ELSE 0
END
WHERE `is_delete` = 0;
