#!/usr/bin/python
# -*- coding: utf-8 -*-

from db.db_base import BaseModel
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from apps.deal.common.mixins import DealStatusMixin


class DealRoutePermission(DealStatusMixin, BaseModel):
    __tablename__ = "deal_route_permission"
    __table_args__ = {"comment": "DealWarRoom menu route permission"}

    menu_level_1: Mapped[str] = mapped_column(String(64))
    menu_level_2: Mapped[str] = mapped_column(String(64))
    route_path: Mapped[str] = mapped_column(String(160), index=True)
    permission_code: Mapped[str] = mapped_column(String(120), unique=True)
    stage: Mapped[str] = mapped_column(String(16), default="P0")
    component_path: Mapped[str | None] = mapped_column(String(200), nullable=True)
