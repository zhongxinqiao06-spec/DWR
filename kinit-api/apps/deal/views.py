#!/usr/bin/python
# -*- coding: utf-8 -*-

from fastapi import APIRouter

from apps.deal.agent_config.views import app as agent_config_app
from apps.deal.agent_runtime.views import app as agent_runtime_app
from apps.deal.buyer_config.views import app as buyer_config_app
from apps.deal.data.views import app as data_app
from apps.deal.system.views import app as system_app
from apps.deal.vendor_config.views import app as vendor_config_app
from apps.deal.workbench.views import app as workbench_app

app = APIRouter()

app.include_router(system_app, prefix="/system", tags=["DealWarRoom-System"])
app.include_router(data_app, prefix="/data", tags=["DealWarRoom-Data"])
app.include_router(vendor_config_app, prefix="/vendor-config", tags=["DealWarRoom-VendorConfig"])
app.include_router(buyer_config_app, prefix="/buyer-config", tags=["DealWarRoom-BuyerConfig"])
app.include_router(agent_config_app, prefix="/agent-config", tags=["DealWarRoom-AgentConfig"])
app.include_router(agent_runtime_app, prefix="/agent-runtime", tags=["DealWarRoom-AgentRuntime"])
app.include_router(workbench_app, prefix="/workbench", tags=["DealWarRoom-Workbench"])
