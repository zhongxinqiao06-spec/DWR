#!/usr/bin/python
# -*- coding: utf-8 -*-

from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.common.registry import VENDOR_CONFIG_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService


class DealVendorConfigService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, VENDOR_CONFIG_RESOURCE_SPECS)
