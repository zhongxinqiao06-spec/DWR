#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Body, Depends

from apps.deal.buyer_config.services import DealBuyerConfigService
from apps.deal.common.views import register_crud_routes
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from core.dependencies import IdList
from utils.response import SuccessResponse

app = APIRouter()


@app.get("/runtime-context", summary="Preview buyer-side profile runtime context")
async def get_buyer_runtime_context(auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealBuyerConfigService(auth.db).runtime_context())


@app.get("/profiles/{profile_id}/data-scopes", summary="List buyer profile data scopes")
async def list_buyer_profile_data_scopes(profile_id: int, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealBuyerConfigService(auth.db).data_scopes(profile_id))


@app.post("/profiles/{profile_id}/data-scopes", summary="Add buyer profile data scope")
async def add_buyer_profile_data_scope(
    profile_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealBuyerConfigService(auth.db).add_data_scope(profile_id, data, user_id))


@app.delete("/profiles/{profile_id}/data-scopes", summary="Delete buyer profile data scopes")
async def delete_buyer_profile_data_scopes(
    profile_id: int,
    ids: IdList = Depends(),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealBuyerConfigService(auth.db).delete_data_scopes(profile_id, ids.ids, user_id))


@app.post("/profiles/{profile_id}/generate", summary="Generate buyer camp and role profiles")
async def generate_buyer_profile(
    profile_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealBuyerConfigService(auth.db).generate_profile(profile_id, data, user_id))


@app.get("/profiles/{profile_id}/roles", summary="List buyer role profile snapshots")
async def list_buyer_profile_roles(profile_id: int, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealBuyerConfigService(auth.db).roles(profile_id))


@app.put("/profiles/{profile_id}/roles/{role_id}", summary="Update buyer role profile snapshot")
async def update_buyer_profile_role(
    profile_id: int,
    role_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealBuyerConfigService(auth.db).update_role(profile_id, role_id, data, user_id))


@app.get("/profiles/{profile_id}/generation-runs", summary="List buyer profile generation runs")
async def list_buyer_profile_generation_runs(profile_id: int, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealBuyerConfigService(auth.db).generation_runs(profile_id))


register_crud_routes(app, DealBuyerConfigService)
