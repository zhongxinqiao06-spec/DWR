#!/usr/bin/python
# -*- coding: utf-8 -*-

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from types import SimpleNamespace
from typing import Any

from redis.asyncio import Redis
from sqlalchemy import false, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.agent_runtime.mcp import McpToolService
from apps.deal.agent_runtime.model_gateway import ModelGatewayService
from apps.deal.agent_runtime.planner import RuntimePlanner
from apps.deal.agent_runtime.rag import RagService
from apps.deal.agent_runtime.runtime.config_context import DealRuntimeConfigContextService
from apps.deal.agent_runtime.skills import SkillDagService
from apps.deal.common.services import DealCrudService
from apps.deal.workbench import models as workbench_models
from core.database import session_factory


@dataclass
class EffectiveRuntimeProfile:
    id: int | None
    profile_code: str
    profile_name: str
    agent_camp: str
    model_param_id: int | None = None
    prompt_template_id: int | None = None
    output_schema_id: int | None = None
    skill_dag_id: int | None = None
    rag_profile_id: int | None = None
    mcp_policy_id: int | None = None
    runtime_config_json: dict[str, Any] | None = None
    enabled: int = 1


@dataclass
class AgentBinding:
    agent_id: int | None
    agent_name: str
    agent_type: str
    advisor_type: str | None
    camp: str
    agent_payload: dict[str, Any]
    runtime_profile: EffectiveRuntimeProfile | agent_models.DealAgentRuntimeProfile
    runtime_profile_source: str
    is_primary: int = 0

    def event_payload(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "agent_type": self.agent_type,
            "advisor_type": self.advisor_type,
            "is_primary": self.is_primary,
            "runtime_profile_id": getattr(self.runtime_profile, "id", None),
            "runtime_profile_name": getattr(self.runtime_profile, "profile_name", None),
            "runtime_profile_source": self.runtime_profile_source,
        }


