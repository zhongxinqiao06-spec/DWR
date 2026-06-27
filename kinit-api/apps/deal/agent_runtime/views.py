#!/usr/bin/python
# -*- coding: utf-8 -*-

import json

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from sqlalchemy import false, select
from starlette import status
from starlette.responses import StreamingResponse

from apps.deal.agent_runtime import DealAgentRuntime
from apps.deal.agent_runtime.model_gateway.service import ModelGatewayError, ModelGatewayService
from apps.deal.common.services import DealCrudService
from apps.deal.workbench import models as workbench_models
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse

app = APIRouter()


@app.post("/runs", summary="Run DealWarRoom Agent runtime")
async def create_agent_run(data: dict = Body(default_factory=dict), auth: Auth = Depends(AllUserAuth())):
    project_id = data.get("project_id")
    scenario = data.get("scenario") or "vendor_assessment"
    if not project_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="project_id is required")
    user_id = auth.user.id
    result = await DealAgentRuntime(auth.db).run_scenario(int(project_id), scenario, data, user_id, False)
    return SuccessResponse(result)


@app.post("/runs/stream", summary="Stream DealWarRoom Agent runtime")
async def stream_agent_run(
    request: Request,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    project_id = data.get("project_id")
    scenario = data.get("scenario") or "vendor_assessment"
    if not project_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="project_id is required")
    redis = getattr(request.app.state, "redis", None)
    user_id = auth.user.id

    async def event_generator():
        runtime = DealAgentRuntime(auth.db, redis)
        async for event in runtime.stream_scenario(int(project_id), scenario, data, user_id, True):
            yield f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/model-deployments/{deployment_id}/chat-test", summary="Test model deployment chat connectivity")
async def test_model_deployment_chat(
    deployment_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    message = data.get("message") or "你好，请用一句话回复模型已连通。"
    api_key = data.get("api_key") or None
    try:
        content = await ModelGatewayService(auth.db).chat(
            [{"role": "user", "content": message}],
            model_deployment_id=deployment_id,
            context={"scenario": "chat_test", "force_non_stream": True},
            api_key_override=api_key,
        )
    except ModelGatewayError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"模型联通失败：{exc}") from exc
    return SuccessResponse({"status": "ok", "content": content})


@app.get("/runs/{run_id}/events", summary="Get Agent runtime events")
async def get_agent_run_events(run_id: int, auth: Auth = Depends(AllUserAuth())):
    rows = (
        await auth.db.scalars(
            select(workbench_models.DealAgentRunEvent)
            .where(
                workbench_models.DealAgentRunEvent.run_id == run_id,
                workbench_models.DealAgentRunEvent.is_delete == false(),
            )
            .order_by(workbench_models.DealAgentRunEvent.sequence.asc())
        )
    ).all()
    return SuccessResponse([DealCrudService.serialize(item) for item in rows])
