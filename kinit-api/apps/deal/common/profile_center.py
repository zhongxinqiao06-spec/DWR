#!/usr/bin/python
# -*- coding: utf-8 -*-

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.model_gateway import ModelGatewayService
from apps.deal.common.registry import DealResourceSpec
from apps.deal.common.services import DealCrudService
from apps.deal.data import models as data_models


class DealCampProfileService(DealCrudService):
    data_resource_map: dict[str, dict[str, Any]] = {
        "requirement": {
            "model": data_models.DealRequirement,
            "label": "需求卡片",
            "name_fields": ["requirement_title", "buyer_name"],
            "summary_fields": ["summary", "business_scenario", "budget_range"],
        },
        "project_material": {
            "model": data_models.DealProjectMaterial,
            "label": "需求材料",
            "name_fields": ["title", "material_category"],
            "summary_fields": ["summary", "source_url"],
        },
        "buyer_intel": {
            "model": data_models.DealBuyerIntelRecord,
            "label": "甲方情报",
            "name_fields": ["title", "company_name"],
            "summary_fields": ["summary", "source_url", "info_type"],
        },
        "crawler_result": {
            "model": data_models.DealCrawlerResult,
            "label": "爬虫结果",
            "name_fields": ["title", "url"],
            "summary_fields": ["summary", "url"],
        },
        "history_project": {
            "model": data_models.DealHistoryProject,
            "label": "历史项目",
            "name_fields": ["project_name"],
            "summary_fields": ["review_summary", "result"],
        },
        "vector_collection": {
            "model": data_models.DealVectorCollection,
            "label": "向量集合",
            "name_fields": ["name", "code"],
            "summary_fields": ["description", "storage_backend"],
        },
        "cleaning_rule": {
            "model": data_models.DealDataCleaningRule,
            "label": "清洗规则",
            "name_fields": ["rule_name", "rule_type"],
            "summary_fields": ["description", "target_type"],
        },
    }

    role_templates: dict[str, list[dict[str, str]]] = {
        "vendor": [
            {"role_code": "technical", "role_name": "乙方技术顾问", "role_type": "advisor"},
            {"role_code": "delivery", "role_name": "乙方交付顾问", "role_type": "advisor"},
            {"role_code": "finance", "role_name": "乙方财务顾问", "role_type": "advisor"},
            {"role_code": "legal", "role_name": "乙方法务顾问", "role_type": "advisor"},
            {"role_code": "sales", "role_name": "乙方销售顾问", "role_type": "advisor"},
            {"role_code": "executive", "role_name": "乙方总经理决策", "role_type": "primary"},
        ],
        "buyer": [
            {"role_code": "procurement", "role_name": "甲方采购经理", "role_type": "opponent"},
            {"role_code": "business", "role_name": "甲方业务负责人", "role_type": "opponent"},
            {"role_code": "technical", "role_name": "甲方 IT/技术评审", "role_type": "opponent"},
            {"role_code": "finance", "role_name": "甲方财务/预算", "role_type": "opponent"},
            {"role_code": "executive", "role_name": "甲方总经理决策", "role_type": "primary"},
        ],
    }

    def __init__(self, db: AsyncSession, specs: tuple[DealResourceSpec, ...], camp: str):
        super().__init__(db, specs)
        self.camp = camp

    async def list_records(self, slug: str, *args: Any, **kwargs: Any):
        if slug == "profiles":
            filters = dict(kwargs.get("filters") or {})
            filters["camp"] = self.camp
            kwargs["filters"] = filters
        return await super().list_records(slug, *args, **kwargs)

    async def create_record(self, slug: str, data: dict[str, Any], user_id: int | None = None) -> dict[str, Any]:
        if slug == "profiles":
            data = {**data, "camp": self.camp}
            data.setdefault("version", "v1")
        return await super().create_record(slug, data, user_id)

    async def update_record(
        self,
        slug: str,
        data_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        if slug == "profiles":
            data = {**data, "camp": self.camp}
        return await super().update_record(slug, data_id, data, user_id)

    async def data_scopes(self, profile_id: int) -> list[dict[str, Any]]:
        await self._profile(profile_id)
        rows = (
            await self.db.scalars(
                select(agent_models.DealCampProfileDataScope).where(
                    agent_models.DealCampProfileDataScope.is_delete == false(),
                    agent_models.DealCampProfileDataScope.profile_id == profile_id,
                ).order_by(agent_models.DealCampProfileDataScope.sort.asc(), agent_models.DealCampProfileDataScope.id.asc())
            )
        ).all()
        return [await self._scope_payload(row) for row in rows]

    async def add_data_scope(
        self,
        profile_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        await self._profile(profile_id)
        source_type = data.get("source_type")
        source_id = int(data.get("source_id") or 0)
        if source_type not in self.data_resource_map or not source_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="数据源类型或 ID 不正确")
        existing = (
            await self.db.scalars(
                select(agent_models.DealCampProfileDataScope).where(
                    agent_models.DealCampProfileDataScope.is_delete == false(),
                    agent_models.DealCampProfileDataScope.profile_id == profile_id,
                    agent_models.DealCampProfileDataScope.source_type == source_type,
                    agent_models.DealCampProfileDataScope.source_id == source_id,
                ).limit(1)
            )
        ).first()
        if existing:
            return await self._scope_payload(existing)
        payload = self.clean_payload(
            agent_models.DealCampProfileDataScope,
            {
                **data,
                "profile_id": profile_id,
                "purpose": data.get("purpose") or "profile_context",
                "enabled": data.get("enabled", 1),
                "status": data.get("status", 1),
            },
            user_id=user_id,
        )
        obj = agent_models.DealCampProfileDataScope(**payload)
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return await self._scope_payload(obj)

    async def delete_data_scopes(self, profile_id: int, ids: list[int], user_id: int | None = None) -> dict[str, Any]:
        await self._profile(profile_id)
        rows = (
            await self.db.scalars(
                select(agent_models.DealCampProfileDataScope).where(
                    agent_models.DealCampProfileDataScope.profile_id == profile_id,
                    agent_models.DealCampProfileDataScope.id.in_(ids),
                )
            )
        ).all()
        now = datetime.now()
        for row in rows:
            row.is_delete = True
            row.delete_datetime = now
            row.modifier_id = user_id
        await self.db.flush()
        return {"deleted": len(rows), "ids": ids}

    async def roles(self, profile_id: int) -> list[dict[str, Any]]:
        await self._profile(profile_id)
        rows = (
            await self.db.scalars(
                select(agent_models.DealRoleProfileSnapshot).where(
                    agent_models.DealRoleProfileSnapshot.is_delete == false(),
                    agent_models.DealRoleProfileSnapshot.profile_id == profile_id,
                ).order_by(agent_models.DealRoleProfileSnapshot.sort.asc(), agent_models.DealRoleProfileSnapshot.id.asc())
            )
        ).all()
        return [self.serialize(row) for row in rows]

    async def update_role(
        self,
        profile_id: int,
        role_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        await self._profile(profile_id)
        role = await self.db.get(agent_models.DealRoleProfileSnapshot, role_id)
        if role is None or role.is_delete or role.profile_id != profile_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色画像不存在")
        payload = self.clean_payload(agent_models.DealRoleProfileSnapshot, data, user_id=user_id, is_update=True)
        for key, value in payload.items():
            setattr(role, key, value)
        await self.db.flush()
        await self.db.refresh(role)
        return self.serialize(role)

    async def generation_runs(self, profile_id: int) -> list[dict[str, Any]]:
        await self._profile(profile_id)
        rows = (
            await self.db.scalars(
                select(agent_models.DealProfileGenerationRun).where(
                    agent_models.DealProfileGenerationRun.is_delete == false(),
                    agent_models.DealProfileGenerationRun.profile_id == profile_id,
                ).order_by(agent_models.DealProfileGenerationRun.id.desc()).limit(20)
            )
        ).all()
        return [self.serialize(row) for row in rows]

    async def generate_profile(
        self,
        profile_id: int,
        data: dict[str, Any] | None = None,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        profile = await self._profile(profile_id)
        data = data or {}
        scopes = await self.data_scopes(profile_id)
        digest = self._digest(scopes)
        model_param_id = data.get("model_param_id")
        run = agent_models.DealProfileGenerationRun(
            profile_id=profile_id,
            camp=self.camp,
            run_code=f"profile-run-{uuid.uuid4().hex[:16]}",
            run_status="running",
            model_param_id=model_param_id,
            input_json={"data_scopes": scopes, "instruction": data.get("instruction")},
            started_at=datetime.now(),
            creator_id=user_id,
            modifier_id=user_id,
        )
        self.db.add(run)
        await self.db.flush()

        generated = self._fallback_profile(profile, scopes)
        if data.get("use_model") and model_param_id:
            try:
                text = await ModelGatewayService(self.db).chat(
                    [
                        {"role": "system", "content": "你是 DealWarRoom 画像生成器，请基于可用数据生成整体画像和角色画像，输出 JSON。"},
                        {
                            "role": "user",
                            "content": json.dumps(
                                {"camp": self.camp, "profile": self.serialize(profile), "data_scopes": scopes},
                                ensure_ascii=False,
                                default=str,
                            ),
                        },
                    ],
                    model_param_id=int(model_param_id),
                    context={"camp": self.camp, "profile_id": profile_id},
                )
                parsed = self._parse_json(text)
                if parsed:
                    generated = self._merge_generated(generated, parsed)
            except Exception as exc:  # noqa: BLE001
                run.error_message = str(exc)

        profile.source_digest = digest
        profile.profile_text = generated["profile_text"]
        profile.profile_json = generated["profile_json"]
        await self._upsert_roles(profile, generated["roles"], digest, user_id)
        run.run_status = "succeeded"
        run.output_json = generated
        run.finished_at = datetime.now()
        await self.db.flush()
        await self.db.refresh(profile)
        await self.db.refresh(run)
        return {
            "profile": self.serialize(profile),
            "roles": await self.roles(profile_id),
            "run": self.serialize(run),
        }

    async def _profile(self, profile_id: int) -> agent_models.DealCampProfile:
        profile = await self.db.get(agent_models.DealCampProfile, profile_id)
        if profile is None or profile.is_delete or profile.camp != self.camp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="画像不存在")
        return profile

    async def _scope_payload(self, row: agent_models.DealCampProfileDataScope) -> dict[str, Any]:
        data = self.serialize(row)
        meta = self.data_resource_map.get(row.source_type)
        if not meta:
            return data
        record = await self.db.get(meta["model"], row.source_id)
        if record is None or record.is_delete:
            return {**data, "source_label": meta["label"], "source_name": f"#{row.source_id}", "record": None}
        record_data = self.serialize(record)
        data.update(
            {
                "source_label": meta["label"],
                "source_name": self._first_value(record_data, meta["name_fields"]),
                "source_summary": self._first_value(record_data, meta["summary_fields"]),
                "record": record_data,
            }
        )
        return data

    async def _upsert_roles(
        self,
        profile: agent_models.DealCampProfile,
        roles: list[dict[str, Any]],
        digest: str,
        user_id: int | None,
    ) -> None:
        existing_rows = (
            await self.db.scalars(
                select(agent_models.DealRoleProfileSnapshot).where(
                    agent_models.DealRoleProfileSnapshot.is_delete == false(),
                    agent_models.DealRoleProfileSnapshot.profile_id == profile.id,
                )
            )
        ).all()
        existing = {row.role_code: row for row in existing_rows}
        for index, role_data in enumerate(roles, start=1):
            role_code = role_data["role_code"]
            role = existing.get(role_code)
            if role is None:
                role = agent_models.DealRoleProfileSnapshot(
                    profile_id=profile.id,
                    camp=self.camp,
                    role_code=role_code,
                    role_name=role_data.get("role_name") or role_code,
                    role_type=role_data.get("role_type"),
                    creator_id=user_id,
                )
                self.db.add(role)
            role.role_name = role_data.get("role_name") or role.role_name
            role.role_type = role_data.get("role_type")
            role.profile_text = role_data.get("profile_text")
            role.profile_json = role_data.get("profile_json")
            role.source_digest = digest
            role.enabled = 1
            role.status = 1
            role.sort = index
            role.modifier_id = user_id

    def _fallback_profile(self, profile: agent_models.DealCampProfile, scopes: list[dict[str, Any]]) -> dict[str, Any]:
        scope_lines = [
            f"{item.get('source_label')}: {item.get('source_name')} - {item.get('source_summary') or ''}"
            for item in scopes
        ]
        camp_label = "乙方" if self.camp == "vendor" else "甲方"
        profile_text = (
            f"{camp_label}整体画像《{profile.profile_name}》基于 {len(scopes)} 个可用数据源生成。\n"
            f"可用数据范围：\n" + "\n".join(scope_lines[:20])
        )
        roles = []
        for template in self.role_templates[self.camp]:
            role_text = (
                f"{template['role_name']}画像：优先读取当前整体画像授权的数据范围，"
                f"围绕 {template['role_code']} 角色职责生成分析、建议和可追溯依据。"
            )
            roles.append(
                {
                    **template,
                    "profile_text": role_text,
                    "profile_json": {
                        "camp": self.camp,
                        "roleCode": template["role_code"],
                        "dataScopeCount": len(scopes),
                        "evidence": scope_lines[:8],
                    },
                }
            )
        return {
            "profile_text": profile_text,
            "profile_json": {"camp": self.camp, "dataScopeCount": len(scopes), "sources": scope_lines[:20]},
            "roles": roles,
        }

    def _merge_generated(self, fallback: dict[str, Any], parsed: dict[str, Any]) -> dict[str, Any]:
        profile_text = parsed.get("profile_text") or parsed.get("profileText") or fallback["profile_text"]
        profile_json = parsed.get("profile_json") or parsed.get("profileJson") or fallback["profile_json"]
        roles = parsed.get("roles") if isinstance(parsed.get("roles"), list) else fallback["roles"]
        normalized_roles = []
        templates = {item["role_code"]: item for item in self.role_templates[self.camp]}
        for item in roles:
            role_code = item.get("role_code") or item.get("roleCode")
            if role_code not in templates:
                continue
            normalized_roles.append(
                {
                    **templates[role_code],
                    "profile_text": item.get("profile_text") or item.get("profileText") or "",
                    "profile_json": item.get("profile_json") or item.get("profileJson") or item,
                }
            )
        return {"profile_text": profile_text, "profile_json": profile_json, "roles": normalized_roles or fallback["roles"]}

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any] | None:
        try:
            return json.loads(text)
        except Exception:
            start = text.find("{")
            end = text.rfind("}")
            if start >= 0 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except Exception:
                    return None
        return None

    @staticmethod
    def _digest(scopes: list[dict[str, Any]]) -> str:
        payload = json.dumps(scopes, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @staticmethod
    def _first_value(row: dict[str, Any], fields: list[str]) -> Any:
        return next((row.get(field) for field in fields if row.get(field)), None)
