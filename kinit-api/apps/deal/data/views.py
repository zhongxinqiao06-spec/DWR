#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Body, Depends

from apps.deal.common.views import register_crud_routes
from apps.deal.data.services import DealDataService
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from utils.response import SuccessResponse

app = APIRouter()


@app.post("/mining/search", summary="Search and collect buyer intelligence")
async def mining_search(data: dict = Body(default_factory=dict), auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await DealDataService(auth.db).mining_search(data, auth.user.id))


register_crud_routes(app, DealDataService)