class DealAgentRuntime:
    """Reusable runtime that executes configured DealWarRoom Agents in order."""

    def __init__(self, db: AsyncSession, redis: Redis | None = None):
        self.db = db
        self.redis = redis
        self.dag_service = SkillDagService()

    async def run_scenario(
        self,
        project_id: int,
        scenario: str,
        payload: dict[str, Any] | None = None,
        user_id: int | None = None,
        stream_enabled: bool = False,
    ) -> dict[str, Any]:
        final_event: dict[str, Any] | None = None
        events: list[dict[str, Any]] = []
        async for event in self.stream_scenario(project_id, scenario, payload, user_id, stream_enabled):
            events.append(event)
            if event["type"] in {"done", "error"}:
                final_event = event
        if final_event and final_event["type"] == "error":
            raise ValueError(final_event.get("message") or "Agent runtime failed")
        return {
            "run": final_event.get("run") if final_event else None,
            "output": final_event.get("output") if final_event else None,
            "events": events,
        }

    async def stream_scenario(
        self,
        project_id: int,
        scenario: str,
        payload: dict[str, Any] | None = None,
        user_id: int | None = None,
        stream_enabled: bool = True,
    ) -> AsyncGenerator[dict[str, Any], None]:
        payload = payload or {}
        run_code = f"deal-run-{uuid.uuid4().hex[:16]}"
        project = await self.db.get(workbench_models.DealOpportunityProject, project_id)
        if project is None or project.is_delete:
            raise ValueError("项目不存在")

        task = workbench_models.DealAgentRunTask(
            run_code=run_code,
            project_id=project_id,
            agent_type=self._agent_type(scenario),
            scenario=scenario,
            task_status="running",
            input_ref=f"runtime://{run_code}/input",
            stream_enabled=1 if stream_enabled else 0,
            started_at=datetime.now(),
            creator_id=user_id,
            modifier_id=user_id,
        )
        self.db.add(task)
        await self.db.flush()

        sequence = 0

        async def emit(
            event_type: str,
            node_id: str | None = None,
            content: str | None = None,
            payload_json: dict[str, Any] | list[Any] | None = None,
            agent: AgentBinding | None = None,
        ) -> dict[str, Any]:
            nonlocal sequence
            sequence += 1
            event_payload: dict[str, Any] | list[Any] | None = payload_json
            if agent:
                if isinstance(event_payload, dict):
                    event_payload = {**agent.event_payload(), **event_payload}
                elif event_payload is None:
                    event_payload = agent.event_payload()
                else:
                    event_payload = {**agent.event_payload(), "payload": event_payload}
            event = workbench_models.DealAgentRunEvent(
                run_id=task.id,
                run_code=run_code,
                project_id=project_id,
                event_type=event_type,
                node_id=node_id,
                sequence=sequence,
                content=content,
                payload_json=event_payload,
                trace_id=run_code,
                happened_at=datetime.now(),
                creator_id=user_id,
                modifier_id=user_id,
            )
            self.db.add(event)
            await self.db.flush()
            data = {
                "type": event_type,
                "run_id": task.id,
                "run_code": run_code,
                "node_id": node_id,
                "content": content,
                "sequence": sequence,
            }
            if isinstance(event_payload, dict):
                data.update(event_payload)
            elif event_payload is not None:
                data["payload"] = event_payload
            return data

        try:
            agent_bindings = await self._resolve_agent_bindings(scenario, payload)
            if len(agent_bindings) == 1:
                task.agent_id = agent_bindings[0].agent_id
                task.runtime_profile_id = getattr(agent_bindings[0].runtime_profile, "id", None)

            yield await emit(
                "run_started",
                payload_json={
                    "scenario": scenario,
                    "agent_count": len(agent_bindings),
                    "agents": [agent.event_payload() for agent in agent_bindings],
                },
            )

            agent_outputs: list[dict[str, Any]] = []
            primary_agent, child_agents = self._split_parallel_agents(scenario, agent_bindings)
            if child_agents and self._parallel_children_enabled(scenario, payload, primary_agent):
                async for runtime_event in self._stream_parallel_child_agents(
                    scenario=scenario,
                    project_id=project_id,
                    payload=payload,
                    task_id=task.id,
                    run_code=run_code,
                    child_agents=child_agents,
                    emit=emit,
                    agent_outputs=agent_outputs,
                    stream_enabled=stream_enabled,
                ):
                    yield runtime_event
                sequential_agents = [primary_agent] if primary_agent else []
            else:
                sequential_agents = agent_bindings

            for agent in sequential_agents:
                yield await emit("agent_started", payload_json={"scenario": scenario}, agent=agent)
                agent_output: dict[str, Any] | None = None
                agent_payload = payload
                if agent.is_primary == 1 and agent_outputs:
                    agent_payload = {
                        **payload,
                        "agent_outputs": agent_outputs,
                        "primary_decision_context": agent_outputs,
                    }
                async for runtime_event in self._execute_agent(
                    project=project,
                    scenario=scenario,
                    payload=agent_payload,
                    task=task,
                    run_code=run_code,
                    agent=agent,
                    emit=emit,
                ):
                    if runtime_event.get("__agent_output__"):
                        agent_output = runtime_event["__agent_output__"]
                    else:
                        yield runtime_event
                if agent_output is None:
                    raise ValueError(f"{agent.agent_name} 未产生运行结果")
                agent_outputs.append(agent_output)
                yield await emit("agent_done", payload_json={"output": agent_output}, agent=agent)

            output = self._aggregate_output(scenario, project, payload, agent_outputs)
            task.task_status = "succeeded"
            task.finished_at = datetime.now()
            task.output_ref = f"runtime://{run_code}/output"
            task.final_output_json = output
            task.mock_result_json = {
                "runtime": "real",
                "agent_count": len(agent_outputs),
                "agent_outputs": agent_outputs,
            }
            await self.db.flush()
            await self.db.refresh(task)
            run_data = DealCrudService.serialize(task)
            done_event = await emit("done", payload_json={"output": output, "run": run_data})
            yield done_event
        except Exception as exc:  # noqa: BLE001
            task.task_status = "failed"
            task.error_message = str(exc)
            task.finished_at = datetime.now()
            await self.db.flush()
            await self.db.refresh(task)
            run_data = DealCrudService.serialize(task)
            error_event = await emit("error", payload_json={"message": str(exc), "trace_id": run_code, "run": run_data})
            yield error_event

    @staticmethod
    def _split_parallel_agents(
        scenario: str,
        agent_bindings: list[AgentBinding],
    ) -> tuple[AgentBinding | None, list[AgentBinding]]:
        if scenario not in {"vendor_assessment", "pressure_test"}:
            return None, []
        primary_agent = next((agent for agent in agent_bindings if agent.is_primary == 1), None)
        if primary_agent is None:
            return None, []
        return primary_agent, [agent for agent in agent_bindings if agent is not primary_agent]

    @staticmethod
    def _parallel_children_enabled(
        scenario: str,
        payload: dict[str, Any],
        primary_agent: AgentBinding | None,
    ) -> bool:
        if scenario not in {"vendor_assessment", "pressure_test"} or primary_agent is None:
            return False
        return payload.get("parallel_agents", True) is not False

    async def _stream_parallel_child_agents(
        self,
        scenario: str,
        project_id: int,
        payload: dict[str, Any],
        task_id: int,
        run_code: str,
        child_agents: list[AgentBinding],
        emit,
        agent_outputs: list[dict[str, Any]],
        stream_enabled: bool = True,
    ) -> AsyncGenerator[dict[str, Any], None]:
        del stream_enabled
        event_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        output_by_key: dict[str, dict[str, Any]] = {}
        max_parallel = self._parallel_agent_limit(payload, len(child_agents))
        semaphore = asyncio.Semaphore(max_parallel)

        async def run_child_agent(agent: AgentBinding) -> None:
            async with semaphore:
                try:
                    output = await self._execute_child_agent_isolated(
                        project_id=project_id,
                        scenario=scenario,
                        payload=payload,
                        task_id=task_id,
                        run_code=run_code,
                        agent=agent,
                        event_queue=event_queue,
                    )
                    await event_queue.put({"kind": "output", "agent": agent, "output": output})
                except asyncio.CancelledError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    await event_queue.put({"kind": "error", "agent": agent, "error": str(exc)})

        for agent in child_agents:
            yield await emit(
                "agent_started",
                payload_json={"scenario": scenario, "parallel": True, "parallel_limit": max_parallel},
                agent=agent,
            )

        tasks = [asyncio.create_task(run_child_agent(agent)) for agent in child_agents]
        remaining = len(tasks)
        try:
            while remaining:
                item = await event_queue.get()
                kind = item.get("kind")
                if kind == "event":
                    yield await self._emit_queued_runtime_event(item["event"], emit)
                elif kind == "output":
                    remaining -= 1
                    agent = item["agent"]
                    output = item["output"]
                    output_by_key[self._agent_output_key(agent)] = output
                    yield await emit("agent_done", payload_json={"output": output, "parallel": True}, agent=agent)
                elif kind == "error":
                    remaining -= 1
                    agent = item["agent"]
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    raise ValueError(f"{agent.agent_name} parallel execution failed: {item.get('error')}")
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            for task in tasks:
                with suppress(asyncio.CancelledError):
                    await task

        for agent in child_agents:
            output = output_by_key.get(self._agent_output_key(agent))
            if output is None:
                raise ValueError(f"{agent.agent_name} did not produce a runtime output")
            agent_outputs.append(output)

    async def _execute_child_agent_isolated(
        self,
        project_id: int,
        scenario: str,
        payload: dict[str, Any],
        task_id: int,
        run_code: str,
        agent: AgentBinding,
        event_queue: asyncio.Queue[dict[str, Any]],
    ) -> dict[str, Any]:
        async with session_factory() as session:
            async with session.begin():
                runtime = DealAgentRuntime(session, self.redis)
                project = await session.get(workbench_models.DealOpportunityProject, project_id)
                if project is None or project.is_delete:
                    raise ValueError("Project does not exist")
                child_agent = self._agent_binding_snapshot(agent)
                task_ref = SimpleNamespace(id=task_id)

                async def queue_emit(
                    event_type: str,
                    node_id: str | None = None,
                    content: str | None = None,
                    payload_json: dict[str, Any] | list[Any] | None = None,
                    agent: AgentBinding | None = None,
                ) -> dict[str, Any]:
                    event_payload: dict[str, Any] | list[Any] | None = payload_json
                    if agent:
                        if isinstance(event_payload, dict):
                            event_payload = {**agent.event_payload(), **event_payload}
                        elif event_payload is None:
                            event_payload = agent.event_payload()
                        else:
                            event_payload = {**agent.event_payload(), "payload": event_payload}
                    data = {
                        "type": event_type,
                        "run_id": task_id,
                        "run_code": run_code,
                        "node_id": node_id,
                        "content": content,
                    }
                    if isinstance(event_payload, dict):
                        data.update(event_payload)
                    elif event_payload is not None:
                        data["payload"] = event_payload
                    await event_queue.put({"kind": "event", "event": data})
                    return data

                agent_output: dict[str, Any] | None = None
                async for runtime_event in runtime._execute_agent(
                    project=project,
                    scenario=scenario,
                    payload=payload,
                    task=task_ref,
                    run_code=run_code,
                    agent=child_agent,
                    emit=queue_emit,
                ):
                    if runtime_event.get("__agent_output__"):
                        agent_output = runtime_event["__agent_output__"]
                if agent_output is None:
                    raise ValueError(f"{agent.agent_name} did not produce a runtime output")
                return agent_output

    @staticmethod
    async def _emit_queued_runtime_event(data: dict[str, Any], emit) -> dict[str, Any]:
        event_type = data.get("type")
        payload_json = {
            key: value
            for key, value in data.items()
            if key not in {"type", "run_id", "run_code", "node_id", "content", "sequence"}
        }
        return await emit(
            event_type,
            node_id=data.get("node_id"),
            content=data.get("content"),
            payload_json=payload_json or None,
        )

    @staticmethod
    def _parallel_agent_limit(payload: dict[str, Any], agent_count: int) -> int:
        raw_limit = payload.get("max_parallel_agents") or 4
        try:
            limit = int(raw_limit)
        except (TypeError, ValueError):
            limit = 4
        return max(1, min(limit, max(agent_count, 1)))

    @staticmethod
    def _agent_output_key(agent: AgentBinding) -> str:
        return str(agent.agent_id if agent.agent_id is not None else id(agent))

    @staticmethod
    def _agent_binding_snapshot(agent: AgentBinding) -> AgentBinding:
        return AgentBinding(
            agent_id=agent.agent_id,
            agent_name=agent.agent_name,
            agent_type=agent.agent_type,
            advisor_type=agent.advisor_type,
            camp=agent.camp,
            agent_payload=agent.agent_payload,
            runtime_profile=DealAgentRuntime._runtime_profile_snapshot(agent.runtime_profile),
            runtime_profile_source=agent.runtime_profile_source,
            is_primary=agent.is_primary,
        )

    @staticmethod
    def _runtime_profile_snapshot(
        profile: EffectiveRuntimeProfile | agent_models.DealAgentRuntimeProfile,
    ) -> EffectiveRuntimeProfile:
        return EffectiveRuntimeProfile(
            id=getattr(profile, "id", None),
            profile_code=getattr(profile, "profile_code", "") or "",
            profile_name=getattr(profile, "profile_name", "") or "",
            agent_camp=getattr(profile, "agent_camp", "") or "",
            model_param_id=getattr(profile, "model_param_id", None),
            prompt_template_id=getattr(profile, "prompt_template_id", None),
            output_schema_id=getattr(profile, "output_schema_id", None),
            skill_dag_id=getattr(profile, "skill_dag_id", None),
            rag_profile_id=getattr(profile, "rag_profile_id", None),
            mcp_policy_id=getattr(profile, "mcp_policy_id", None),
            runtime_config_json=getattr(profile, "runtime_config_json", None),
            enabled=getattr(profile, "enabled", 1) or 1,
        )

    async def _execute_agent(
        self,
        project: workbench_models.DealOpportunityProject,
        scenario: str,
        payload: dict[str, Any],
        task: workbench_models.DealAgentRunTask,
        run_code: str,
        agent: AgentBinding,
        emit,
    ) -> dict[str, Any]:
        runtime_profile = agent.runtime_profile
        graph = await RuntimePlanner(self.db).plan(scenario, runtime_profile)
        ordered_nodes = self.dag_service.ordered_nodes(graph)

        llm_text = ""
        rag_hits: list[dict[str, Any]] = []
        tool_results: dict[str, Any] = {}
        skill_results: dict[str, Any] = {}
        schema_validation: dict[str, Any] | None = None
        output_schema = await self._get_output_schema(runtime_profile)
        config_context = await DealRuntimeConfigContextService(self.db).build_for_scenario(
            scenario,
            None,
            project.id,
            agent,
        )
        yield await emit(
            "config_context",
            payload_json={
                "camp_profile": config_context.get("camp_profile"),
                "camp_profile_id": config_context.get("camp_profile_id"),
                "role_profile": config_context.get("role_profile"),
                "role_profile_id": config_context.get("role_profile_id"),
                "data_scope": config_context.get("data_scope") or [],
                "vector_collection_ids": config_context.get("vector_collection_ids") or [],
                "applied_config_refs": config_context.get("applied_config_refs") or [],
                "context_mode": config_context.get("mode"),
            },
            agent=agent,
        )

        for node in ordered_nodes:
            node_id = node["id"]
            node_type = node["type"]
            yield_data = await emit(
                "node_started",
                node_id,
                payload_json={"node_type": node_type, "label": node.get("label")},
                agent=agent,
            )
            yield yield_data

            if node_type == "rag":
                query = payload.get("query") or project.summary or project.project_name
                rag_result = await RagService(self.db, self.redis).search(
                    query=query,
                    profile_id=getattr(runtime_profile, "rag_profile_id", None),
                    collection_ids=config_context.get("vector_collection_ids") or None,
                    project_id=project.id,
                    run_id=task.id,
                    run_code=run_code,
                )
                rag_hits = rag_result["hits"]
                yield await emit(
                    "retrieval",
                    node_id,
                    payload_json={"hits": rag_hits, "latency_ms": rag_result["latency_ms"]},
                    agent=agent,
                )

            elif node_type == "mcp_tool":
                tool_code = node.get("tool_code") or node.get("config", {}).get("tool_code")
                if tool_code:
                    result = await McpToolService(self.db).dispatch(
                        tool_code,
                        arguments=node.get("arguments") or payload.get("tool_arguments") or {},
                        policy_id=getattr(runtime_profile, "mcp_policy_id", None),
                        run_context={
                            "project_id": project.id,
                            "run_id": task.id,
                            "run_code": run_code,
                            "rag_profile_id": getattr(runtime_profile, "rag_profile_id", None),
                            "collection_ids": config_context.get("vector_collection_ids") or [],
                            "camp_profile_id": config_context.get("camp_profile_id"),
                            "role_profile_id": config_context.get("role_profile_id"),
                            "data_scope": config_context.get("data_scope") or [],
                            "query": payload.get("query") or project.summary or project.project_name,
                        },
                    )
                    tool_results[tool_code] = result
                    yield await emit(
                        "tool_call",
                        node_id,
                        payload_json={"tool_code": tool_code, "arguments": node.get("arguments") or {}, "result": result},
                        agent=agent,
                    )

            elif node_type == "skill":
                skill_code = node.get("skill_code") or node.get("config", {}).get("skill_code") or self._default_skill_code(scenario)
                result = await self._execute_skill(
                    skill_code,
                    project,
                    scenario,
                    payload,
                    agent,
                    rag_hits,
                    tool_results,
                    skill_results,
                    config_context,
                )
                skill_results[skill_code] = result
                yield await emit("skill", node_id, payload_json={"skill_code": skill_code, "result": result}, agent=agent)

            elif node_type == "llm":
                messages = await self._build_messages(
                    project,
                    scenario,
                    payload,
                    agent,
                    runtime_profile,
                    rag_hits,
                    tool_results,
                    skill_results,
                    output_schema,
                    config_context,
                )
                gateway = ModelGatewayService(self.db)
                async for token in gateway.chat_stream(
                    messages,
                    model_param_id=getattr(runtime_profile, "model_param_id", None),
                    context={
                        "scenario": scenario,
                        "project": DealCrudService.serialize(project),
                        "agent": agent.event_payload(),
                    },
                ):
                    llm_text += token
                    yield await emit("token", node_id, content=token, agent=agent)

            elif node_type == "human_gate":
                yield await emit(
                    "human_gate",
                    node_id,
                    payload_json={"message": "等待用户介入或确认，当前版本记录事件后继续执行"},
                    agent=agent,
                )

            elif node_type == "condition":
                yield await emit("condition", node_id, payload_json={"result": "pass"}, agent=agent)

            elif node_type == "output":
                schema_validation = self._validate_output_schema(llm_text, output_schema)
                yield await emit("schema_validation", node_id, payload_json=schema_validation, agent=agent)

            yield await emit("node_done", node_id, payload_json={"node_type": node_type}, agent=agent)

        if not any(node.get("type") == "skill" for node in ordered_nodes):
            skill_code = self._default_skill_code(scenario)
            result = await self._execute_skill(
                skill_code,
                project,
                scenario,
                payload,
                agent,
                rag_hits,
                tool_results,
                skill_results,
                config_context,
            )
            skill_results[skill_code] = result
            yield await emit("skill", "implicit_skill", payload_json={"skill_code": skill_code, "result": result}, agent=agent)

        if schema_validation is None:
            schema_validation = self._validate_output_schema(llm_text, output_schema)
            yield await emit("schema_validation", "implicit_output", payload_json=schema_validation, agent=agent)

        output = self._business_output(
            scenario,
            project,
            payload,
            llm_text,
            rag_hits,
            tool_results,
            skill_results,
            agent,
            config_context,
        )
        output["schema_validation"] = schema_validation
        output["structured_llm_json"] = schema_validation.get("parsed_json")
        output["config_context_summary"] = config_context.get("summary")
        output["applied_config_refs"] = self._config_refs_for_agent(
            config_context,
            agent,
            payload.get("pressure_types_json") if scenario == "pressure_test" else None,
        )
        yield {"__agent_output__": {**agent.event_payload(), "output": output}}

    async def _resolve_agent_bindings(self, scenario: str, payload: dict[str, Any]) -> list[AgentBinding]:
        spec = self._scenario_spec(scenario)
        strict = bool(payload.get("strict_config", False))
        explicit_profile = await self._resolve_payload_runtime_profile(payload)
        selected_ids = self._normalize_ids(payload.get(spec["payload_key"]))

        agents = (
            await self.db.scalars(
                select(spec["model"])
                .where(
                    spec["model"].is_delete == false(),
                    spec["model"].enabled == 1,
                    spec["model"].status == 1,
                )
                .order_by(spec["model"].sort.asc(), spec["model"].id.asc())
            )
        ).all()
        if not agents:
            raise ValueError(f"未配置可用的{spec['title']}，请先在 Agent 编排中心启用配置")
        if selected_ids:
            found_ids = {item.id for item in agents if item.enabled == 1 and item.status == 1}
            missing_ids = [item for item in selected_ids if item not in found_ids]
            if missing_ids:
                raise ValueError(f"选择的{spec['title']}不可用或已停用: {missing_ids}")
            selected_id_set = set(selected_ids)
            selected_agents = [item for item in agents if item.id in selected_id_set]
            if spec.get("requires_primary"):
                primary_agents = self._primary_agents(agents)
                if len(primary_agents) != 1:
                    raise ValueError(f"{spec['title']}必须配置且只能配置一个启用主 Agent")
                primary_agent = primary_agents[0]
                if primary_agent.id not in selected_id_set:
                    selected_agents.append(primary_agent)
            agents = selected_agents

        if spec.get("requires_primary"):
            primary_agents = self._primary_agents(agents)
            if len(primary_agents) != 1:
                raise ValueError(f"{spec['title']}必须配置且只能配置一个启用主 Agent")
            primary_agent_id = primary_agents[0].id
            agents = [item for item in agents if item.id != primary_agent_id] + [primary_agents[0]]

        default_profile = await self._default_runtime_profile(spec["camp"])
        bindings: list[AgentBinding] = []
        for agent in agents:
            profile, source = await self._effective_profile(agent, spec["camp"], explicit_profile, default_profile, strict)
            bindings.append(
                AgentBinding(
                    agent_id=agent.id,
                    agent_name=agent.agent_name,
                    agent_type=spec["agent_type"],
                    advisor_type=getattr(agent, "advisor_type", None),
                    camp=spec["camp"],
                    agent_payload=DealCrudService.serialize(agent),
                    runtime_profile=profile,
                    runtime_profile_source=source,
                    is_primary=1 if getattr(agent, "is_primary", 0) == 1 else 0,
                )
            )
        return bindings

    @staticmethod
    def _primary_agents(agents: list[Any]) -> list[Any]:
        return [agent for agent in agents if getattr(agent, "is_primary", 0) == 1]

    async def _resolve_payload_runtime_profile(
        self,
        payload: dict[str, Any],
    ) -> agent_models.DealAgentRuntimeProfile | None:
        profile_id = payload.get("runtime_profile_id")
        if not profile_id:
            return None
        profile = await self.db.get(agent_models.DealAgentRuntimeProfile, int(profile_id))
        if profile and not profile.is_delete and profile.enabled == 1 and profile.status == 1:
            return profile
        raise ValueError(f"指定的运行配置档案不可用: {profile_id}")

    async def _effective_profile(
        self,
        agent: Any,
        camp: str,
        explicit_profile: agent_models.DealAgentRuntimeProfile | None,
        default_profile: agent_models.DealAgentRuntimeProfile | None,
        strict: bool,
    ) -> tuple[EffectiveRuntimeProfile | agent_models.DealAgentRuntimeProfile, str]:
        if explicit_profile:
            return explicit_profile, "payload"

        if getattr(agent, "runtime_profile_id", None):
            profile = await self.db.get(agent_models.DealAgentRuntimeProfile, agent.runtime_profile_id)
            if profile and not profile.is_delete and profile.enabled == 1 and profile.status == 1:
                return profile, "agent.runtime_profile_id"
            if strict:
                raise ValueError(f"{agent.agent_name} 绑定的运行配置档案不可用: {agent.runtime_profile_id}")

        legacy_profile = self._legacy_profile(agent, camp)
        if legacy_profile:
            return legacy_profile, "agent.legacy_fields"

        if default_profile:
            return default_profile, "camp.default_runtime_profile"

        raise ValueError(f"{agent.agent_name} 缺少可用运行配置档案")

    def _legacy_profile(self, agent: Any, camp: str) -> EffectiveRuntimeProfile | None:
        legacy_fields = {
            "model_param_id": getattr(agent, "model_param_id", None),
            "prompt_template_id": getattr(agent, "prompt_template_id", None),
            "output_schema_id": getattr(agent, "output_schema_id", None),
        }
        if not any(legacy_fields.values()):
            return None
        return EffectiveRuntimeProfile(
            id=None,
            profile_code=f"legacy-agent-{agent.id}",
            profile_name=f"{agent.agent_name} 兼容旧运行配置",
            agent_camp=camp,
            **legacy_fields,
        )

    async def _default_runtime_profile(self, camp: str) -> agent_models.DealAgentRuntimeProfile | None:
        return await self.db.scalar(
            select(agent_models.DealAgentRuntimeProfile)
            .where(
                agent_models.DealAgentRuntimeProfile.is_delete == false(),
                agent_models.DealAgentRuntimeProfile.enabled == 1,
                agent_models.DealAgentRuntimeProfile.status == 1,
                agent_models.DealAgentRuntimeProfile.agent_camp.in_([camp, "shared"]),
            )
            .order_by(agent_models.DealAgentRuntimeProfile.sort.asc(), agent_models.DealAgentRuntimeProfile.id.asc())
            .limit(1)
        )

    async def _build_messages(
        self,
        project: workbench_models.DealOpportunityProject,
        scenario: str,
        payload: dict[str, Any],
        agent: AgentBinding,
        runtime_profile: EffectiveRuntimeProfile | agent_models.DealAgentRuntimeProfile,
        rag_hits: list[dict[str, Any]],
        tool_results: dict[str, Any],
        skill_results: dict[str, Any],
        output_schema: agent_models.DealOutputSchemaConfig | None,
        config_context: dict[str, Any],
    ) -> list[dict[str, str]]:
        system_prompt = self._default_system_prompt(scenario, agent)
        if getattr(runtime_profile, "prompt_template_id", None):
            prompt = await self.db.get(agent_models.DealPromptTemplate, runtime_profile.prompt_template_id)
            if prompt and not prompt.is_delete and prompt.enabled == 1:
                system_prompt = prompt.content
        if output_schema:
            system_prompt = (
                f"{system_prompt}\n\n"
                "请优先输出 JSON，并尽量满足以下 Output Schema。"
                f"\n{json.dumps(output_schema.schema_json, ensure_ascii=False, default=str)}"
            )
        if config_context.get("camp") in {"vendor", "buyer"}:
            system_prompt = (
                f"{system_prompt}\n\n"
                "你必须优先采纳 config_context 中的阵营整体画像、当前角色画像和 data_scope 授权数据。"
                "画像只定义你能读取哪些事实资产和角色视角，不代表固定业务规则。"
                "输出时保留可追溯依据，不要编造未进入画像数据范围的底线、红线、预算或施压偏好。"
            )
        if scenario == "pressure_test" and payload.get("pressure_types_json"):
            pressure_types = self._normalize_pressure_types(payload.get("pressure_types_json"))
            if pressure_types:
                system_prompt = (
                    f"{system_prompt}\n\n"
                    f"本轮甲方施压只能聚焦这些 pressure_types：{', '.join(pressure_types)}。"
                    "不得混入未列出的压价、压周期、扩范围、验收、付款或质疑报价策略。"
                )
        user_payload = {
            "project": DealCrudService.serialize(project),
            "scenario": scenario,
            "agent": agent.event_payload(),
            "agent_config": agent.agent_payload,
            "config_context": config_context,
            "payload": payload,
            "rag_context": RagService.pack_context(rag_hits),
            "tool_results": tool_results,
            "skill_results": skill_results,
            "output_schema": output_schema.schema_json if output_schema else None,
        }
        if agent.is_primary == 1:
            user_payload["prior_agent_outputs"] = payload.get("agent_outputs") or []
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, default=str)},
        ]

    async def _get_output_schema(
        self,
        runtime_profile: EffectiveRuntimeProfile | agent_models.DealAgentRuntimeProfile,
    ) -> agent_models.DealOutputSchemaConfig | None:
        schema_id = getattr(runtime_profile, "output_schema_id", None)
        if not schema_id:
            return None
        schema = await self.db.get(agent_models.DealOutputSchemaConfig, schema_id)
        if schema and not schema.is_delete and schema.enabled == 1:
            return schema
        return None

    async def _execute_skill(
        self,
        skill_code: str,
        project: workbench_models.DealOpportunityProject,
        scenario: str,
        payload: dict[str, Any],
        agent: AgentBinding,
        rag_hits: list[dict[str, Any]],
        tool_results: dict[str, Any],
        skill_results: dict[str, Any],
        config_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        definition = await self.db.scalar(
            select(agent_models.DealSkillDefinition).where(
                agent_models.DealSkillDefinition.skill_code == skill_code,
                agent_models.DealSkillDefinition.is_delete == false(),
            )
        )
        if definition is None or definition.enabled != 1 or definition.status != 1:
            raise ValueError(f"Skill 不可用: {skill_code}")
        if skill_code == "vendor_initial_assessment":
            return self._vendor_skill(project, payload, agent, rag_hits, tool_results, config_context or {})
        if skill_code == "buyer_pressure_simulation":
            return self._buyer_skill(project, payload, agent, rag_hits, tool_results, config_context or {})
        if skill_code == "decision_review":
            return self._review_skill(project, payload, agent, rag_hits, tool_results, skill_results, config_context or {})
        return {
            "skill_code": skill_code,
            "status": "recorded",
            "config": definition.config_json,
            "agent": agent.event_payload(),
        }

    def _vendor_skill(
        self,
        project: workbench_models.DealOpportunityProject,
        payload: dict[str, Any],
        agent: AgentBinding,
        rag_hits: list[dict[str, Any]],
        tool_results: dict[str, Any],
        config_context: dict[str, Any],
    ) -> dict[str, Any]:
        expected_amount = float(project.expected_amount or 1000000)
        quote_floor = (tool_results.get("cost_pricing_calc") or {}).get("quote_floor")
        advisor_type = agent.advisor_type or "general"
        sections = self._vendor_default_sections(project, expected_amount, quote_floor)
        return {
            "advisor_type": advisor_type,
            "assessment": self._configured_vendor_assessment(
                advisor_type,
                sections.get(advisor_type, sections["general"]),
                config_context,
            ),
            "evidence_count": len(rag_hits),
            "tool_results": tool_results,
            "user_baseline": payload.get("baseline"),
            "config_context_summary": config_context.get("summary"),
            "applied_config_refs": self._config_refs_for_agent(config_context, agent),
        }

    def _buyer_skill(
        self,
        project: workbench_models.DealOpportunityProject,
        payload: dict[str, Any],
        agent: AgentBinding,
        rag_hits: list[dict[str, Any]],
        tool_results: dict[str, Any],
        config_context: dict[str, Any],
    ) -> dict[str, Any]:
        pressure_types = payload.get("pressure_types_json") or agent.agent_payload.get("pressure_types_json") or [
            "price",
            "schedule",
            "scope",
            "acceptance",
            "payment",
            "challenge",
        ]
        pressure_types = self._normalize_pressure_types(pressure_types) or [
            "price",
            "schedule",
            "scope",
            "acceptance",
            "payment",
            "challenge",
        ]
        pressure_plan = self._configured_buyer_pressure_plan(config_context, pressure_types)
        return {
            "pressure_types": pressure_types,
            "pressure_level": "high",
            "buyer_action": pressure_plan.get("buyer_action")
            or f"{project.customer_name} 要求重新解释报价、压缩周期并冻结范围边界。",
            "pressure_plan": pressure_plan,
            "concession_options": (tool_results.get("sales_concession_match") or {}).get("strategies", []),
            "evidence_count": len(rag_hits),
            "config_context_summary": config_context.get("summary"),
            "applied_config_refs": self._config_refs_for_agent(config_context, agent, pressure_types),
        }

    def _review_skill(
        self,
        project: workbench_models.DealOpportunityProject,
        payload: dict[str, Any],
        agent: AgentBinding,
        rag_hits: list[dict[str, Any]],
        tool_results: dict[str, Any],
        skill_results: dict[str, Any],
        config_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        expected_amount = float(project.expected_amount or 1000000)
        return {
            "decision": "conditional_accept",
            "score": 76,
            "pricing_strategy": [
                {"action": "条件价", "amount": expected_amount, "condition": "预付款、范围冻结、模块验收"}
            ],
            "risk_redlines": ["不接受无限责任", "不接受尾款超过 50% 且账期超过 120 天", "不承诺全范围极限周期上线"],
            "legal_redlines": (tool_results.get("legal_redline_check") or {}).get("redlines", []),
            "evidence_count": len(rag_hits),
            "prior_skill_results": list(skill_results),
            "review_dimensions": agent.agent_payload.get("review_dimensions_json"),
            "user_strategy": payload.get("selected_strategy"),
            "config_context_summary": (config_context or {}).get("summary"),
            "applied_config_refs": (config_context or {}).get("applied_config_refs", [])[:20],
        }

    def _validate_output_schema(
        self,
        llm_text: str,
        output_schema: agent_models.DealOutputSchemaConfig | None,
    ) -> dict[str, Any]:
        if output_schema is None:
            return {"valid": True, "skipped": True, "reason": "未绑定 Output Schema"}
        parsed = self._extract_json(llm_text)
        required = output_schema.schema_json.get("required") if isinstance(output_schema.schema_json, dict) else []
        missing = [field for field in required or [] if not isinstance(parsed, dict) or field not in parsed]
        return {
            "valid": parsed is not None and not missing,
            "schema_id": output_schema.id,
            "schema_name": output_schema.schema_name,
            "missing_fields": missing,
            "parsed_json": parsed,
            "raw_text_preview": (llm_text or "")[:500],
        }

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any] | list[Any] | None:
        if not text:
            return None
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json\n", "", 1).replace("JSON\n", "", 1).strip()
        start = min([idx for idx in [cleaned.find("{"), cleaned.find("[")] if idx >= 0], default=-1)
        end = max(cleaned.rfind("}"), cleaned.rfind("]"))
        if start >= 0 and end > start:
            cleaned = cleaned[start : end + 1]
        try:
            value = json.loads(cleaned)
        except json.JSONDecodeError:
            return None
        return value if isinstance(value, (dict, list)) else None

    @staticmethod
    def _normalize_ids(value: Any) -> list[int]:
        if not value:
            return []
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                value = [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, (int, float)):
            value = [value]
        return [int(item) for item in value if item not in (None, "")]

    @staticmethod
    def _scenario_spec(scenario: str) -> dict[str, Any]:
        mapping = {
            "vendor_assessment": {
                "model": agent_models.DealVendorAdvisorAgent,
                "payload_key": "vendor_agent_ids",
                "agent_type": "vendor_advisor",
                "camp": "vendor",
                "title": "乙方顾问 Agent",
                "requires_primary": True,
            },
            "pressure_test": {
                "model": agent_models.DealBuyerOpponentAgent,
                "payload_key": "buyer_agent_ids",
                "agent_type": "buyer_opponent",
                "camp": "buyer",
                "title": "甲方对抗 Agent",
                "requires_primary": True,
            },
            "decision_report": {
                "model": agent_models.DealReviewAgent,
                "payload_key": "review_agent_ids",
                "agent_type": "review_agent",
                "camp": "review",
                "title": "裁判复盘 Agent",
                "requires_primary": False,
            },
        }
        return mapping.get(scenario, mapping["vendor_assessment"])

    @staticmethod
    def _agent_type(scenario: str) -> str:
        return {
            "vendor_assessment": "vendor_advisor",
            "pressure_test": "buyer_opponent",
            "decision_report": "review_agent",
        }.get(scenario, "runtime")

    @staticmethod
    def _default_skill_code(scenario: str) -> str:
        return {
            "vendor_assessment": "vendor_initial_assessment",
            "pressure_test": "buyer_pressure_simulation",
            "decision_report": "decision_review",
        }.get(scenario, "vendor_initial_assessment")

    @staticmethod
    def _default_system_prompt(scenario: str, agent: AgentBinding) -> str:
        if scenario == "pressure_test":
            prompt = "你是模拟甲方对抗 Agent，负责压价、压周期、扩范围、卡验收、压付款和质疑报价。"
            if agent.is_primary == 1:
                prompt += " 你是甲方主 Agent，请综合前序 Agent 输出，给出甲方最终施压动作和谈判立场。"
            return prompt
        if scenario == "decision_report":
            return "你是裁判复盘 Agent，负责基于对抗过程生成接单决策、报价策略、让步路径和风险红线。"
        advisor = agent.advisor_type or "综合"
        prompt = f"你是乙方{advisor}顾问 Agent，负责支持真实乙方用户做项目接单决策。"
        if agent.is_primary == 1:
            prompt += " 你是乙方主 Agent，请综合前序顾问输出，给出乙方最终接单判断、底线和行动建议。"
        return prompt

    @staticmethod
    def _vendor_default_sections(
        project: workbench_models.DealOpportunityProject,
        expected_amount: float,
        quote_floor: float | None,
    ) -> dict[str, Any]:
        expected_cycle_days = int(project.expected_cycle_days or 90)
        return {
            "technical": {"level": "可承接", "risk": "关键接口字段和测试环境需要前置确认"},
            "delivery": {"level": "有条件可交付", "risk": f"{expected_cycle_days} 天周期下必须冻结一期范围"},
            "finance": {
                "level": "需守住毛利",
                "suggestion": f"建议报价不低于 {round(quote_floor or expected_amount * 0.9, 2)}",
            },
            "legal": {"level": "关注付款和验收", "redlines": ["无限责任", "整体验收后大额尾款", "源代码全部交付"]},
            "sales": {"level": "可推进", "strategy": "所有让步绑定范围、付款或验收交换条件"},
            "executive": {"decision": "conditional_accept", "score": 76, "reason": "战略价值可接受，但要守住现金流和范围边界"},
            "general": {"level": "可继续推进", "risk": "需补齐范围、报价、付款、验收四类边界"},
        }

    @staticmethod
    def _configured_vendor_assessment(
        advisor_type: str,
        fallback: dict[str, Any],
        config_context: dict[str, Any],
    ) -> dict[str, Any]:
        resources = config_context.get("resources") or {}
        if advisor_type == "technical":
            row = DealAgentRuntime._first_item(resources.get("technical_capabilities"))
            if row:
                return {
                    "level": row.get("level") or fallback.get("level"),
                    "risk": row.get("risk_notes") or fallback.get("risk"),
                    "supported_scope": row.get("supported_scope_json") or [],
                    "unsupported_scope": row.get("unsupported_scope_json") or [],
                    "source": row.get("capability_name"),
                }
        if advisor_type == "delivery":
            row = DealAgentRuntime._first_item(resources.get("delivery_capabilities"))
            if row:
                return {
                    "level": row.get("capacity_status") or fallback.get("level"),
                    "risk": f"标准周期 {row.get('standard_cycle_days') or '-'} 天，可用 {row.get('available_people') or 0} 人，并发上限 {row.get('parallel_project_limit') or '-'}。",
                    "acceptance_support": row.get("acceptance_support_json") or {},
                    "source": row.get("team_type"),
                }
        if advisor_type == "finance":
            row = DealAgentRuntime._first_item(resources.get("cost_pricing_models"))
            if row:
                margin = float(row.get("min_margin_rate") or 0)
                return {
                    "level": "需守住毛利",
                    "suggestion": f"采用「{row.get('model_name')}」，最低毛利率不低于 {margin:.0%}，风险系数 {row.get('risk_factor') or '-'}。",
                    "cost_items": row.get("cost_items_json") or {},
                    "quote_formula": row.get("quote_formula_json") or {},
                }
        if advisor_type == "legal":
            rows = resources.get("legal_redlines") or []
            if rows:
                return {
                    "level": "按配置红线审查",
                    "redlines": [row.get("redline_name") for row in rows if row.get("redline_name")],
                    "must_escalate": [row.get("redline_name") for row in rows if row.get("must_escalate") == 1],
                    "source_count": len(rows),
                }
        if advisor_type == "sales":
            rows = resources.get("sales_concessions") or []
            if rows:
                return {
                    "level": "可推进但让步需交换条件",
                    "strategy": "；".join(
                        f"{row.get('strategy_name')}：{row.get('scenario') or '通用场景'}"
                        for row in rows[:3]
                    ),
                    "concessions": rows[:5],
                }
        if advisor_type == "executive":
            row = DealAgentRuntime._first_item(resources.get("executive_preferences"))
            if row:
                return {
                    "decision": "conditional_accept",
                    "score": 76,
                    "reason": f"按「{row.get('preference_name')}」权衡利润、战略客户、现金流、交付风险和品牌影响。",
                    "weights": {
                        "profit": row.get("profit_weight"),
                        "strategic_customer": row.get("strategic_customer_weight"),
                        "cashflow": row.get("cashflow_weight"),
                        "delivery_risk": row.get("delivery_risk_weight"),
                        "brand": row.get("brand_weight"),
                    },
                    "decision_rule": row.get("decision_rule_json") or {},
                }
        return fallback

    @staticmethod
    def _normalize_pressure_types(value: Any) -> list[str]:
        if not value:
            return []
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                value = [item.strip() for item in value.split(",")]
        if isinstance(value, dict):
            value = list(value.values())
        if not isinstance(value, list):
            value = [value]
        aliases = {
            "quotation_challenge": "challenge",
            "quote_challenge": "challenge",
            "challenge_quote": "challenge",
        }
        result: list[str] = []
        for item in value:
            pressure_type = aliases.get(str(item).strip(), str(item).strip())
            if pressure_type and pressure_type not in result:
                result.append(pressure_type)
        return result

    @staticmethod
    def _configured_buyer_pressure_plan(
        config_context: dict[str, Any],
        pressure_types: list[str] | None = None,
    ) -> dict[str, Any]:
        resources = config_context.get("resources") or {}
        selected_order = DealAgentRuntime._normalize_pressure_types(pressure_types)
        if not selected_order:
            selected_order = ["price", "schedule", "scope", "acceptance", "payment", "challenge"]
        selected = set(selected_order)
        price = DealAgentRuntime._first_item(resources.get("price_pressure_strategies")) if "price" in selected else {}
        schedule = DealAgentRuntime._first_item(resources.get("schedule_pressure_strategies")) if "schedule" in selected else {}
        scope = DealAgentRuntime._first_item(resources.get("scope_expansion_strategies")) if "scope" in selected else {}
        acceptance = DealAgentRuntime._first_item(resources.get("acceptance_pressure_strategies")) if "acceptance" in selected else {}
        payment = DealAgentRuntime._first_item(resources.get("payment_pressure_strategies")) if "payment" in selected else {}
        challenge = DealAgentRuntime._first_item(resources.get("challenge_scripts")) if "challenge" in selected else {}
        action_parts = [
            price.get("pressure_script") if price else "",
            f"要求 {schedule.get('target_days')} 天上线" if schedule and schedule.get("target_days") else "",
            scope.get("hidden_requirement_pattern") if scope else "",
            acceptance.get("pressure_script") if acceptance else "",
            payment.get("cashflow_risk_hint") if payment else "",
            challenge.get("question_text") if challenge else "",
        ]
        return {
            "selected_pressure_types": selected_order,
            "buyer_action": " ".join(part for part in action_parts if part).strip(),
            "price_pressure": price or None,
            "schedule_pressure": schedule or None,
            "scope_pressure": scope or None,
            "acceptance_pressure": acceptance or None,
            "payment_pressure": payment or None,
            "challenge": challenge or None,
        }

    @staticmethod
    def _config_refs_for_agent(
        config_context: dict[str, Any],
        agent: AgentBinding,
        pressure_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        refs = list(config_context.get("applied_config_refs") or [])
        if not refs:
            return []
        if agent.camp == "buyer":
            selected = set(DealAgentRuntime._normalize_pressure_types(pressure_types))
            if not selected:
                selected = {"price", "schedule", "scope", "acceptance", "payment", "challenge"}
            resource_by_pressure = {
                "price": {"price_pressure_strategies", "deal_price_pressure_strategy"},
                "schedule": {"schedule_pressure_strategies", "deal_schedule_pressure_strategy"},
                "scope": {"scope_expansion_strategies", "deal_scope_expansion_strategy"},
                "acceptance": {"acceptance_pressure_strategies", "deal_acceptance_pressure_strategy"},
                "payment": {"payment_pressure_strategies", "deal_payment_pressure_strategy"},
                "challenge": {"challenge_scripts", "deal_challenge_script"},
            }
            allowed = {"profile_templates", "deal_buyer_profile_template"}
            for pressure_type in selected:
                allowed.update(resource_by_pressure.get(pressure_type, set()))
            return [ref for ref in refs if DealAgentRuntime._ref_resource(ref) in allowed][:20]
        advisor_type = agent.advisor_type or "general"
        resource_by_type = {
            "technical": {"role_profiles", "technical_capabilities", "deal_vendor_role_profile", "deal_technical_capability"},
            "delivery": {"role_profiles", "delivery_capabilities", "deal_vendor_role_profile", "deal_delivery_capability"},
            "finance": {"role_profiles", "cost_pricing_models", "deal_vendor_role_profile", "deal_cost_pricing_model"},
            "legal": {"role_profiles", "legal_redlines", "deal_vendor_role_profile", "deal_legal_redline"},
            "sales": {"role_profiles", "sales_concessions", "deal_vendor_role_profile", "deal_sales_concession_strategy"},
            "executive": {
                "role_profiles",
                "executive_preferences",
                "cost_pricing_models",
                "legal_redlines",
                "deal_vendor_role_profile",
                "deal_executive_decision_preference",
                "deal_cost_pricing_model",
                "deal_legal_redline",
            },
        }
        allowed = resource_by_type.get(advisor_type)
        if not allowed:
            return refs[:20]
        return [ref for ref in refs if DealAgentRuntime._ref_resource(ref) in allowed][:20]

    @staticmethod
    def _ref_resource(ref: dict[str, Any]) -> str:
        return str(ref.get("resource_key") or ref.get("resource") or "")

    @staticmethod
    def _first_item(rows: list[dict[str, Any]] | None) -> dict[str, Any]:
        return rows[0] if rows else {}

    @staticmethod
    def _configured_vendor_assessment(
        advisor_type: str,
        fallback: dict[str, Any],
        config_context: dict[str, Any],
    ) -> dict[str, Any]:
        role_profile = config_context.get("role_profile") or {}
        camp_profile = config_context.get("camp_profile") or {}
        data_scope = config_context.get("data_scope") or []
        if not role_profile:
            return fallback
        return {
            **fallback,
            "level": fallback.get("level") or "按画像分析",
            "profile_role": role_profile.get("role_name"),
            "profile_text": role_profile.get("profile_text"),
            "profile_json": role_profile.get("profile_json"),
            "camp_profile": camp_profile.get("profile_name"),
            "data_scope_count": len(data_scope),
            "evidence": [
                {
                    "source_type": item.get("source_type"),
                    "source_name": item.get("source_name"),
                    "summary": item.get("source_summary"),
                }
                for item in data_scope[:8]
            ],
        }

    @staticmethod
    def _configured_buyer_pressure_plan(
        config_context: dict[str, Any],
        pressure_types: list[str] | None = None,
    ) -> dict[str, Any]:
        selected_order = DealAgentRuntime._normalize_pressure_types(pressure_types)
        if not selected_order:
            selected_order = ["price", "schedule", "scope", "acceptance", "payment", "challenge"]
        role_profile = config_context.get("role_profile") or {}
        camp_profile = config_context.get("camp_profile") or {}
        data_scope = config_context.get("data_scope") or []
        action_parts = [
            f"基于{camp_profile.get('profile_name') or '甲方画像'}继续施压",
            role_profile.get("profile_text") or "",
        ]
        return {
            "selected_pressure_types": selected_order,
            "buyer_action": " ".join(part for part in action_parts if part).strip(),
            "role_profile": role_profile or None,
            "camp_profile": camp_profile or None,
            "evidence": [
                {
                    "source_type": item.get("source_type"),
                    "source_name": item.get("source_name"),
                    "summary": item.get("source_summary"),
                }
                for item in data_scope[:8]
            ],
        }

    @staticmethod
    def _config_refs_for_agent(
        config_context: dict[str, Any],
        agent: AgentBinding,
        pressure_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        refs = list(config_context.get("applied_config_refs") or [])
        role_profile = config_context.get("role_profile")
        if role_profile:
            refs.insert(
                0,
                {
                    "resource_key": "role_profile_snapshot",
                    "id": role_profile.get("id"),
                    "name": role_profile.get("role_name"),
                    "reason": f"{agent.agent_name} 当前角色画像",
                },
            )
        camp_profile = config_context.get("camp_profile")
        if camp_profile:
            refs.insert(
                0,
                {
                    "resource_key": "camp_profile",
                    "id": camp_profile.get("id"),
                    "name": camp_profile.get("profile_name"),
                    "reason": f"{agent.camp} 阵营整体画像",
                },
            )
        return refs[:20]

    def _business_output(
        self,
        scenario: str,
        project: workbench_models.DealOpportunityProject,
        payload: dict[str, Any],
        llm_text: str,
        rag_hits: list[dict[str, Any]],
        tool_results: dict[str, Any],
        skill_results: dict[str, Any],
        agent: AgentBinding,
        config_context: dict[str, Any],
    ) -> dict[str, Any]:
        if scenario == "pressure_test":
            skill = skill_results.get("buyer_pressure_simulation") or {}
            pressure_plan = skill.get("pressure_plan") or {}
            selected_pressure_types = self._normalize_pressure_types(
                pressure_plan.get("selected_pressure_types")
                or skill.get("pressure_types")
                or payload.get("pressure_types_json")
            )
            if not selected_pressure_types:
                selected_pressure_types = ["price", "schedule", "scope", "acceptance", "payment", "challenge"]
            selected_pressure_set = set(selected_pressure_types)
            return {
                "pressure_level": skill.get("pressure_level", "high"),
                "buyer_action": skill.get("buyer_action"),
                "pressure_types": skill.get("pressure_types"),
                "price_pressure": pressure_plan.get("price_pressure") if "price" in selected_pressure_set else None,
                "schedule_pressure": pressure_plan.get("schedule_pressure") if "schedule" in selected_pressure_set else None,
                "scope_pressure": pressure_plan.get("scope_pressure") if "scope" in selected_pressure_set else None,
                "acceptance_pressure": pressure_plan.get("acceptance_pressure") if "acceptance" in selected_pressure_set else None,
                "payment_pressure": pressure_plan.get("payment_pressure") if "payment" in selected_pressure_set else None,
                "challenge": pressure_plan.get("challenge") if "challenge" in selected_pressure_set else None,
                "config_context_summary": config_context.get("summary"),
                "camp_profile": config_context.get("camp_profile"),
                "role_profile": config_context.get("role_profile"),
                "data_scope": config_context.get("data_scope") or [],
                "applied_config_refs": self._config_refs_for_agent(config_context, agent, selected_pressure_types),
                "llm_text": llm_text,
                "rag_hits": rag_hits[:3],
                "tool_results": tool_results,
                "skill_results": skill_results,
            }
        if scenario == "decision_report":
            skill = skill_results.get("decision_review") or {}
            return {
                "decision": skill.get("decision", "conditional_accept"),
                "decision_score": skill.get("score", 76),
                "pricing_strategy": skill.get("pricing_strategy") or [],
                "concession_path": [
                    {"step": 1, "give": "小幅降价", "exchange": "移动端进入二期"},
                    {"step": 2, "give": "周期压缩", "exchange": "甲方接口人员驻场"},
                ],
                "risk_redlines": skill.get("risk_redlines") or [],
                "communication_summary": "保持合作态度，但坚持价格、范围、付款、验收四条底线。",
                "config_context_summary": config_context.get("summary"),
                "camp_profile": config_context.get("camp_profile"),
                "role_profile": config_context.get("role_profile"),
                "data_scope": config_context.get("data_scope") or [],
                "applied_config_refs": (config_context.get("applied_config_refs") or [])[:20],
                "llm_text": llm_text,
                "rag_hits": rag_hits[:3],
                "tool_results": tool_results,
                "skill_results": skill_results,
            }

        skill = skill_results.get("vendor_initial_assessment") or {}
        sections = self._vendor_default_sections(
            project,
            float(project.expected_amount or 1000000),
            (tool_results.get("cost_pricing_calc") or {}).get("quote_floor"),
        )
        advisor_type = agent.advisor_type or "general"
        assessment = skill.get("assessment") or sections.get(advisor_type) or sections["general"]
        return {
            advisor_type: assessment,
            "advisor_type": advisor_type,
            "assessment": assessment,
            "config_context_summary": config_context.get("summary"),
            "camp_profile": config_context.get("camp_profile"),
            "role_profile": config_context.get("role_profile"),
            "data_scope": config_context.get("data_scope") or [],
            "applied_config_refs": self._config_refs_for_agent(config_context, agent),
            "llm_text": llm_text,
            "rag_hits": rag_hits[:3],
            "tool_results": tool_results,
            "skill_results": skill_results,
        }

    def _aggregate_output(
        self,
        scenario: str,
        project: workbench_models.DealOpportunityProject,
        payload: dict[str, Any],
        agent_outputs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if scenario == "vendor_assessment":
            sections = self._vendor_default_sections(project, float(project.expected_amount or 1000000), None)
            result: dict[str, Any] = {
                "technical": sections["technical"],
                "delivery": sections["delivery"],
                "finance": sections["finance"],
                "legal": sections["legal"],
                "sales": sections["sales"],
                "executive": sections["executive"],
            }
            for item in agent_outputs:
                output = item.get("output") or {}
                advisor_type = item.get("advisor_type") or output.get("advisor_type")
                if advisor_type in result:
                    result[advisor_type] = output.get(advisor_type) or output.get("assessment") or result[advisor_type]
            result["agent_outputs"] = agent_outputs
            result["llm_text"] = "\n".join((item.get("output") or {}).get("llm_text") or "" for item in agent_outputs).strip()
            primary_item = self._primary_agent_output(agent_outputs)
            primary_output = (primary_item or {}).get("output") or {}
            result["primary_agent"] = self._agent_summary(primary_item)
            result["primary_decision"] = (
                primary_output.get("decision")
                or primary_output.get("executive")
                or primary_output.get("assessment")
            )
            result["vendor_checklist"] = self._vendor_checklist(result)
            result["recommended_reply"] = self._vendor_recommended_reply(project, payload, result)
            result["bottom_lines"] = self._vendor_bottom_lines(result)
            result["concession_path"] = [
                {"step": 1, "give": "小幅价格或周期让步", "exchange": "同步收敛一期范围"},
                {"step": 2, "give": "增加资源投入", "exchange": "甲方确认接口人、验收口径和付款节点"},
            ]
            result["risk_redlines"] = self._vendor_risk_redlines(result)
            result["approval_required"] = True
            result["applied_config_refs"] = self._collect_applied_config_refs(agent_outputs)
            result["schema_validation"] = self._aggregate_schema_validation(agent_outputs)
            result["structured_llm_json"] = self._aggregate_structured_llm_json(agent_outputs)
            return result

        if scenario == "pressure_test":
            primary_item = self._primary_agent_output(agent_outputs) or (agent_outputs[0] if agent_outputs else {})
            primary = dict((primary_item.get("output") if primary_item else {}) or {})
            primary["agent_outputs"] = agent_outputs
            primary["primary_agent"] = self._agent_summary(primary_item)
            primary["primary_action"] = primary.get("buyer_action") or primary.get("pressure_level")
            primary["buyer_message"] = primary.get("buyer_message") or primary.get("buyer_action") or self._buyer_message(project, payload)
            primary["buyer_stance"] = primary.get("buyer_stance") or self._buyer_stance(primary, payload)
            primary["acceptance_conditions"] = primary.get("acceptance_conditions") or []
            primary["applied_config_refs"] = primary.get("applied_config_refs") or self._collect_applied_config_refs(agent_outputs)
            return primary

        if scenario == "decision_report":
            primary_item = agent_outputs[0] if agent_outputs else {}
            primary = dict((primary_item.get("output") if primary_item else {}) or {})
            primary["agent_outputs"] = agent_outputs
            primary["primary_agent"] = self._agent_summary(primary_item)
            primary["primary_decision"] = primary.get("decision")
            primary["final_result"] = primary.get("final_result") or primary.get("decision")
            primary["applied_config_refs"] = primary.get("applied_config_refs") or self._collect_applied_config_refs(agent_outputs)
            return primary

        return {"agent_outputs": agent_outputs, "payload": payload}

    @staticmethod
    def _collect_applied_config_refs(agent_outputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[tuple[str, Any]] = set()
        refs: list[dict[str, Any]] = []
        for item in agent_outputs:
            output = item.get("output") or {}
            for ref in output.get("applied_config_refs") or []:
                key = (DealAgentRuntime._ref_resource(ref), ref.get("id"))
                if key in seen:
                    continue
                seen.add(key)
                refs.append(ref)
        return refs[:50]

    @staticmethod
    def _aggregate_schema_validation(agent_outputs: list[dict[str, Any]]) -> dict[str, Any] | None:
        items: list[dict[str, Any]] = []
        for item in agent_outputs:
            output = item.get("output") or {}
            validation = output.get("schema_validation")
            if not isinstance(validation, dict):
                continue
            items.append(
                {
                    "agent_id": item.get("agent_id"),
                    "agent_name": item.get("agent_name"),
                    "advisor_type": item.get("advisor_type") or output.get("advisor_type"),
                    "schema_validation": validation,
                }
            )
        if not items:
            return None
        if len(items) == 1:
            return dict(items[0]["schema_validation"])
        missing_fields: list[str] = []
        for item in items:
            missing_fields.extend(item["schema_validation"].get("missing_fields") or [])
        return {
            "valid": all(bool(item["schema_validation"].get("valid")) for item in items),
            "agent_validations": items,
            "missing_fields": sorted(set(missing_fields)),
        }

    @staticmethod
    def _aggregate_structured_llm_json(agent_outputs: list[dict[str, Any]]) -> Any:
        items: list[dict[str, Any]] = []
        for item in agent_outputs:
            output = item.get("output") or {}
            value = output.get("structured_llm_json")
            if value is None and isinstance(output.get("schema_validation"), dict):
                value = output["schema_validation"].get("parsed_json")
            if value is None:
                continue
            items.append(
                {
                    "agent_id": item.get("agent_id"),
                    "agent_name": item.get("agent_name"),
                    "advisor_type": item.get("advisor_type") or output.get("advisor_type"),
                    "structured_llm_json": value,
                }
            )
        if not items:
            return None
        if len(items) == 1:
            return items[0]["structured_llm_json"]
        return items

    @staticmethod
    def _vendor_checklist(result: dict[str, Any]) -> list[str]:
        return [
            f"技术边界：{result.get('technical')}",
            f"交付边界：{result.get('delivery')}",
            f"财务底线：{result.get('finance')}",
            f"法务红线：{result.get('legal')}",
            f"销售策略：{result.get('sales')}",
            f"主 Agent 判断：{result.get('primary_decision')}",
        ]

    @staticmethod
    def _vendor_bottom_lines(result: dict[str, Any]) -> list[str]:
        finance = result.get("finance") or {}
        delivery = result.get("delivery") or {}
        return [
            finance.get("suggestion") if isinstance(finance, dict) else "报价不得低于成本和毛利底线",
            delivery.get("risk") if isinstance(delivery, dict) else "周期压缩必须同步收敛范围",
            "付款、验收、范围三类条件必须写入正式沟通",
        ]

    @staticmethod
    def _vendor_risk_redlines(result: dict[str, Any]) -> list[str]:
        legal = result.get("legal") or {}
        if isinstance(legal, dict) and legal.get("redlines"):
            return legal["redlines"]
        return ["无限责任", "主观验收", "大额尾款长期账期", "免费扩范围"]

    @staticmethod
    def _vendor_recommended_reply(
        project: workbench_models.DealOpportunityProject,
        payload: dict[str, Any],
        result: dict[str, Any],
    ) -> str:
        instruction = payload.get("user_instruction")
        buyer_message = (
            payload.get("latest_buyer_message")
            or payload.get("buyer_feedback")
            or DealAgentRuntime._latest_conversation_content(payload, "buyer")
            or ""
        )
        previous_vendor_reply = payload.get("previous_vendor_reply") or DealAgentRuntime._latest_conversation_content(payload, "vendor")
        phase = payload.get("phase")
        if buyer_message and (phase in {"vendor_response", "vendor_revision"} or previous_vendor_reply):
            pressure_focus = DealAgentRuntime._buyer_pressure_focus(buyer_message)
            response_parts = [
                f"感谢贵方本轮反馈。针对贵方提出的{pressure_focus}，乙方可以继续配合细化方案，但需要把让步和边界同步写清。",
            ]
            if "报价" in pressure_focus or "价格" in pressure_focus:
                response_parts.append("关于报价，乙方可以拆分成本构成和交付投入说明；如需总价下探，需要同步收敛一期范围、降低非核心报表或接口深度，或调整付款节点。")
            if "周期" in pressure_focus:
                response_parts.append("关于周期，乙方可以优先保障 MVP 或核心链路上线；完整一期范围若仍要求压缩周期，需要贵方提供接口人、测试环境、ERP 配合窗口和快速确认机制。")
            if "范围" in pressure_focus:
                response_parts.append("关于范围，乙方建议先冻结一期清单，移动端、扩展报表、额外接口或新增流程可作为二期或变更项评估。")
            if "验收" in pressure_focus or "付款" in pressure_focus:
                response_parts.append("关于验收和付款，建议采用里程碑验收与分阶段付款，验收标准以功能清单、测试用例和缺陷等级为准，避免主观口径影响交付闭环。")
            response_parts.append("乙方愿意继续推进，但价格、周期、范围、验收、付款五类条件需要成组调整，避免单方面扩大乙方交付风险。")
            if previous_vendor_reply:
                response_parts.append("基于上一轮乙方回复，我们本轮重点补充回应贵方压力点，不再重复初始项目资料。")
            if instruction:
                response_parts.append(f"同时结合乙方内部要求：{instruction}")
            return "\n\n".join(response_parts)
        project_name = project.project_name or "该项目"
        base = (
            f"感谢贵方对{project_name}需求的说明。乙方可以继续推进方案和报价细化，"
            "但需要先确认一期范围、交付周期、验收标准和付款节点。"
            "如需价格或周期让步，我们建议同步调整范围边界或付款条件，确保交付质量和双方责任清晰。"
        )
        if instruction:
            return f"{base}\n\n已结合乙方内部要求：{instruction}"
        primary = result.get("primary_decision")
        return f"{base}\n\n乙方内部主 Agent 判断：{primary}" if primary else base

    @staticmethod
    def _latest_conversation_content(payload: dict[str, Any], camp: str) -> str:
        conversation = payload.get("conversation") or []
        if not isinstance(conversation, list):
            return ""
        for item in reversed(conversation):
            if isinstance(item, dict) and item.get("camp") == camp and item.get("content"):
                return str(item["content"])
        return ""

    @staticmethod
    def _buyer_pressure_focus(message: str) -> str:
        focus: list[str] = []
        unicode_rules = [
            ("\u62a5\u4ef7/\u4ef7\u683c", ["\u62a5\u4ef7", "\u4ef7\u683c", "\u964d\u4ef7", "\u9884\u7b97", "\u8d39\u7528", "\u6210\u672c", "\u4fbf\u5b9c"]),
            ("\u5468\u671f", ["\u5468\u671f", "\u5de5\u671f", "\u4e0a\u7ebf", "\u4ea4\u4ed8\u65f6\u95f4", "\u538b\u7f29", "\u5ef6\u671f"]),
            ("\u8303\u56f4", ["\u8303\u56f4", "\u8fb9\u754c", "\u65b0\u589e", "\u5305\u542b", "\u63a5\u53e3", "\u62a5\u8868", "\u79fb\u52a8\u7aef", "\u6269\u5c55"]),
            ("\u9a8c\u6536", ["\u9a8c\u6536", "\u6d4b\u8bd5", "\u901a\u8fc7", "\u7f3a\u9677", "\u6807\u51c6"]),
            ("\u4ed8\u6b3e", ["\u4ed8\u6b3e", "\u8d26\u671f", "\u5c3e\u6b3e", "\u9996\u4ed8\u6b3e", "\u56de\u6b3e"]),
            ("\u62a5\u4ef7\u8d28\u7591", ["\u4f9d\u636e", "\u89e3\u91ca", "\u4e3a\u4ec0\u4e48", "\u8d28\u7591", "\u540c\u7c7b", "\u4f9b\u5e94\u5546"]),
        ]
        for label, keywords in unicode_rules:
            if any(keyword in message for keyword in keywords):
                focus.append(label)
        if focus:
            return "\u3001".join(focus)
        rules = [
            ("报价/价格", ["报价", "价格", "降价", "预算", "费用", "成本", "便宜"]),
            ("周期", ["周期", "工期", "上线", "交付时间", "压缩", "延期"]),
            ("范围", ["范围", "边界", "新增", "包含", "接口", "报表", "移动端", "扩展"]),
            ("验收", ["验收", "测试", "通过", "缺陷", "标准"]),
            ("付款", ["付款", "账期", "尾款", "首付款", "回款"]),
            ("报价质疑", ["依据", "解释", "为什么", "质疑", "同类", "供应商"]),
        ]
        for label, keywords in rules:
            if any(keyword in message for keyword in keywords):
                focus.append(label)
        return "、".join(focus or ["合作条件"])

    @staticmethod
    def _buyer_message(project: workbench_models.DealOpportunityProject, payload: dict[str, Any]) -> str:
        vendor_reply = payload.get("last_vendor_reply") or "乙方当前回复"
        return (
            f"{project.customer_name or '甲方'}认为{vendor_reply}仍需进一步压实。"
            "请乙方继续解释报价依据，并在价格、周期、范围或付款条件上给出更明确的让步。"
        )

    @staticmethod
    def _buyer_stance(output: dict[str, Any], payload: dict[str, Any]) -> str:
        text = " ".join(
            str(item)
            for item in [
                output.get("buyer_message"),
                output.get("buyer_action"),
                output.get("llm_text"),
                payload.get("buyer_feedback"),
            ]
            if item
        )
        if any(keyword in text for keyword in ["接受", "认可", "可以签", "同意"]):
            return "accepted"
        if any(keyword in text for keyword in ["终止", "不再推进"]):
            return "terminated"
        if any(keyword in text for keyword in ["拒绝", "不接受"]):
            return "rejected"
        return "continue"

    @staticmethod
    def _primary_agent_output(agent_outputs: list[dict[str, Any]]) -> dict[str, Any] | None:
        return next((item for item in agent_outputs if item.get("is_primary") == 1), None)

    @staticmethod
    def _agent_summary(agent_output: dict[str, Any] | None) -> dict[str, Any] | None:
        if not agent_output:
            return None
        return {
            "agent_id": agent_output.get("agent_id"),
            "agent_name": agent_output.get("agent_name"),
            "agent_type": agent_output.get("agent_type"),
            "advisor_type": agent_output.get("advisor_type"),
            "is_primary": agent_output.get("is_primary"),
        }
