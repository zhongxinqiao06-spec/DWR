#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Depends

from apps.deal.agent_runtime.runtime.config_context import DealRuntimeConfigContextService
from apps.deal.common.views import register_crud_routes
from apps.deal.buyer_config.services import DealBuyerConfigService
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse

app = APIRouter()


@app.get("/runtime-context", summary="Preview buyer-side runtime config context")
async def get_buyer_runtime_context(auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealRuntimeConfigContextService(auth.db).build_buyer_context())


register_crud_routes(app, DealBuyerConfigService)
