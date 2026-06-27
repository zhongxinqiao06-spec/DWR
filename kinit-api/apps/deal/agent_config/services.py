#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any

from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.model_gateway.crypto import encrypt_secret, hash_secret, mask_secret, secret_prefix
from apps.deal.common.registry import AGENT_CONFIG_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService


class DealAgentConfigService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, AGENT_CONFIG_RESOURCE_SPECS)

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

        profile_map = {item["id"]: item for item in runtime_profiles}
        prompt_map = {item["id"]: item for item in prompts}
        schema_map = {item["id"]: item for item in schemas}
        dag_map = {item["id"]: item for item in skill_dags}
        rag_map = {item["id"]: item for item in rag_profiles}
        policy_map = {item["id"]: item for item in mcp_policies}
        param_map = {item["id"]: item for item in model_params}
        deployment_map = {item["id"]: item for item in deployments}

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

        return {
            "vendorAgents": vendor_agents,
            "buyerAgents": buyer_agents,
            "reviewAgents": review_agents,
            "runtimeProfiles": enriched_profiles,
            "modelProviders": providers,
            "modelApiKeys": api_keys,
            "modelParams": model_params,
            "modelDeployments": deployments,
            "prompts": prompts,
            "schemas": schemas,
            "skillDags": skill_dags,
            "ragProfiles": rag_profiles,
            "mcpPolicies": mcp_policies,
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
                raise ValueError("Runtime Profile 不可用")

        agent = await self.db.get(model, agent_id)
        if agent is None or agent.is_delete:
            raise ValueError("Agent 不存在")
        agent.runtime_profile_id = runtime_profile_id
        if hasattr(agent, "modifier_id"):
            agent.modifier_id = user_id
        await self.db.flush()
        await self.db.commit()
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
