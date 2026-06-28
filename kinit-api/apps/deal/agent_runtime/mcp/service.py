#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any

import httpx
from sqlalchemy import false, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.rag import RagService
from apps.deal.data import models as data_models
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
                collection_ids=run_context.get("collection_ids"),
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
                    or_(
                        data_models.DealHistoryProject.project_name.like(f"%{keyword}%"),
                        data_models.DealHistoryProject.buyer_name.like(f"%{keyword}%"),
                        data_models.DealHistoryProject.tender_title.like(f"%{keyword}%"),
                        data_models.DealHistoryProject.winning_vendor.like(f"%{keyword}%"),
                        data_models.DealHistoryProject.review_summary.like(f"%{keyword}%"),
                    )
                    if keyword
                    else True,
                )
                .order_by(data_models.DealHistoryProject.id.desc())
                .limit(5)
            )
        ).all()
        return {
            "items": [
                {
                    "id": row.id,
                    "buyer_name": row.buyer_name,
                    "project_name": row.project_name,
                    "tender_title": row.tender_title,
                    "procurement_method": row.procurement_method,
                    "winning_vendor": row.winning_vendor,
                    "winning_amount": float(row.winning_amount) if row.winning_amount is not None else None,
                    "result": row.result,
                    "review_summary": row.review_summary,
                }
                for row in rows
            ]
        }

    async def _cost_pricing_calc(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        person_days = float(arguments.get("person_days") or 120)
        context = self._profile_context(run_context)
        person_day_cost = float(arguments.get("person_day_cost") or 3000)
        risk_factor = float(arguments.get("risk_factor") or 1.2)
        min_margin_rate = float(arguments.get("min_margin_rate") or 0.25)
        cost = person_days * person_day_cost * risk_factor
        quote_floor = round(cost / max(0.01, 1 - min_margin_rate), 2)
        return {
            "person_days": person_days,
            "cost": round(cost, 2),
            "quote_floor": quote_floor,
            "min_margin_rate": min_margin_rate,
            "source": "camp_profile_data_scope",
            "profile_context": context,
        }

    async def _legal_redline_check(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        text = str(arguments.get("text") or run_context.get("query") or "")
        evidence = self._data_scope_evidence(run_context, ["法务", "合同", "责任", "付款", "验收", "范围"])
        redlines = []
        if any(keyword in text for keyword in ["无限责任", "源码", "尾款", "免费扩展", "验收后付款"]):
            redlines.append({"name": "疑似高风险条款", "severity": "review", "source": "input_text"})
        return {"redlines": redlines, "evidence": evidence, "profile_context": self._profile_context(run_context)}

    async def _sales_concession_match(self, arguments: dict[str, Any], run_context: dict[str, Any]) -> dict[str, Any]:
        evidence = self._data_scope_evidence(run_context, ["让步", "报价", "付款", "周期", "范围", "验收"])
        return {
            "strategies": [
                {
                    "strategy_name": "画像数据约束让步",
                    "scenario": arguments.get("scenario") or "当前谈判",
                    "concession_type": "conditional",
                    "approval_level": "user_or_primary_agent",
                    "evidence": evidence[:5],
                }
            ]
        }

    @staticmethod
    def _profile_context(run_context: dict[str, Any]) -> dict[str, Any]:
        return {
            "camp_profile_id": run_context.get("camp_profile_id"),
            "role_profile_id": run_context.get("role_profile_id"),
            "data_scope_count": len(run_context.get("data_scope") or []),
        }

    @staticmethod
    def _data_scope_evidence(run_context: dict[str, Any], keywords: list[str]) -> list[dict[str, Any]]:
        evidence: list[dict[str, Any]] = []
        for item in run_context.get("data_scope") or []:
            text = " ".join(
                str(item.get(key) or "")
                for key in ["source_name", "source_summary", "source_label", "source_type"]
            )
            if not keywords or any(keyword in text for keyword in keywords):
                evidence.append(
                    {
                        "source_type": item.get("source_type"),
                        "source_id": item.get("source_id"),
                        "source_name": item.get("source_name"),
                        "summary": item.get("source_summary"),
                    }
                )
        return evidence[:10]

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
