#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any

from sqlalchemy import false, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.model_gateway.crypto import encrypt_secret, hash_secret, mask_secret, secret_prefix
from apps.deal.common.registry import AGENT_CONFIG_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService


class DealAgentConfigService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, AGENT_CONFIG_RESOURCE_SPECS)

    primary_agent_slugs = {
        "vendor-advisor-agents": agent_models.DealVendorAdvisorAgent,
        "buyer-opponent-agents": agent_models.DealBuyerOpponentAgent,
    }

    @classmethod
    def serialize(cls, obj: Any) -> dict[str, Any]:
        data = super().serialize(obj)
        if getattr(obj, "__tablename__", "") == "deal_model_api_key":
            data.pop("key_ciphertext", None)
            data["api_key_masked"] = mask_secret(data.get("key_prefix"))
        return data

    @classmethod
    def clean_payload(
        cls,
        model: type[Any],
        data: dict[str, Any],
        user_id: int | None = None,
        is_update: bool = False,
    ) -> dict[str, Any]:
        payload = super().clean_payload(model, data, user_id=user_id, is_update=is_update)
        if getattr(model, "__tablename__", "") == "deal_model_api_key":
            raw_key = data.get("api_key") or data.get("key")
            if raw_key:
                payload["key_prefix"] = secret_prefix(raw_key)
                payload["key_hash"] = hash_secret(raw_key)
                payload["key_ciphertext"] = encrypt_secret(raw_key)
        return payload

    async def list_records(
        self,
        slug: str,
        page: int = 1,
        limit: int = 10,
        keyword: str | None = None,
        filters: dict[str, Any] | None = None,
        order_field: str | None = None,
        order: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        rows, count = await super().list_records(
            slug,
            page=page,
            limit=limit,
            keyword=keyword,
            filters=filters,
            order_field=order_field,
            order=order,
        )
        if slug == "model-deployments":
            rows = await self._enrich_model_deployments(rows)
        return rows, count

    async def get_record(self, slug: str, data_id: int) -> dict[str, Any]:
        row = await super().get_record(slug, data_id)
        if slug == "model-deployments":
            return (await self._enrich_model_deployments([row]))[0]
        return row

    async def create_record(
        self,
        slug: str,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        if slug in self.primary_agent_slugs:
            return await self._create_primary_agent(slug, data, user_id=user_id)
        if slug == "orchestration-bindings":
            return await self._create_orchestration_binding(data, user_id=user_id)
        row = await super().create_record(slug, data, user_id=user_id)
        if slug == "model-deployments":
            return (await self._enrich_model_deployments([row]))[0]
        return row

    async def update_record(
        self,
        slug: str,
        data_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        if slug in self.primary_agent_slugs:
            return await self._update_primary_agent(slug, data_id, data, user_id=user_id)
        if slug == "orchestration-bindings":
            return await self._update_orchestration_binding(data_id, data, user_id=user_id)
        row = await super().update_record(slug, data_id, data, user_id=user_id)
        if slug == "model-deployments":
            return (await self._enrich_model_deployments([row]))[0]
        return row

    async def delete_records(self, slug: str, ids: list[int], user_id: int | None = None) -> dict[str, Any]:
        if slug in self.primary_agent_slugs:
            await self._validate_primary_agent_delete(slug, ids)
        return await super().delete_records(slug, ids, user_id=user_id)

    async def _create_primary_agent(
        self,
        slug: str,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        spec = self.get_spec(slug)
        payload = self.clean_payload(spec.model, data, user_id=user_id)
        payload["is_primary"] = self._as_flag(payload.get("is_primary"))
        is_active = self._payload_is_active(payload)
        if payload["is_primary"] and not is_active:
            raise ValueError("主 Agent 必须启用且状态正常")
        if is_active and not await self._has_active_primary(spec.model):
            payload["is_primary"] = 1

        obj = spec.model(**payload)
        self.db.add(obj)
        await self.db.flush()
        if obj.is_primary == 1:
            await self._clear_other_primary(spec.model, obj.id)
            await self.db.flush()
        await self.db.refresh(obj)
        return self.serialize(obj)

    async def _update_primary_agent(
        self,
        slug: str,
        data_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        spec = self.get_spec(slug)
        obj = await self.db.get(spec.model, data_id)
        if obj is None or obj.is_delete:
            raise ValueError("Agent 不存在")

        payload = self.clean_payload(spec.model, data, user_id=user_id, is_update=True)
        if "is_primary" in payload:
            payload["is_primary"] = self._as_flag(payload.get("is_primary"))

        next_active = self._next_is_active(obj, payload)
        next_primary = self._as_flag(payload.get("is_primary", obj.is_primary))
        if next_primary and not next_active:
            raise ValueError("主 Agent 必须启用且状态正常")

        is_primary_now = self._as_flag(obj.is_primary) == 1 and self._object_is_active(obj)
        removes_only_primary = is_primary_now and (
            next_primary != 1 or not next_active
        )
        if removes_only_primary and not await self._has_active_primary(spec.model, exclude_ids=[obj.id]):
            raise ValueError(f"{spec.title} 至少需要一个启用的主 Agent")

        if next_active and next_primary != 1 and not await self._has_active_primary(spec.model, exclude_ids=[obj.id]):
            payload["is_primary"] = 1
            next_primary = 1

        for key, value in payload.items():
            setattr(obj, key, value)
        await self.db.flush()
        if next_primary == 1:
            await self._clear_other_primary(spec.model, obj.id)
            await self.db.flush()
        await self.db.refresh(obj)
        return self.serialize(obj)

    async def _validate_primary_agent_delete(self, slug: str, ids: list[int]) -> None:
        if not ids:
            return
        spec = self.get_spec(slug)
        rows = (
            await self.db.scalars(
                select(spec.model).where(spec.model.id.in_(ids), spec.model.is_delete == false())
            )
        ).all()
        deletes_primary = any(self._as_flag(row.is_primary) == 1 and self._object_is_active(row) for row in rows)
        if deletes_primary and not await self._has_active_primary(spec.model, exclude_ids=ids):
            raise ValueError(f"{spec.title} 至少需要一个启用的主 Agent")

    async def _has_active_primary(self, model: type[Any], exclude_ids: list[int] | None = None) -> bool:
        sql = select(model.id).where(
            model.is_delete == false(),
            model.enabled == 1,
            model.status == 1,
            model.is_primary == 1,
        )
        if exclude_ids:
            sql = sql.where(model.id.notin_(exclude_ids))
        return (await self.db.scalar(sql.limit(1))) is not None

    async def _clear_other_primary(self, model: type[Any], primary_id: int) -> None:
        await self.db.execute(
            update(model)
            .where(
                model.is_delete == false(),
                model.id != primary_id,
                model.is_primary == 1,
            )
            .values(is_primary=0)
        )

    @staticmethod
    def _as_flag(value: Any) -> int:
        return 1 if value in (1, True, "1", "true", "True", "yes", "on") else 0

    @classmethod
    def _payload_is_active(cls, payload: dict[str, Any]) -> bool:
        return cls._as_flag(payload.get("enabled", 1)) == 1 and int(payload.get("status", 1) or 0) == 1

    @classmethod
    def _next_is_active(cls, obj: Any, payload: dict[str, Any]) -> bool:
        enabled = payload.get("enabled", getattr(obj, "enabled", 1))
        status = payload.get("status", getattr(obj, "status", 1))
        return cls._as_flag(enabled) == 1 and int(status or 0) == 1

    @classmethod
    def _object_is_active(cls, obj: Any) -> bool:
        return cls._as_flag(getattr(obj, "enabled", 1)) == 1 and int(getattr(obj, "status", 1) or 0) == 1

    async def _enrich_model_deployments(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        provider_ids = {row.get("provider_id") for row in rows if row.get("provider_id")}
        if not provider_ids:
            return rows

        providers = (
            await self.db.scalars(
                select(agent_models.DealModelProvider).where(
                    agent_models.DealModelProvider.is_delete == false(),
                    agent_models.DealModelProvider.id.in_(provider_ids),
                )
            )
        ).all()
        provider_map = {provider.id: self.serialize(provider) for provider in providers}

        enriched_rows = []
        for row in rows:
            provider = provider_map.get(row.get("provider_id"))
            enriched_rows.append(
                {
                    **row,
                    "provider": provider,
                    "provider_code": (provider or {}).get("provider_code"),
                    "provider_name": (provider or {}).get("provider_name"),
                }
            )
        return enriched_rows

    async def _create_orchestration_binding(self, data: dict[str, Any], user_id: int | None = None) -> dict[str, Any]:
        payload = self.clean_payload(agent_models.DealAgentOrchestrationBinding, data, user_id=user_id)
        await self._validate_camp_profile(payload.get("camp"), payload.get("camp_profile_id"))
        if self._payload_is_active(payload):
            await self._disable_other_bindings(str(payload.get("camp")))
        obj = agent_models.DealAgentOrchestrationBinding(**payload)
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return await self._enrich_orchestration_binding(self.serialize(obj))

    async def _update_orchestration_binding(
        self,
        data_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        obj = await self.db.get(agent_models.DealAgentOrchestrationBinding, data_id)
        if obj is None or obj.is_delete:
            raise ValueError("阵营画像绑定不存在")
        payload = self.clean_payload(agent_models.DealAgentOrchestrationBinding, data, user_id=user_id, is_update=True)
        camp = str(payload.get("camp") or obj.camp)
        camp_profile_id = payload.get("camp_profile_id", obj.camp_profile_id)
        await self._validate_camp_profile(camp, camp_profile_id)
        for key, value in payload.items():
            setattr(obj, key, value)
        if self._next_is_active(obj, payload):
            await self._disable_other_bindings(camp, exclude_id=obj.id)
        await self.db.flush()
        await self.db.refresh(obj)
        return await self._enrich_orchestration_binding(self.serialize(obj))

    async def _validate_camp_profile(self, camp: Any, profile_id: Any) -> None:
        if camp not in {"vendor", "buyer"}:
            raise ValueError("阵营画像绑定仅支持 vendor/buyer")
        if not profile_id:
            raise ValueError("请选择已发布的阵营画像")
        profile = await self.db.get(agent_models.DealCampProfile, int(profile_id))
        if (
            profile is None
            or profile.is_delete
            or profile.camp != camp
            or profile.enabled != 1
            or profile.status != 1
        ):
            raise ValueError("阵营画像不存在或未发布")

    async def _disable_other_bindings(self, camp: str, exclude_id: int | None = None) -> None:
        sql = (
            update(agent_models.DealAgentOrchestrationBinding)
            .where(
                agent_models.DealAgentOrchestrationBinding.is_delete == false(),
                agent_models.DealAgentOrchestrationBinding.camp == camp,
                agent_models.DealAgentOrchestrationBinding.enabled == 1,
            )
            .values(enabled=0)
        )
        if exclude_id:
            sql = sql.where(agent_models.DealAgentOrchestrationBinding.id != exclude_id)
        await self.db.execute(sql)

    async def _enrich_orchestration_binding(self, row: dict[str, Any]) -> dict[str, Any]:
        profile = await self.db.get(agent_models.DealCampProfile, row.get("camp_profile_id"))
        return {
            **row,
            "camp_profile": self.serialize(profile) if profile and not profile.is_delete else None,
        }

    async def workflow_options(self) -> dict[str, Any]:
        runtime_profiles = await self._list(agent_models.DealAgentRuntimeProfile)
        providers = await self._list(agent_models.DealModelProvider)
        api_keys = await self._list(agent_models.DealModelApiKey)
        model_params = await self._list(agent_models.DealModelParamConfig)
        deployments = await self._list(agent_models.DealModelDeployment)
        prompts = await self._list(agent_models.DealPromptTemplate)
        schemas = await self._list(agent_models.DealOutputSchemaConfig)
        skill_dags = await self._list(agent_models.DealSkillDag)
        rag_profiles = await self._list(agent_models.DealRagProfile)
        mcp_policies = await self._list(agent_models.DealMcpPolicy)
        camp_profiles = await self._list(agent_models.DealCampProfile)
        role_profiles = await self._list(agent_models.DealRoleProfileSnapshot)
        orchestration_bindings = await self._list(agent_models.DealAgentOrchestrationBinding)

        profile_map = {item["id"]: item for item in runtime_profiles}
        provider_map = {item["id"]: item for item in providers}
        api_key_map = {item["id"]: item for item in api_keys}
        prompt_map = {item["id"]: item for item in prompts}
        schema_map = {item["id"]: item for item in schemas}
        dag_map = {item["id"]: item for item in skill_dags}
        rag_map = {item["id"]: item for item in rag_profiles}
        policy_map = {item["id"]: item for item in mcp_policies}
        param_map = {item["id"]: item for item in model_params}
        camp_profile_map = {item["id"]: item for item in camp_profiles}

        def enrich_deployment(deployment: dict[str, Any]) -> dict[str, Any]:
            provider = provider_map.get(deployment.get("provider_id"))
            api_key = api_key_map.get(deployment.get("api_key_id"))
            return {
                **deployment,
                "provider": provider,
                "provider_code": (provider or {}).get("provider_code"),
                "provider_name": (provider or {}).get("provider_name"),
                "api_key": api_key,
            }

        enriched_deployments = [enrich_deployment(item) for item in deployments]
        deployment_map = {item["id"]: item for item in enriched_deployments}

        def enrich_profile(profile: dict[str, Any] | None) -> dict[str, Any] | None:
            if not profile:
                return None
            model_param = param_map.get(profile.get("model_param_id"))
            deployment = deployment_map.get((model_param or {}).get("model_deployment_id"))
            return {
                **profile,
                "model_param": model_param,
                "model_deployment": deployment,
                "prompt_template": prompt_map.get(profile.get("prompt_template_id")),
                "output_schema": schema_map.get(profile.get("output_schema_id")),
                "skill_dag": dag_map.get(profile.get("skill_dag_id")),
                "rag_profile": rag_map.get(profile.get("rag_profile_id")),
                "mcp_policy": policy_map.get(profile.get("mcp_policy_id")),
            }

        enriched_profiles = [enrich_profile(item) for item in runtime_profiles]
        default_profile_by_camp: dict[str, dict[str, Any]] = {}
        for profile in enriched_profiles:
            if not profile or profile.get("enabled") != 1 or profile.get("status") != 1:
                continue
            camp = profile.get("agent_camp") or "shared"
            default_profile_by_camp.setdefault(camp, profile)

        def enrich_agent(agent: dict[str, Any], camp: str) -> dict[str, Any]:
            profile = profile_map.get(agent.get("runtime_profile_id"))
            source = "agent.runtime_profile_id" if profile else ""
            if not profile:
                profile = default_profile_by_camp.get(camp) or default_profile_by_camp.get("shared")
                source = "camp.default_runtime_profile" if profile else "agent.legacy_fields"
            enriched_profile = enrich_profile(profile)
            return {
                **agent,
                "effective_runtime_profile": enriched_profile,
                "effective_runtime_profile_source": source,
                "legacy_prompt_template": prompt_map.get(agent.get("prompt_template_id")),
                "legacy_output_schema": schema_map.get(agent.get("output_schema_id")),
                "legacy_model_param": param_map.get(agent.get("model_param_id")),
            }

        vendor_agents = [enrich_agent(item, "vendor") for item in await self._list(agent_models.DealVendorAdvisorAgent)]
        buyer_agents = [enrich_agent(item, "buyer") for item in await self._list(agent_models.DealBuyerOpponentAgent)]
        review_agents = [enrich_agent(item, "review") for item in await self._list(agent_models.DealReviewAgent)]

        enriched_bindings = [
            {
                **item,
                "camp_profile": camp_profile_map.get(item.get("camp_profile_id")),
                "role_profiles": [
                    role
                    for role in role_profiles
                    if role.get("profile_id") == item.get("camp_profile_id") and role.get("enabled") == 1
                ],
            }
            for item in orchestration_bindings
        ]

        orchestration_health = {
            "vendor": self._orchestration_health(vendor_agents, enriched_bindings, "vendor"),
            "buyer": self._orchestration_health(buyer_agents, enriched_bindings, "buyer"),
        }

        return {
            "vendorAgents": vendor_agents,
            "buyerAgents": buyer_agents,
            "reviewAgents": review_agents,
            "orchestrationHealth": orchestration_health,
            "runtimeProfiles": enriched_profiles,
            "modelProviders": providers,
            "modelApiKeys": api_keys,
            "modelParams": model_params,
            "modelDeployments": enriched_deployments,
            "prompts": prompts,
            "schemas": schemas,
            "skillDags": skill_dags,
            "ragProfiles": rag_profiles,
            "mcpPolicies": mcp_policies,
            "campProfiles": camp_profiles,
            "roleProfiles": role_profiles,
            "orchestrationBindings": enriched_bindings,
        }

    @classmethod
    def _primary_agent_health(cls, agents: list[dict[str, Any]]) -> dict[str, Any]:
        primary_agents = [
            item
            for item in agents
            if cls._as_flag(item.get("is_primary")) == 1
            and item.get("enabled") == 1
            and item.get("status") == 1
        ]
        primary_agent = primary_agents[0] if primary_agents else None
        return {
            "valid": len(primary_agents) == 1,
            "primaryAgent": primary_agent,
            "primaryCount": len(primary_agents),
        }

    @classmethod
    def _orchestration_health(
        cls,
        agents: list[dict[str, Any]],
        bindings: list[dict[str, Any]],
        camp: str,
    ) -> dict[str, Any]:
        primary = cls._primary_agent_health(agents)
        active_bindings = [
            item
            for item in bindings
            if item.get("camp") == camp and item.get("enabled") == 1 and item.get("status") == 1
        ]
        active_binding = active_bindings[0] if active_bindings else None
        profile_valid = bool(active_binding and active_binding.get("camp_profile"))
        return {
            **primary,
            "valid": bool(primary.get("valid")) and profile_valid,
            "profileValid": profile_valid,
            "activeProfileBinding": active_binding,
            "activeProfile": (active_binding or {}).get("camp_profile"),
            "profileBindingCount": len(active_bindings),
        }

    async def bind_agent_runtime_profile(
        self,
        agent_type: str,
        agent_id: int,
        runtime_profile_id: int | None,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        model_map = {
            "vendor": agent_models.DealVendorAdvisorAgent,
            "vendor-advisor": agent_models.DealVendorAdvisorAgent,
            "vendor-advisor-agents": agent_models.DealVendorAdvisorAgent,
            "buyer": agent_models.DealBuyerOpponentAgent,
            "buyer-opponent": agent_models.DealBuyerOpponentAgent,
            "buyer-opponent-agents": agent_models.DealBuyerOpponentAgent,
            "review": agent_models.DealReviewAgent,
            "review-agent": agent_models.DealReviewAgent,
            "review-agents": agent_models.DealReviewAgent,
        }
        model = model_map.get(agent_type)
        if model is None:
            raise ValueError(f"Unsupported agent_type: {agent_type}")

        if runtime_profile_id:
            profile = await self.db.get(agent_models.DealAgentRuntimeProfile, int(runtime_profile_id))
            if profile is None or profile.is_delete or profile.enabled != 1 or profile.status != 1:
                raise ValueError("运行配置档案不可用")

        agent = await self.db.get(model, agent_id)
        if agent is None or agent.is_delete:
            raise ValueError("Agent 不存在")
        agent.runtime_profile_id = runtime_profile_id
        if hasattr(agent, "modifier_id"):
            agent.modifier_id = user_id
        await self.db.flush()
        await self.db.refresh(agent)
        return self.serialize(agent)

    async def _list(self, model: type[Any]) -> list[dict[str, Any]]:
        rows = (
            await self.db.scalars(
                select(model)
                .where(model.is_delete == false())
                .order_by(model.sort.asc(), model.id.asc())
                .limit(500)
            )
        ).all()
        return [self.serialize(item) for item in rows]
