#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Type

from fastapi import APIRouter, Body, Depends, Request

from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from core.dependencies import IdList
from utils.response import SuccessResponse

from .services import DealCrudService


def register_crud_routes(router: APIRouter, service_cls: Type[DealCrudService]) -> None:
    @router.get("/meta/resources", summary="Get module resource metadata")
    async def get_resources(auth: Auth = Depends(AllUserAuth())):
        return SuccessResponse(service_cls(auth.db).meta())

    @router.get("/{resource}", summary="List DealWarRoom module resource")
    async def list_resource(resource: str, request: Request, auth: Auth = Depends(AllUserAuth())):
        query = dict(request.query_params.multi_items())
        page = int(query.get("page") or 1)
        limit = int(query.get("limit") or 10)
        datas, count = await service_cls(auth.db).list_records(
            resource,
            page=page,
            limit=limit,
            keyword=query.get("keyword"),
            filters=query,
            order=query.get("v_order"),
            order_field=query.get("v_order_field"),
        )
        return SuccessResponse(datas, count=count)

    @router.post("/{resource}", summary="Create DealWarRoom module resource")
    async def create_resource(
        resource: str,
        data: dict = Body(default_factory=dict),
        auth: Auth = Depends(AllUserAuth()),
    ):
        user_id = auth.user.id
        return SuccessResponse(await service_cls(auth.db).create_record(resource, data, user_id))

    @router.delete("/{resource}", summary="Delete DealWarRoom module resources")
    async def delete_resource(resource: str, ids: IdList = Depends(), auth: Auth = Depends(AllUserAuth())):
        user_id = auth.user.id
        return SuccessResponse(await service_cls(auth.db).delete_records(resource, ids.ids, user_id))

    @router.put("/{resource}/{data_id}", summary="Update DealWarRoom module resource")
    async def update_resource(
        resource: str,
        data_id: int,
        data: dict = Body(default_factory=dict),
        auth: Auth = Depends(AllUserAuth()),
    ):
        user_id = auth.user.id
        return SuccessResponse(await service_cls(auth.db).update_record(resource, data_id, data, user_id))

    @router.get("/{resource}/{data_id}", summary="Get DealWarRoom module resource detail")
    async def get_resource(resource: str, data_id: int, auth: Auth = Depends(AllUserAuth())):
        return SuccessResponse(await service_cls(auth.db).get_record(resource, data_id))
