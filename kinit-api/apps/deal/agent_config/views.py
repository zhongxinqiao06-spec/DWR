#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Depends

from apps.deal.agent_config.services import DealAgentConfigService
from apps.deal.common.views import register_crud_routes
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse

app = APIRouter()


@app.get("/workflow-options", summary="Get DealWarRoom workflow selectable Agent options")
async def get_workflow_options(auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealAgentConfigService(auth.db).workflow_options())


register_crud_routes(app, DealAgentConfigService)
