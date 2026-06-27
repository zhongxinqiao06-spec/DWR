#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_runtime.model_gateway.crypto import encrypt_secret, hash_secret, mask_secret, secret_prefix
from apps.deal.common.registry import AGENT_CONFIG_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService


class DealAgentConfigService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, AGENT_CONFIG_RESOURCE_SPECS)

    @classmethod
    def serialize(cls, obj: Any) -> dict[str, Any]:
        data = super().serialize(obj)
        if getattr(obj, "__tablename__", "") == "deal_model_api_key":
            data.pop("key_ciphertext", None)
            data["api_key_masked"] = mask_secret(data.get("key_prefix"))
        return data

    @classmethod
    def clean_payload(
        cls,
        model: type[Any],
        data: dict[str, Any],
        user_id: int | None = None,
        is_update: bool = False,
    ) -> dict[str, Any]:
        payload = super().clean_payload(model, data, user_id=user_id, is_update=is_update)
        if getattr(model, "__tablename__", "") == "deal_model_api_key":
            raw_key = data.get("api_key") or data.get("key")
            if raw_key:
                payload["key_prefix"] = secret_prefix(raw_key)
                payload["key_hash"] = hash_secret(raw_key)
                payload["key_ciphertext"] = encrypt_secret(raw_key)
        return payload
