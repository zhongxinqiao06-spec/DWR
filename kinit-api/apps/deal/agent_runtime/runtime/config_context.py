#!/usr/bin/python
# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any

from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.buyer_config import models as buyer_models
from apps.deal.common.services import DealCrudService
from apps.deal.vendor_config import models as vendor_models


class DealRuntimeConfigContextService:
    """Build compact business configuration context for Agent runtime and previews."""

    vendor_resource_map = {
        "role_profiles": vendor_models.DealVendorRoleProfile,
        "technical_capabilities": vendor_models.DealTechnicalCapability,
        "delivery_capabilities": vendor_models.DealDeliveryCapability,
        "cost_pricing_models": vendor_models.DealCostPricingModel,
        "legal_redlines": vendor_models.DealLegalRedline,
        "sales_concessions": vendor_models.DealSalesConcessionStrategy,
        "executive_preferences": vendor_models.DealExecutiveDecisionPreference,
    }

    buyer_resource_map = {
        "profile_templates": buyer_models.DealBuyerProfileTemplate,
        "price_pressure_strategies": buyer_models.DealPricePressureStrategy,
        "schedule_pressure_strategies": buyer_models.DealSchedulePressureStrategy,
        "scope_expansion_strategies": buyer_models.DealScopeExpansionStrategy,
        "acceptance_pressure_strategies": buyer_models.DealAcceptancePressureStrategy,
        "payment_pressure_strategies": buyer_models.DealPaymentPressureStrategy,
        "challenge_scripts": buyer_models.DealChallengeScript,
    }

    def __init__(self, db: AsyncSession):
        self.db = db

    async def build_for_scenario(self, scenario: str) -> dict[str, Any]:
        if scenario == "pressure_test":
            return await self.build_buyer_context()
        if scenario == "vendor_assessment":
            return await self.build_vendor_context()
        return {
            "camp": "review",
            "scenario": scenario,
            "summary": {"message": "裁判复盘场景沿用运行过程、乙方和甲方输出作为主要上下文。"},
            "radar_metrics": [],
            "completeness": {"score": 100, "items": []},
            "resources": {},
            "applied_rules_preview": [],
            "applied_config_refs": [],
        }

    async def build_vendor_context(self) -> dict[str, Any]:
        resources = {
            name: await self._active_rows(model)
            for name, model in self.vendor_resource_map.items()
        }
        completeness_items = [
            self._completion_item("角色画像", resources["role_profiles"], 6),
            self._completion_item("技术能力", resources["technical_capabilities"], 1),
            self._completion_item("交付能力", resources["delivery_capabilities"], 1),
            self._completion_item("成本报价", resources["cost_pricing_models"], 1),
            self._completion_item("法务红线", resources["legal_redlines"], 3),
            self._completion_item("销售让步", resources["sales_concessions"], 2),
            self._completion_item("决策偏好", resources["executive_preferences"], 1),
        ]
        radar_metrics = [
            {"label": "画像完整度", "value": self._completion_score(resources["role_profiles"], 6)},
            {"label": "技术能力", "value": self._technical_score(resources["technical_capabilities"])},
            {"label": "交付产能", "value": self._delivery_score(resources["delivery_capabilities"])},
            {"label": "报价底线", "value": self._pricing_score(resources["cost_pricing_models"])},
            {"label": "红线强度", "value": self._legal_score(resources["legal_redlines"])},
            {"label": "让步策略", "value": self._completion_score(resources["sales_concessions"], 2)},
        ]
        applied_refs = self._vendor_config_refs(resources)
        return {
            "camp": "vendor",
            "scenario": "vendor_assessment",
            "summary": {
                "profile_count": len(resources["role_profiles"]),
                "capability_count": len(resources["technical_capabilities"]) + len(resources["delivery_capabilities"]),
                "redline_count": len(resources["legal_redlines"]),
                "concession_count": len(resources["sales_concessions"]),
                "primary_rule": "模型应优先采纳乙方成本、交付、法务红线和总经理偏好；硬红线高于成交概率。",
            },
            "radar_metrics": radar_metrics,
            "completeness": {
                "score": self._average([item["score"] for item in completeness_items]),
                "items": completeness_items,
            },
            "resources": resources,
            "applied_rules_preview": [
                *self._preview_vendor_pricing(resources["cost_pricing_models"]),
                *self._preview_vendor_legal(resources["legal_redlines"]),
                *self._preview_vendor_concessions(resources["sales_concessions"]),
            ][:12],
            "applied_config_refs": applied_refs,
        }

    async def build_buyer_context(self) -> dict[str, Any]:
        resources = {
            name: await self._active_rows(model)
            for name, model in self.buyer_resource_map.items()
        }
        completeness_items = [
            self._completion_item("甲方画像", resources["profile_templates"], 1),
            self._completion_item("压价策略", resources["price_pressure_strategies"], 1),
            self._completion_item("压周期策略", resources["schedule_pressure_strategies"], 1),
            self._completion_item("扩范围策略", resources["scope_expansion_strategies"], 1),
            self._completion_item("验收施压", resources["acceptance_pressure_strategies"], 1),
            self._completion_item("付款施压", resources["payment_pressure_strategies"], 1),
            self._completion_item("质疑话术", resources["challenge_scripts"], 2),
        ]
        radar_metrics = [
            {"label": "画像完整度", "value": self._completion_score(resources["profile_templates"], 1)},
            {"label": "压价强度", "value": self._buyer_price_score(resources["price_pressure_strategies"])},
            {"label": "周期压力", "value": self._buyer_schedule_score(resources["schedule_pressure_strategies"])},
            {"label": "范围扩张", "value": self._completion_score(resources["scope_expansion_strategies"], 1)},
            {"label": "验收压力", "value": self._completion_score(resources["acceptance_pressure_strategies"], 1)},
            {"label": "付款压力", "value": self._buyer_payment_score(resources["payment_pressure_strategies"])},
        ]
        applied_refs = self._buyer_config_refs(resources)
        return {
            "camp": "buyer",
            "scenario": "pressure_test",
            "summary": {
                "profile_count": len(resources["profile_templates"]),
                "pressure_strategy_count": sum(
                    len(resources[key])
                    for key in [
                        "price_pressure_strategies",
                        "schedule_pressure_strategies",
                        "scope_expansion_strategies",
                        "acceptance_pressure_strategies",
                        "payment_pressure_strategies",
                    ]
                ),
                "challenge_script_count": len(resources["challenge_scripts"]),
                "primary_rule": "模型应按甲方画像和施压策略生成真实对抗动作，同时保留乙方反制提示供复盘使用。",
            },
            "radar_metrics": radar_metrics,
            "completeness": {
                "score": self._average([item["score"] for item in completeness_items]),
                "items": completeness_items,
            },
            "resources": resources,
            "applied_rules_preview": [
                *self._preview_buyer_price(resources["price_pressure_strategies"]),
                *self._preview_buyer_schedule(resources["schedule_pressure_strategies"]),
                *self._preview_buyer_scope(resources["scope_expansion_strategies"]),
                *self._preview_buyer_payment(resources["payment_pressure_strategies"]),
                *self._preview_buyer_challenges(resources["challenge_scripts"]),
            ][:12],
            "applied_config_refs": applied_refs,
        }

    async def _active_rows(self, model: type[Any]) -> list[dict[str, Any]]:
        sql = select(model).where(model.is_delete == false(), model.status == 1)
        if "enabled" in DealCrudService.columns(model):
            sql = sql.where(model.enabled == 1)
        rows = (await self.db.scalars(sql.order_by(model.sort.asc(), model.id.asc()).limit(200))).all()
        return [DealCrudService.serialize(row) for row in rows]

    @staticmethod
    def _completion_item(label: str, rows: list[dict[str, Any]], expected: int) -> dict[str, Any]:
        count = len(rows)
        score = DealRuntimeConfigContextService._completion_score(rows, expected)
        return {
            "label": label,
            "count": count,
            "expected": expected,
            "score": score,
            "status": "ready" if score >= 100 else "partial" if score > 0 else "missing",
        }

    @staticmethod
    def _completion_score(rows: list[dict[str, Any]], expected: int) -> int:
        if expected <= 0:
            return 100
        return min(100, int(round(len(rows) / expected * 100)))

    @staticmethod
    def _average(values: list[int]) -> int:
        if not values:
            return 0
        return int(round(sum(values) / len(values)))

    @staticmethod
    def _first(rows: list[dict[str, Any]]) -> dict[str, Any]:
        return rows[0] if rows else {}

    @staticmethod
    def _technical_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        level = str(DealRuntimeConfigContextService._first(rows).get("level") or "").lower()
        if level in {"strong", "advanced", "high"}:
            return 92
        if level in {"medium", "normal"}:
            return 72
        return 82

    @staticmethod
    def _delivery_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        row = DealRuntimeConfigContextService._first(rows)
        people = int(row.get("available_people") or 0)
        cycle = int(row.get("standard_cycle_days") or 0)
        people_score = min(50, people * 8)
        cycle_score = 42 if cycle and cycle <= 75 else 34 if cycle and cycle <= 100 else 24
        return min(100, people_score + cycle_score)

    @staticmethod
    def _pricing_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        row = DealRuntimeConfigContextService._first(rows)
        margin = float(row.get("min_margin_rate") or 0)
        risk_factor = float(row.get("risk_factor") or 1)
        return min(100, int(round(55 + margin * 100 + max(0, risk_factor - 1) * 60)))

    @staticmethod
    def _legal_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        hard_count = len([row for row in rows if row.get("severity") == "hard" or row.get("must_escalate") == 1])
        return min(100, 55 + hard_count * 15 + min(15, len(rows) * 3))

    @staticmethod
    def _buyer_price_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        max_discount = max(float(row.get("target_discount_rate") or 0) for row in rows)
        return min(100, int(round(60 + max_discount * 180)))

    @staticmethod
    def _buyer_schedule_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        target_days = min(int(row.get("target_days") or 120) for row in rows)
        if target_days <= 60:
            return 92
        if target_days <= 90:
            return 78
        return 62

    @staticmethod
    def _buyer_payment_score(rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        max_tail_days = max(int(row.get("target_days") or 0) for row in rows)
        max_tail_rate = max(float(row.get("tail_payment_rate") or 0) for row in rows)
        return min(100, int(round(50 + min(30, max_tail_days / 4) + max_tail_rate * 40)))

    @staticmethod
    def _ref(resource: str, row: dict[str, Any], name_fields: list[str], reason: str) -> dict[str, Any]:
        name = next((row.get(field) for field in name_fields if row.get(field)), None) or f"#{row.get('id')}"
        return {"resource": resource, "id": row.get("id"), "name": name, "reason": reason}

    def _vendor_config_refs(self, resources: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        refs: list[dict[str, Any]] = []
        refs.extend(self._ref("deal_vendor_role_profile", row, ["role_name", "role_type"], "匹配乙方顾问角色画像") for row in resources["role_profiles"])
        refs.extend(self._ref("deal_technical_capability", row, ["capability_name"], "约束技术可承接范围") for row in resources["technical_capabilities"])
        refs.extend(self._ref("deal_delivery_capability", row, ["team_type"], "约束周期、产能和验收路径") for row in resources["delivery_capabilities"])
        refs.extend(self._ref("deal_cost_pricing_model", row, ["model_name"], "计算成本、报价底线和毛利") for row in resources["cost_pricing_models"])
        refs.extend(self._ref("deal_legal_redline", row, ["redline_name"], "硬红线和升级条件") for row in resources["legal_redlines"])
        refs.extend(self._ref("deal_sales_concession_strategy", row, ["strategy_name"], "让步必须绑定交换条件") for row in resources["sales_concessions"])
        refs.extend(self._ref("deal_executive_decision_preference", row, ["preference_name"], "总经理最终决策权重") for row in resources["executive_preferences"])
        return refs

    def _buyer_config_refs(self, resources: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        refs: list[dict[str, Any]] = []
        refs.extend(self._ref("deal_buyer_profile_template", row, ["template_name"], "甲方采购画像和决策链") for row in resources["profile_templates"])
        refs.extend(self._ref("deal_price_pressure_strategy", row, ["strategy_name"], "压价目标与话术") for row in resources["price_pressure_strategies"])
        refs.extend(self._ref("deal_schedule_pressure_strategy", row, ["strategy_name"], "压周期目标和风险") for row in resources["schedule_pressure_strategies"])
        refs.extend(self._ref("deal_scope_expansion_strategy", row, ["strategy_name"], "扩范围动作和边界冲突") for row in resources["scope_expansion_strategies"])
        refs.extend(self._ref("deal_acceptance_pressure_strategy", row, ["strategy_name"], "验收施压动作") for row in resources["acceptance_pressure_strategies"])
        refs.extend(self._ref("deal_payment_pressure_strategy", row, ["strategy_name"], "付款账期和尾款压力") for row in resources["payment_pressure_strategies"])
        refs.extend(self._ref("deal_challenge_script", row, ["challenge_type", "question_text"], "质疑话术和甲方意图") for row in resources["challenge_scripts"])
        return refs

    @staticmethod
    def _preview_vendor_pricing(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"报价模型「{row.get('model_name')}」要求最低毛利 {float(row.get('min_margin_rate') or 0):.0%}，风险系数 {row.get('risk_factor') or '-'}。"
            for row in rows[:3]
        ]

    @staticmethod
    def _preview_vendor_legal(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"{'硬红线' if row.get('severity') == 'hard' or row.get('must_escalate') == 1 else '软红线'}「{row.get('redline_name')}」命中时需按交换条件处理。"
            for row in rows[:5]
        ]

    @staticmethod
    def _preview_vendor_concessions(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"让步策略「{row.get('strategy_name')}」适用于{row.get('scenario') or '通用场景'}，审批层级 {row.get('approval_level') or '未设置'}。"
            for row in rows[:4]
        ]

    @staticmethod
    def _preview_buyer_price(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"压价策略「{row.get('strategy_name')}」目标降幅 {float(row.get('target_discount_rate') or 0):.0%}。"
            for row in rows[:3]
        ]

    @staticmethod
    def _preview_buyer_schedule(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"压周期策略「{row.get('strategy_name')}」目标 {row.get('target_days') or '-'} 天。"
            for row in rows[:3]
        ]

    @staticmethod
    def _preview_buyer_scope(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"扩范围策略「{row.get('strategy_name')}」会制造边界冲突：{row.get('boundary_conflict_hint') or '未填写'}"
            for row in rows[:3]
        ]

    @staticmethod
    def _preview_buyer_payment(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"付款施压「{row.get('strategy_name')}」目标账期 {row.get('target_days') or '-'} 天，尾款 {float(row.get('tail_payment_rate') or 0):.0%}。"
            for row in rows[:3]
        ]

    @staticmethod
    def _preview_buyer_challenges(rows: list[dict[str, Any]]) -> list[str]:
        return [
            f"质疑话术「{row.get('challenge_type')}」风险等级 {row.get('risk_level') or '未设置'}。"
            for row in rows[:4]
        ]
