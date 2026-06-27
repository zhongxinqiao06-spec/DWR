#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter

from apps.deal.agent_config.services import DealAgentConfigService
from apps.deal.common.views import register_crud_routes

app = APIRouter()

register_crud_routes(app, DealAgentConfigService)
