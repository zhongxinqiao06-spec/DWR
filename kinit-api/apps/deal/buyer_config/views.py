#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter

from apps.deal.common.views import register_crud_routes
from apps.deal.buyer_config.services import DealBuyerConfigService

app = APIRouter()

register_crud_routes(app, DealBuyerConfigService)
