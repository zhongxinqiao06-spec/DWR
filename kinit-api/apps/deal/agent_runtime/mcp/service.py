#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any

import httpx
from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.rag import RagService
from apps.deal.data import models as data_models
from apps.deal.vendor_config import models as vendor_models
from apps.deal.workbench import models as workbench_models


RISK_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


class McpPermissionError(PermissionError):
    pass


class McpToolService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def dispatch(
        self,
        tool_code: str,
        arguments: dict[str, Any] | None = None,
        policy_id: int | None = None,
        run_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        arguments = arguments or {}
        run_context = run_context or {}
        tool = await self._get_tool(tool_code)
        await self._ensure_allowed(tool, policy_id)
        if tool.tool_type == "builtin" or tool_code in self._builtin_tools():
            return await self._dispatch_builtin(tool_code, arguments, run_context)
        return await self._dispatch_external(tool, arguments)

    async def _get_tool(self, tool_code: str) -> agent_models.DealMcpTool:
        tool = await self.db.scalar(
            select(agent_models.DealMcpTool).where(
                agent_models.DealMcpTool.tool_code == tool_code,
                agent_models.DealMcpTool.is_delete == false(),
            )
        )
        if tool is None or tool.enabled != 1:
            raise McpPermissionError(f"MCP 工具不可用: {tool_code}")
        return tool

    async def _ensure_allowed(self, tool: agent_models.DealMcpTool, policy_id: int | None) -> None:
        if not policy_id:
            return
        policy = await self.db.get(agent_models.DealMcpPolicy, policy_id)
        if policy is None or policy.is_delete or policy.enabled != 1:
            raise McpPermissionError("MCP 权限策略不可用")
        allowed = self._as_list(policy.allowed_tool_codes_json)
        denied = self._as_list(policy.denied_tool_codes_json)
        if allowed and tool.tool_code not in allowed:
            raise McpPermissionError(f"MCP 工具未被授权: {tool.tool_code}")
        if tool.tool_code in denied:
            raise McpPermissionError(f"MCP 工具被策略拒绝: {tool.tool_code}")
        if RISK_ORDER.get(tool.risk_level, 1) > RISK_ORDER.get(policy.max_risk_level, 2):
            raise McpPermissionError(f"MCP 工具风险等级超限: {tool.tool_code}")

    async def _dispatch_builtin(
        self,
        tool_code: str,
        arguments: dict[str, Any],
        run_context: dict[str, Any],
    ) -> dict[str, Any]:
        if tool_code == "project_summary":
            return await self._project_summary(arguments, run_context)
        if tool_code == "history_project_search":
            return await self._history_project_search(arguments, run_context)
        if tool_code == "cost_pricing_calc":
            return await self._cost_pricing_calc(arguments, run_context)
        if tool_code == "legal_redline_check":
            return await self._legal_redline_check(arguments, run_context)
        if tool_code == "sales_concession_match":
            return await self._sales_concession_match(arguments, run_context)
        if tool_code == "rag_search":
            return await RagService(self.db).search(
                arguments.get("query") or run_context.get("query") or "",
                profile_id=run_context.get("rag_profile_id"),
                project_id=run_context.get("project_id"),
                run_id=run_context.get("run_id"),
                run_code=run_context.get("run_code"),
            )
        return {"tool_code": tool_code, "result": "未实现的内置工具"}

    async def _dispatch_external(self, tool: agent_models.DealMcpTool, arguments: dict[str, Any]) -> dict[str, Any]:
        server = await self.db.get(agent_models.DealMcpServer, tool.server_id)
        if server is None or server.is_delete or server.enabled != 1:
            raise McpPermissionError("MCP Server 不可用")
        if server.transport == "http" and server.endpoint:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(server.endpoint, json={"tool": tool.tool_code, "arguments": arguments})
            response.raise_for_status()
            return response.json()
        return {"tool_code": tool.tool_code, "status": "registered", "message": "stdio MCP dispatch will be enabled in a later bridge"}

    async def _project_summary(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        project_id = arguments.get("project_id") or run_context.get("project_id")
        project = await self.db.get(workbench_models.DealOpportunityProject, project_id) if project_id else None
        if not project:
            return {"summary": "未选择项目"}
        return {
            "project_id": project.id,
            "project_name": project.project_name,
            "customer_name": project.customer_name,
            "expected_amount": float(project.expected_amount) if project.expected_amount is not None else None,
            "expected_cycle_days": project.expected_cycle_days,
            "summary": project.summary,
        }

    async def _history_project_search(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        keyword = arguments.get("keyword") or run_context.get("query") or ""
        rows = (
            await self.db.scalars(
                select(data_models.DealHistoryProject)
                .where(
                    data_models.DealHistoryProject.is_delete == false(),
                    data_models.DealHistoryProject.project_name.like(f"%{keyword}%") if keyword else True,
                )
                .order_by(data_models.DealHistoryProject.id.desc())
                .limit(5)
            )
        ).all()
        return {"items": [{"id": row.id, "project_name": row.project_name, "result": row.result, "review_summary": row.review_summary} for row in rows]}

    async def _cost_pricing_calc(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        person_days = float(arguments.get("person_days") or 120)
        model = await self.db.scalar(
            select(vendor_models.DealCostPricingModel)
            .where(vendor_models.DealCostPricingModel.is_delete == false(), vendor_models.DealCostPricingModel.enabled == 1)
            .order_by(vendor_models.DealCostPricingModel.id.asc())
            .limit(1)
        )
        person_day_cost = float(model.person_day_cost) if model and model.person_day_cost is not None else 3000
        risk_factor = float(model.risk_factor) if model and model.risk_factor is not None else 1.2
        min_margin_rate = float(model.min_margin_rate) if model and model.min_margin_rate is not None else 0.25
        cost = person_days * person_day_cost * risk_factor
        quote_floor = round(cost / max(0.01, 1 - min_margin_rate), 2)
        return {"person_days": person_days, "cost": round(cost, 2), "quote_floor": quote_floor, "min_margin_rate": min_margin_rate}

    async def _legal_redline_check(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        rows = (
            await self.db.scalars(
                select(vendor_models.DealLegalRedline)
                .where(vendor_models.DealLegalRedline.is_delete == false())
                .order_by(vendor_models.DealLegalRedline.id.asc())
                .limit(10)
            )
        ).all()
        return {"redlines": [{"id": row.id, "name": row.redline_name, "type": row.redline_type, "severity": row.severity} for row in rows]}

    async def _sales_concession_match(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        rows = (
            await self.db.scalars(
                select(vendor_models.DealSalesConcessionStrategy)
                .where(vendor_models.DealSalesConcessionStrategy.is_delete == false())
                .order_by(vendor_models.DealSalesConcessionStrategy.id.asc())
                .limit(10)
            )
        ).all()
        return {
            "strategies": [
                {
                    "id": row.id,
                    "strategy_name": row.strategy_name,
                    "scenario": row.scenario,
                    "concession_type": row.concession_type,
                    "approval_level": row.approval_level,
                }
                for row in rows
            ]
        }

    @staticmethod
    def _as_list(value: Any) -> list[str]:
        if not value:
            return []
        if isinstance(value, dict):
            value = value.get("tools") or value.get("allowed") or value.get("denied") or []
        return [str(item) for item in value]

    @staticmethod
    def _builtin_tools() -> set[str]:
        return {
            "project_summary",
            "history_project_search",
            "cost_pricing_calc",
            "legal_redline_check",
            "sales_concession_match",
            "rag_search",
        }
