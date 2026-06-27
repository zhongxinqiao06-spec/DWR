#!/usr/bin/python
# -*- coding: utf-8 -*-

import json
import os
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any

import httpx
from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.model_gateway.crypto import decrypt_secret


class ModelGatewayError(RuntimeError):
    pass


class ModelGatewayService:
    """Lightweight model gateway for OpenAI-compatible, Ollama and mock providers."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def chat(
        self,
        messages: list[dict[str, str]],
        model_param_id: int | None = None,
        model_deployment_id: int | None = None,
        context: dict[str, Any] | None = None,
        api_key_override: str | None = None,
    ) -> str:
        chunks: list[str] = []
        async for token in self.chat_stream(
            messages,
            model_param_id=model_param_id,
            model_deployment_id=model_deployment_id,
            context=context,
            api_key_override=api_key_override,
        ):
            chunks.append(token)
        return "".join(chunks)

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        model_param_id: int | None = None,
        model_deployment_id: int | None = None,
        context: dict[str, Any] | None = None,
        api_key_override: str | None = None,
    ) -> AsyncGenerator[str, None]:
        model_param, deployment, provider, api_key = await self._resolve(model_param_id, model_deployment_id)
        if api_key_override:
            api_key = api_key_override
        if deployment is None or provider is None:
            raise ModelGatewayError("未配置可用默认模型，请先配置 deepseek-v4-pro 或指定模型部署")

        if provider.enabled != 1 or deployment is None or deployment.status != 1:
            raise ModelGatewayError("模型供应商或部署未启用")

        if provider.provider_type == "ollama":
            async for token in self._ollama_stream(provider, deployment, messages, model_param):
                yield token
            return

        async for token in self._openai_compatible_stream(
            provider,
            deployment,
            api_key,
            messages,
            model_param,
            context or {},
        ):
            yield token

    async def health_check(self, provider_id: int) -> dict[str, Any]:
        provider = await self.db.get(agent_models.DealModelProvider, provider_id)
        if provider is None or provider.is_delete:
            raise ModelGatewayError("模型供应商不存在")
        if provider.provider_type == "mock":
            provider.health_status = "ok"
            provider.last_health_at = datetime.now()
            await self.db.commit()
            return {"status": "ok", "provider": provider.provider_code}

        url = (provider.base_url or "").rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(url)
            provider.health_status = "ok" if response.status_code < 500 else "degraded"
        except Exception as exc:  # noqa: BLE001
            provider.health_status = "error"
            await self.db.commit()
            return {"status": "error", "message": str(exc)}
        provider.last_health_at = datetime.now()
        await self.db.commit()
        return {"status": provider.health_status, "provider": provider.provider_code}

    async def _resolve(
        self,
        model_param_id: int | None,
        model_deployment_id: int | None,
    ) -> tuple[
        agent_models.DealModelParamConfig | None,
        agent_models.DealModelDeployment | None,
        agent_models.DealModelProvider | None,
        str | None,
    ]:
        model_param = await self.db.get(agent_models.DealModelParamConfig, model_param_id) if model_param_id else None
        deployment_id = model_deployment_id or getattr(model_param, "model_deployment_id", None)
        deployment = await self.db.get(agent_models.DealModelDeployment, deployment_id) if deployment_id else None

        if deployment is None:
            deployment = await self.db.scalar(
                select(agent_models.DealModelDeployment).where(
                    agent_models.DealModelDeployment.is_delete == false(),
                    agent_models.DealModelDeployment.status == 1,
                    agent_models.DealModelDeployment.model_code == "deepseek-v4-pro",
                )
                .order_by(agent_models.DealModelDeployment.id.asc())
                .limit(1)
            )

        provider = await self.db.get(agent_models.DealModelProvider, deployment.provider_id) if deployment else None
        api_key = None
        if deployment and deployment.api_key_id:
            key_row = await self.db.get(agent_models.DealModelApiKey, deployment.api_key_id)
            if key_row and not key_row.is_delete and key_row.status == 1:
                api_key = os.getenv(key_row.env_var_name) if key_row.env_var_name else decrypt_secret(key_row.key_ciphertext)
                key_row.last_used_at = datetime.now()
        return model_param, deployment, provider, api_key

    async def _openai_compatible_stream(
        self,
        provider: agent_models.DealModelProvider,
        deployment: agent_models.DealModelDeployment,
        api_key: str | None,
        messages: list[dict[str, str]],
        model_param: agent_models.DealModelParamConfig | None,
        context: dict[str, Any] | None = None,
    ) -> AsyncGenerator[str, None]:
        base_url = (provider.base_url or "").rstrip("/")
        if base_url.endswith("/chat/completions"):
            url = base_url
        elif base_url.endswith(("/v1", "/v4")):
            url = f"{base_url}/chat/completions"
        else:
            url = f"{base_url}/v1/chat/completions"

        headers = {"Content-Type": "application/json"}
        if isinstance(provider.headers_json, dict):
            headers.update({str(k): str(v) for k, v in provider.headers_json.items()})
        if api_key:
            if provider.auth_type == "api_key_header":
                headers.setdefault("X-API-Key", api_key)
            else:
                headers.setdefault("Authorization", f"Bearer {api_key}")

        use_stream = bool(deployment.supports_stream) and not (context or {}).get("force_non_stream")
        payload = {
            "model": deployment.model_name,
            "messages": messages,
            "temperature": float(model_param.temperature) if model_param and model_param.temperature is not None else 0.3,
            "max_tokens": model_param.max_tokens if model_param and model_param.max_tokens else 2000,
            "stream": use_stream,
        }
        timeout = model_param.timeout_seconds if model_param and model_param.timeout_seconds else 60

        async with httpx.AsyncClient(timeout=timeout) as client:
            if use_stream:
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        token = self._token_from_openai_chunk(data)
                        if token:
                            yield token
            else:
                response = await client.post(url, headers=headers, json={**payload, "stream": False})
                response.raise_for_status()
                data = response.json()
                yield data.get("choices", [{}])[0].get("message", {}).get("content", "")

    async def _ollama_stream(
        self,
        provider: agent_models.DealModelProvider,
        deployment: agent_models.DealModelDeployment,
        messages: list[dict[str, str]],
        model_param: agent_models.DealModelParamConfig | None,
    ) -> AsyncGenerator[str, None]:
        base_url = (provider.base_url or "http://127.0.0.1:11434").rstrip("/")
        url = f"{base_url}/chat" if base_url.endswith("/api") else f"{base_url}/api/chat"
        payload = {
            "model": deployment.model_name,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": float(model_param.temperature) if model_param and model_param.temperature is not None else 0.3,
                "num_predict": model_param.max_tokens if model_param and model_param.max_tokens else 2000,
            },
        }
        timeout = model_param.timeout_seconds if model_param and model_param.timeout_seconds else 60
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    content = data.get("message", {}).get("content")
                    if content:
                        yield content
                    if data.get("done"):
                        break

    @staticmethod
    def _token_from_openai_chunk(data: str) -> str:
        try:
            payload = json.loads(data)
        except json.JSONDecodeError:
            return ""
        choice = (payload.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}
        return delta.get("content") or choice.get("message", {}).get("content") or ""

    @staticmethod
    def _mock_stream(context: dict[str, Any], messages: list[dict[str, str]]) -> list[str]:
        scenario = context.get("scenario", "general")
        project = context.get("project") or {}
        project_name = project.get("project_name") or "当前项目"
        if scenario == "pressure_test":
            text = f"{project_name} 甲方压力测试：重点模拟压价、压周期、扩范围、卡验收、压付款和质疑报价。"
        elif scenario == "decision_report":
            text = f"{project_name} 决策复盘：建议有条件接单，所有让步都绑定范围、付款和验收交换条件。"
        elif scenario == "chat_test":
            user_message = (messages or [{}])[-1].get("content") or ""
            text = f"模型已连通。收到测试消息：{user_message[:80]}"
        else:
            text = f"{project_name} 乙方初评：技术可承接，交付需冻结范围，财务需守住毛利，法务需守住付款和验收红线。"
        return [text[i : i + 16] for i in range(0, len(text), 16)]
