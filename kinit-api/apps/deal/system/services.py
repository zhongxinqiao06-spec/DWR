#!/usr/bin/python
# -*- coding: utf-8 -*-

from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.common.registry import SYSTEM_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService


class DealSystemService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, SYSTEM_RESOURCE_SPECS)
