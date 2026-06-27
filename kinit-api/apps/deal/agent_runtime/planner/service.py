#!/usr/bin/python
# -*- coding: utf-8 -*-

from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.skills import SkillDagService


class RuntimePlanner:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dag_service = SkillDagService()

    async def plan(
        self,
        scenario: str,
        runtime_profile: agent_models.DealAgentRuntimeProfile | None = None,
    ) -> dict:
        if runtime_profile and runtime_profile.skill_dag_id:
            dag = await self.db.get(agent_models.DealSkillDag, runtime_profile.skill_dag_id)
            if dag and not dag.is_delete and dag.enabled == 1:
                return self.dag_service.validate(dag.graph_json)
        return self.dag_service.default_graph(scenario)
