#!/usr/bin/python
# -*- coding: utf-8 -*-

from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_runtime.runtime.config_context import DealRuntimeConfigContextService
from apps.deal.common.profile_center import DealCampProfileService
from apps.deal.common.registry import BUYER_CONFIG_RESOURCE_SPECS


class DealBuyerConfigService(DealCampProfileService):
    camp = "buyer"

    def __init__(self, db: AsyncSession):
        super().__init__(db, BUYER_CONFIG_RESOURCE_SPECS, camp=self.camp)

    async def runtime_context(self) -> dict:
        return await DealRuntimeConfigContextService(self.db).build_for_scenario("pressure_test")
