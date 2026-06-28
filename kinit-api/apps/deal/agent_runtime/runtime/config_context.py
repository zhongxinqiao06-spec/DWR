#!/usr/bin/python
# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any

from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.common.services import DealCrudService
from apps.deal.data import models as data_models
from apps.deal.workbench import models as workbench_models


class DealRuntimeConfigContextService:
    """Build profile-scoped business context for Agent runtime and MCP/RAG."""

    data_resource_map: dict[str, dict[str, Any]] = {
        "requirement": {
            "model": data_models.DealRequirement,
            "table": "deal_requirement",
            "label": "需求卡片",
            "name_fields": ["requirement_title", "buyer_name"],
            "summary_fields": ["summary", "business_scenario", "budget_range"],
        },
        "project_material": {
            "model": data_models.DealProjectMaterial,
            "table": "deal_project_material",
            "label": "需求材料",
            "name_fields": ["title", "material_category"],
            "summary_fields": ["summary", "source_url", "file_url"],
        },
        "buyer_intel": {
            "model": data_models.DealBuyerIntelRecord,
            "table": "deal_buyer_intel_record",
            "label": "甲方情报",
            "name_fields": ["title", "company_name"],
            "summary_fields": ["summary", "source_url", "info_type"],
        },
        "crawler_result": {
            "model": data_models.DealCrawlerResult,
            "table": "deal_crawler_result",
            "label": "爬虫结果",
            "name_fields": ["title", "url"],
            "summary_fields": ["summary", "url"],
        },
        "history_project": {
            "model": data_models.DealHistoryProject,
            "table": "deal_history_project",
            "label": "历史项目",
            "name_fields": ["project_name"],
            "summary_fields": ["review_summary", "result"],
        },
        "vector_collection": {
            "model": data_models.DealVectorCollection,
            "table": "deal_vector_collection",
            "label": "向量集合",
            "name_fields": ["name", "code"],
            "summary_fields": ["description", "storage_backend"],
        },
        "cleaning_rule": {
            "model": data_models.DealDataCleaningRule,
            "table": "deal_data_cleaning_rule",
            "label": "清洗规则",
            "name_fields": ["rule_name", "rule_type"],
            "summary_fields": ["description", "target_type"],
        },
    }

    def __init__(self, db: AsyncSession):
        self.db = db

    async def build_for_scenario(
        self,
        scenario: str,
        camp_profile_id: int | None = None,
        project_id: int | None = None,
        agent: Any | None = None,
    ) -> dict[str, Any]:
        if scenario == "pressure_test":
            return await self.build_camp_context("buyer", "pressure_test", camp_profile_id, agent)
        if scenario == "vendor_assessment":
            return await self.build_camp_context("vendor", "vendor_assessment", camp_profile_id, agent)
        return await self.build_review_context(project_id)

    async def build_camp_context(
        self,
        camp: str,
        scenario: str,
        camp_profile_id: int | None = None,
        agent: Any | None = None,
    ) -> dict[str, Any]:
        profile, binding = await self._resolve_camp_profile(camp, camp_profile_id)
        data_scope = await self._data_scope(profile.id) if profile else []
        role_profile = await self._role_profile(profile.id, camp, agent) if profile else None
        vector_collection_ids = [
            int(item["source_id"])
            for item in data_scope
            if item.get("source_type") == "vector_collection" and item.get("enabled") == 1
        ]
        applied_refs = self._data_scope_refs(data_scope)
        role_summary = self.serialize(role_profile) if role_profile else None
        profile_payload = self.serialize(profile) if profile else None
        return {
            "camp": camp,
            "scenario": scenario,
            "mode": "camp_profile" if profile else "missing_camp_profile",
            "camp_profile": profile_payload,
            "orchestration_binding": self.serialize(binding) if binding else None,
            "role_profile": role_summary,
            "camp_profile_id": profile.id if profile else None,
            "role_profile_id": role_profile.id if role_profile else None,
            "data_scope": data_scope,
            "vector_collection_ids": vector_collection_ids,
            "resources": {"data_scope": data_scope, "role_profile": role_summary, "camp_profile": profile_payload},
            "summary": {
                "camp": camp,
                "camp_profile_id": profile.id if profile else None,
                "camp_profile_name": profile.profile_name if profile else None,
                "role_profile_id": role_profile.id if role_profile else None,
                "role_name": role_profile.role_name if role_profile else None,
                "data_scope_count": len(data_scope),
                "vector_collection_count": len(vector_collection_ids),
                "message": "运行时只读取画像配置授权的数据范围，并按 Agent 角色匹配角色画像。",
            },
            "applied_data_preview": [
                f"{item.get('source_label')}: {item.get('source_name')}" for item in data_scope[:12]
            ],
            "applied_config_refs": applied_refs,
            "agent_consumers": [],
            "completeness": {
                "score": 100 if profile and role_profile else 60 if profile else 0,
                "items": [
                    {"label": "整体画像", "status": "ready" if profile else "missing"},
                    {"label": "角色画像", "status": "ready" if role_profile else "missing"},
                    {"label": "数据范围", "status": "ready" if data_scope else "partial"},
                ],
            },
            "radar_metrics": [],
        }

    async def build_review_context(self, project_id: int | None = None) -> dict[str, Any]:
        refs = await self._runtime_history_config_refs(project_id) if project_id else []
        return {
            "camp": "review",
            "scenario": "decision_report",
            "mode": "runtime_history",
            "camp_profile": None,
            "role_profile": None,
            "summary": {
                "message": "裁判复盘读取运行过程、甲方输出、乙方输出和用户审批记录。",
                "project_id": project_id,
                "applied_config_ref_count": len(refs),
            },
            "radar_metrics": [],
            "completeness": {"score": 100, "items": []},
            "resources": {},
            "data_scope": [],
            "vector_collection_ids": [],
            "agent_consumers": [],
            "applied_data_preview": [
                f"{ref.get('name') or ref.get('resource_key') or ref.get('resource')}: {ref.get('reason') or 'runtime history'}"
                for ref in refs[:12]
            ],
            "applied_config_refs": refs,
        }

    async def _resolve_camp_profile(
        self,
        camp: str,
        camp_profile_id: int | None = None,
    ) -> tuple[agent_models.DealCampProfile | None, agent_models.DealAgentOrchestrationBinding | None]:
        binding = None
        if not camp_profile_id:
            binding = await self.db.scalar(
                select(agent_models.DealAgentOrchestrationBinding)
                .where(
                    agent_models.DealAgentOrchestrationBinding.is_delete == false(),
                    agent_models.DealAgentOrchestrationBinding.status == 1,
                    agent_models.DealAgentOrchestrationBinding.enabled == 1,
                    agent_models.DealAgentOrchestrationBinding.camp == camp,
                )
                .order_by(
                    agent_models.DealAgentOrchestrationBinding.sort.asc(),
                    agent_models.DealAgentOrchestrationBinding.id.asc(),
                )
                .limit(1)
            )
            camp_profile_id = binding.camp_profile_id if binding else None

        if camp_profile_id:
            profile = await self.db.get(agent_models.DealCampProfile, int(camp_profile_id))
            if profile and not profile.is_delete and profile.status == 1 and profile.enabled == 1 and profile.camp == camp:
                return profile, binding

        profile = await self.db.scalar(
            select(agent_models.DealCampProfile)
            .where(
                agent_models.DealCampProfile.is_delete == false(),
                agent_models.DealCampProfile.status == 1,
                agent_models.DealCampProfile.enabled == 1,
                agent_models.DealCampProfile.camp == camp,
            )
            .order_by(agent_models.DealCampProfile.sort.asc(), agent_models.DealCampProfile.id.asc())
            .limit(1)
        )
        return profile, binding

    async def _data_scope(self, profile_id: int) -> list[dict[str, Any]]:
        rows = (
            await self.db.scalars(
                select(agent_models.DealCampProfileDataScope)
                .where(
                    agent_models.DealCampProfileDataScope.is_delete == false(),
                    agent_models.DealCampProfileDataScope.status == 1,
                    agent_models.DealCampProfileDataScope.enabled == 1,
                    agent_models.DealCampProfileDataScope.profile_id == profile_id,
                )
                .order_by(
                    agent_models.DealCampProfileDataScope.sort.asc(),
                    agent_models.DealCampProfileDataScope.id.asc(),
                )
            )
        ).all()
        result: list[dict[str, Any]] = []
        for row in rows:
            item = self.serialize(row)
            meta = self.data_resource_map.get(row.source_type)
            if meta:
                record = await self.db.get(meta["model"], row.source_id)
                if record is not None and not record.is_delete:
                    record_data = self.serialize(record)
                    item.update(
                        {
                            "source_label": meta["label"],
                            "source_table": meta["table"],
                            "source_name": self._first_value(record_data, meta["name_fields"]),
                            "source_summary": self._first_value(record_data, meta["summary_fields"]),
                            "record": record_data,
                        }
                    )
            result.append(item)
        return result

    async def _role_profile(
        self,
        profile_id: int,
        camp: str,
        agent: Any | None = None,
    ) -> agent_models.DealRoleProfileSnapshot | None:
        role_code = self._role_code(camp, agent)
        candidates = [role_code] if role_code else []
        if camp == "vendor":
            candidates.append("executive" if getattr(agent, "is_primary", 0) == 1 else "technical")
        elif camp == "buyer":
            candidates.append("executive" if getattr(agent, "is_primary", 0) == 1 else "procurement")
        for code in [item for index, item in enumerate(candidates) if item and item not in candidates[:index]]:
            row = await self.db.scalar(
                select(agent_models.DealRoleProfileSnapshot)
                .where(
                    agent_models.DealRoleProfileSnapshot.is_delete == false(),
                    agent_models.DealRoleProfileSnapshot.status == 1,
                    agent_models.DealRoleProfileSnapshot.enabled == 1,
                    agent_models.DealRoleProfileSnapshot.profile_id == profile_id,
                    agent_models.DealRoleProfileSnapshot.camp == camp,
                    agent_models.DealRoleProfileSnapshot.role_code == code,
                )
                .limit(1)
            )
            if row:
                return row
        return await self.db.scalar(
            select(agent_models.DealRoleProfileSnapshot)
            .where(
                agent_models.DealRoleProfileSnapshot.is_delete == false(),
                agent_models.DealRoleProfileSnapshot.status == 1,
                agent_models.DealRoleProfileSnapshot.enabled == 1,
                agent_models.DealRoleProfileSnapshot.profile_id == profile_id,
                agent_models.DealRoleProfileSnapshot.camp == camp,
            )
            .order_by(agent_models.DealRoleProfileSnapshot.sort.asc(), agent_models.DealRoleProfileSnapshot.id.asc())
            .limit(1)
        )

    @staticmethod
    def _role_code(camp: str, agent: Any | None = None) -> str | None:
        if not agent:
            return None
        if camp == "vendor":
            return getattr(agent, "advisor_type", None) or (getattr(agent, "agent_payload", {}) or {}).get("advisor_type")
        payload = getattr(agent, "agent_payload", {}) or {}
        name = str(getattr(agent, "agent_name", "") or payload.get("agent_name") or "")
        if getattr(agent, "is_primary", 0) == 1 or any(token in name for token in ["总经理", "决策", "主 Agent"]):
            return "executive"
        if any(token in name for token in ["技术", "IT"]):
            return "technical"
        if "财务" in name or "预算" in name:
            return "finance"
        if "业务" in name:
            return "business"
        return "procurement"

    @staticmethod
    def _data_scope_refs(data_scope: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "resource_key": item.get("source_type"),
                "id": item.get("source_id"),
                "name": item.get("source_name"),
                "reason": "阵营画像授权数据源",
            }
            for item in data_scope
        ]

    async def _runtime_history_config_refs(self, project_id: int) -> list[dict[str, Any]]:
        refs: list[dict[str, Any]] = []
        tasks = (
            await self.db.scalars(
                select(workbench_models.DealAgentRunTask)
                .where(
                    workbench_models.DealAgentRunTask.is_delete == false(),
                    workbench_models.DealAgentRunTask.project_id == project_id,
                    workbench_models.DealAgentRunTask.task_status == "succeeded",
                    workbench_models.DealAgentRunTask.scenario.in_(["pressure_test", "vendor_assessment"]),
                )
                .order_by(workbench_models.DealAgentRunTask.id.desc())
                .limit(30)
            )
        ).all()
        for task in tasks:
            refs.extend(self._refs_from_payload(task.final_output_json))

        rounds = (
            await self.db.scalars(
                select(workbench_models.DealConfrontationRound)
                .where(
                    workbench_models.DealConfrontationRound.is_delete == false(),
                    workbench_models.DealConfrontationRound.project_id == project_id,
                )
                .order_by(
                    workbench_models.DealConfrontationRound.round_no.desc(),
                    workbench_models.DealConfrontationRound.id.desc(),
                )
                .limit(30)
            )
        ).all()
        for row in rounds:
            refs.extend(self._refs_from_payload(row.advisor_suggestion_json))

        return self._dedupe_config_refs(refs)[:50]

    @staticmethod
    def _refs_from_payload(payload: Any) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        refs = payload.get("applied_config_refs") or []
        return [ref for ref in refs if isinstance(ref, dict)]

    @staticmethod
    def _dedupe_config_refs(refs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[tuple[str, Any]] = set()
        result: list[dict[str, Any]] = []
        for ref in refs:
            resource_key = str(ref.get("resource_key") or ref.get("resource") or "")
            key = (resource_key, ref.get("id"))
            if key in seen:
                continue
            seen.add(key)
            result.append(ref)
        return result

    @staticmethod
    def serialize(obj: Any) -> dict[str, Any]:
        return DealCrudService.serialize(obj)

    @staticmethod
    def serialize_profile(profile: agent_models.DealCampProfile | None) -> dict[str, Any] | None:
        return DealCrudService.serialize(profile) if profile else None

    @staticmethod
    def _first_value(row: dict[str, Any], fields: list[str]) -> Any:
        return next((row.get(field) for field in fields if row.get(field)), None)
