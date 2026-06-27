#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Body, Depends, HTTPException
from starlette import status

from apps.deal.agent_config.services import DealAgentConfigService
from apps.deal.common.views import register_crud_routes
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse

app = APIRouter()


@app.get("/workflow-options", summary="Get DealWarRoom workflow selectable Agent options")
async def get_workflow_options(auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealAgentConfigService(auth.db).workflow_options())


@app.post("/agents/{agent_type}/{agent_id}/runtime-profile", summary="Bind Agent runtime profile")
async def bind_agent_runtime_profile(
    agent_type: str,
    agent_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(
            await DealAgentConfigService(auth.db).bind_agent_runtime_profile(
                agent_type,
                agent_id,
                data.get("runtime_profile_id"),
                user_id,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


register_crud_routes(app, DealAgentConfigService)
