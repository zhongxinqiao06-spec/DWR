#!/usr/bin/python
# -*- coding: utf-8 -*-

import datetime
import json
from decimal import Decimal
from typing import Any

from fastapi import HTTPException
from sqlalchemy import String, cast, false, func, inspect, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from .registry import DealResourceSpec


class DealCrudService:
    """Internal CRUD base reused by DealWarRoom module services."""

    def __init__(self, db: AsyncSession, specs: tuple[DealResourceSpec, ...]):
        self.db = db
        self.specs = specs
        self.resource_map = {item.slug: item for item in specs}

    def get_spec(self, slug: str) -> DealResourceSpec:
        spec = self.resource_map.get(slug)
        if spec is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到 DealWarRoom 资源")
        return spec

    @staticmethod
    def columns(model: type[Any]) -> dict[str, Any]:
        return {column.key: column for column in inspect(model).mapper.column_attrs}

    @classmethod
    def serialize(cls, obj: Any) -> dict[str, Any]:
        result = {}
        for key in cls.columns(type(obj)):
            value = getattr(obj, key)
            if isinstance(value, Decimal):
                value = float(value)
            elif isinstance(value, (datetime.datetime, datetime.date)):
                value = value.isoformat(sep=" ") if isinstance(value, datetime.datetime) else value.isoformat()
            result[key] = value
        return result

    @staticmethod
    def normalize_value(key: str, value: Any) -> Any:
        if value == "":
            return None
        if key.endswith("_json") and isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return {"raw": value}
        return value

    @classmethod
    def clean_payload(
        cls,
        model: type[Any],
        data: dict[str, Any],
        user_id: int | None = None,
        is_update: bool = False,
    ) -> dict[str, Any]:
        columns = cls.columns(model)
        blocked = {"id", "create_datetime", "update_datetime", "delete_datetime", "is_delete"}
        payload = {
            key: cls.normalize_value(key, value)
            for key, value in data.items()
            if key in columns and key not in blocked
        }
        if user_id:
            if not is_update and "creator_id" in columns and payload.get("creator_id") is None:
                payload["creator_id"] = user_id
            if "modifier_id" in columns:
                payload["modifier_id"] = user_id
        return payload

    async def list_records(
        self,
        slug: str,
        page: int = 1,
        limit: int = 10,
        keyword: str | None = None,
        filters: dict[str, Any] | None = None,
        order_field: str | None = None,
        order: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        spec = self.get_spec(slug)
        model = spec.model
        columns = self.columns(model)
        sql = select(model).where(model.is_delete == false())

        if keyword:
            likes = [
                cast(getattr(model, field), String).like(f"%{keyword}%")
                for field in spec.search_fields
                if field in columns
            ]
            if likes:
                sql = sql.where(or_(*likes))

        for key, value in (filters or {}).items():
            if key in {"page", "limit", "keyword", "v_order", "v_order_field"} or value in (None, ""):
                continue
            if key in columns:
                sql = sql.where(getattr(model, key) == self.normalize_value(key, value))

        count = (await self.db.execute(select(func.count()).select_from(sql.alias()))).scalar_one()

        if order_field in columns:
            order_column = getattr(model, order_field)
        else:
            order_column = getattr(model, "id")
        if order in {"desc", "descending"}:
            sql = sql.order_by(order_column.desc())
        else:
            sql = sql.order_by(order_column.desc() if order_field is None else order_column.asc())

        if limit:
            sql = sql.offset((page - 1) * limit).limit(limit)
        rows = (await self.db.scalars(sql)).all()
        return [self.serialize(item) for item in rows], count

    async def get_record(self, slug: str, data_id: int) -> dict[str, Any]:
        spec = self.get_spec(slug)
        obj = await self.db.get(spec.model, data_id)
        if obj is None or obj.is_delete:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到数据")
        return self.serialize(obj)

    async def create_record(self, slug: str, data: dict[str, Any], user_id: int | None = None) -> dict[str, Any]:
        spec = self.get_spec(slug)
        obj = spec.model(**self.clean_payload(spec.model, data, user_id=user_id))
        self.db.add(obj)
        await self.db.flush()
        await self.db.commit()
        await self.db.refresh(obj)
        return self.serialize(obj)

    async def update_record(
        self,
        slug: str,
        data_id: int,
        data: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        spec = self.get_spec(slug)
        obj = await self.db.get(spec.model, data_id)
        if obj is None or obj.is_delete:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到数据")
        payload = self.clean_payload(spec.model, data, user_id=user_id, is_update=True)
        for key, value in payload.items():
            setattr(obj, key, value)
        await self.db.flush()
        await self.db.commit()
        await self.db.refresh(obj)
        return self.serialize(obj)

    async def delete_records(self, slug: str, ids: list[int], user_id: int | None = None) -> dict[str, Any]:
        spec = self.get_spec(slug)
        rows = (await self.db.scalars(select(spec.model).where(spec.model.id.in_(ids)))).all()
        now = datetime.datetime.now()
        for obj in rows:
            obj.is_delete = True
            obj.delete_datetime = now
            if hasattr(obj, "modifier_id"):
                obj.modifier_id = user_id
        await self.db.flush()
        await self.db.commit()
        return {"deleted": len(rows), "ids": ids}

    def meta(self) -> list[dict[str, Any]]:
        return [
            {
                "slug": item.slug,
                "title": item.title,
                "module": item.module,
                "table": item.model.__tablename__,
                "searchFields": list(item.search_fields),
                "description": item.description,
            }
            for item in self.specs
        ]
