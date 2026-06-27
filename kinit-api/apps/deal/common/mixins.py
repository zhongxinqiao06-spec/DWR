#!/usr/bin/python
# -*- coding: utf-8 -*-

from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column


class DealStatusMixin:
    """Shared operational fields used by DealWarRoom business tables."""

    status: Mapped[int] = mapped_column(Integer, default=1, comment="状态")
    sort: Mapped[int] = mapped_column(Integer, default=0, comment="排序")
    creator_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="创建人")
    modifier_id: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="更新人")

