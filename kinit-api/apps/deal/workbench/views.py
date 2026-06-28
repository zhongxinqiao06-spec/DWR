#!/usr/bin/python
# -*- coding: utf-8 -*-

import json

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from starlette import status
from starlette.responses import StreamingResponse

from apps.deal.agent_runtime import DealAgentRuntime
from apps.deal.common.views import register_crud_routes
from apps.deal.workbench.services import DealWorkbenchService
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse

app = APIRouter()


@app.get("/projects/{project_id}/summary", summary="Get workbench project summary")
async def get_project_summary(project_id: int, auth: Auth = Depends(AllUserAuth())):
    try:
        return SuccessResponse(await DealWorkbenchService(auth.db).summary(project_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/vendor-assessment/run", summary="Run vendor assessment")
async def run_vendor_assessment(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).run_vendor_assessment(project_id, data, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/pressure-tests/run", summary="Run buyer pressure test")
async def run_pressure_test(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).run_pressure_test(project_id, data, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/script-library/generate", summary="Generate vendor script library")
async def generate_script_library(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).generate_script_library(project_id, data, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/interventions", summary="Create user intervention")
async def create_intervention(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealWorkbenchService(auth.db).create_intervention(project_id, data, user_id))


@app.post("/projects/{project_id}/rounds", summary="Create confrontation round")
async def create_round(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealWorkbenchService(auth.db).create_round(project_id, data, user_id))


@app.post("/projects/{project_id}/decision-reports/generate", summary="Generate decision report")
async def generate_decision_report(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).generate_decision_report(project_id, data, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.get("/projects/{project_id}/archives", summary="List workbench archives")
async def list_archives(project_id: int, auth: Auth = Depends(AllUserAuth())):
    try:
        return SuccessResponse(await DealWorkbenchService(auth.db).list_archives(project_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/archives", summary="Save workbench archive")
async def save_archive(
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).save_archive(project_id, data, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/archives/{archive_id}/load", summary="Load workbench archive")
async def load_archive(
    project_id: int,
    archive_id: int,
    auth: Auth = Depends(AllUserAuth()),
):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).load_archive(project_id, archive_id, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/projects/{project_id}/reset", summary="Reset workbench negotiation")
async def reset_negotiation(project_id: int, auth: Auth = Depends(AllUserAuth())):
    try:
        user_id = auth.user.id
        return SuccessResponse(await DealWorkbenchService(auth.db).reset_negotiation(project_id, user_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


async def _stream_project_runtime(
    request: Request,
    auth: Auth,
    project_id: int,
    scenario: str,
    data: dict,
) -> StreamingResponse:
    redis = getattr(request.app.state, "redis", None)
    user_id = auth.user.id

    async def event_generator():
        runtime = DealAgentRuntime(auth.db, redis)
        async for event in runtime.stream_scenario(project_id, scenario, data, user_id, True):
            yield f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/projects/{project_id}/vendor-assessment/stream", summary="Stream vendor assessment")
async def stream_vendor_assessment(
    request: Request,
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    return await _stream_project_runtime(request, auth, project_id, "vendor_assessment", data)


@app.post("/projects/{project_id}/pressure-tests/stream", summary="Stream buyer pressure test")
async def stream_pressure_test(
    request: Request,
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    return await _stream_project_runtime(request, auth, project_id, "pressure_test", data)


@app.post("/projects/{project_id}/decision-reports/stream", summary="Stream decision report")
async def stream_decision_report(
    request: Request,
    project_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    return await _stream_project_runtime(request, auth, project_id, "decision_report", data)


register_crud_routes(app, DealWorkbenchService)
