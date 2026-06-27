#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter

from apps.deal.common.views import register_crud_routes
from apps.deal.system.services import DealSystemService

app = APIRouter()

register_crud_routes(app, DealSystemService)
