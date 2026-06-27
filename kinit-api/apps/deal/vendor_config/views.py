#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Body, Depends

from apps.deal.common.views import register_crud_routes
from apps.deal.vendor_config.services import DealVendorConfigService
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from core.dependencies import IdList
from utils.response import SuccessResponse

app = APIRouter()


@app.get("/runtime-context", summary="Preview vendor-side profile runtime context")
async def get_vendor_runtime_context(auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealVendorConfigService(auth.db).runtime_context())


@app.get("/profiles/{profile_id}/data-scopes", summary="List vendor profile data scopes")
async def list_vendor_profile_data_scopes(profile_id: int, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealVendorConfigService(auth.db).data_scopes(profile_id))


@app.post("/profiles/{profile_id}/data-scopes", summary="Add vendor profile data scope")
async def add_vendor_profile_data_scope(
    profile_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealVendorConfigService(auth.db).add_data_scope(profile_id, data, user_id))


@app.delete("/profiles/{profile_id}/data-scopes", summary="Delete vendor profile data scopes")
async def delete_vendor_profile_data_scopes(
    profile_id: int,
    ids: IdList = Depends(),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealVendorConfigService(auth.db).delete_data_scopes(profile_id, ids.ids, user_id))


@app.post("/profiles/{profile_id}/generate", summary="Generate vendor camp and role profiles")
async def generate_vendor_profile(
    profile_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealVendorConfigService(auth.db).generate_profile(profile_id, data, user_id))


@app.get("/profiles/{profile_id}/roles", summary="List vendor role profile snapshots")
async def list_vendor_profile_roles(profile_id: int, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealVendorConfigService(auth.db).roles(profile_id))


@app.put("/profiles/{profile_id}/roles/{role_id}", summary="Update vendor role profile snapshot")
async def update_vendor_profile_role(
    profile_id: int,
    role_id: int,
    data: dict = Body(default_factory=dict),
    auth: Auth = Depends(AllUserAuth()),
):
    user_id = auth.user.id
    return SuccessResponse(await DealVendorConfigService(auth.db).update_role(profile_id, role_id, data, user_id))


@app.get("/profiles/{profile_id}/generation-runs", summary="List vendor profile generation runs")
async def list_vendor_profile_generation_runs(profile_id: int, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealVendorConfigService(auth.db).generation_runs(profile_id))


register_crud_routes(app, DealVendorConfigService)
