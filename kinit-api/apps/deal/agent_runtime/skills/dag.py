#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any


ALLOWED_NODE_TYPES = {"llm", "rag", "mcp_tool", "skill", "condition", "human_gate", "output"}


class SkillDagError(ValueError):
    pass


class SkillDagService:
    def validate(self, graph: dict[str, Any]) -> dict[str, Any]:
        nodes = graph.get("nodes") or []
        edges = graph.get("edges") or []
        if not isinstance(nodes, list) or not nodes:
            raise SkillDagError("SkillDAG 至少需要一个节点")
        node_ids = set()
        for node in nodes:
            node_id = node.get("id")
            node_type = node.get("type")
            if not node_id:
                raise SkillDagError("SkillDAG 节点缺少 id")
            if node_type not in ALLOWED_NODE_TYPES:
                raise SkillDagError(f"SkillDAG 节点类型不支持: {node_type}")
            node_ids.add(node_id)

        adjacency = {node_id: [] for node_id in node_ids}
        indegree = {node_id: 0 for node_id in node_ids}
        for edge in edges:
            source = edge.get("from") or edge.get("source")
            target = edge.get("to") or edge.get("target")
            if source not in node_ids or target not in node_ids:
                raise SkillDagError("SkillDAG 边引用了不存在的节点")
            adjacency[source].append(target)
            indegree[target] += 1

        queue = [node_id for node_id, degree in indegree.items() if degree == 0]
        visited = 0
        while queue:
            current = queue.pop(0)
            visited += 1
            for target in adjacency[current]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    queue.append(target)
        if visited != len(node_ids):
            raise SkillDagError("SkillDAG 存在循环依赖")
        return graph

    def ordered_nodes(self, graph: dict[str, Any]) -> list[dict[str, Any]]:
        self.validate(graph)
        nodes = {node["id"]: node for node in graph["nodes"]}
        edges = graph.get("edges") or []
        adjacency = {node_id: [] for node_id in nodes}
        indegree = {node_id: 0 for node_id in nodes}
        for edge in edges:
            source = edge.get("from") or edge.get("source")
            target = edge.get("to") or edge.get("target")
            adjacency[source].append(target)
            indegree[target] += 1
        queue = [node_id for node_id, degree in indegree.items() if degree == 0]
        ordered: list[dict[str, Any]] = []
        while queue:
            current = queue.pop(0)
            ordered.append(nodes[current])
            for target in adjacency[current]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    queue.append(target)
        return ordered

    @staticmethod
    def default_graph(scenario: str) -> dict[str, Any]:
        if scenario == "pressure_test":
            return {
                "nodes": [
                    {"id": "rag_context", "type": "rag", "label": "检索项目与历史上下文"},
                    {"id": "buyer_pressure", "type": "mcp_tool", "tool_code": "sales_concession_match", "label": "匹配让步策略"},
                    {"id": "llm_pressure", "type": "llm", "label": "生成甲方压力动作"},
                    {"id": "structured_output", "type": "output", "label": "结构化压力测试结果"},
                ],
                "edges": [
                    {"from": "rag_context", "to": "buyer_pressure"},
                    {"from": "buyer_pressure", "to": "llm_pressure"},
                    {"from": "llm_pressure", "to": "structured_output"},
                ],
            }
        if scenario == "decision_report":
            return {
                "nodes": [
                    {"id": "rag_context", "type": "rag", "label": "检索复盘上下文"},
                    {"id": "legal_check", "type": "mcp_tool", "tool_code": "legal_redline_check", "label": "检查法务红线"},
                    {"id": "llm_review", "type": "llm", "label": "生成接单决策"},
                    {"id": "structured_output", "type": "output", "label": "结构化决策报告"},
                ],
                "edges": [
                    {"from": "rag_context", "to": "legal_check"},
                    {"from": "legal_check", "to": "llm_review"},
                    {"from": "llm_review", "to": "structured_output"},
                ],
            }
        return {
            "nodes": [
                {"id": "rag_context", "type": "rag", "label": "检索项目上下文"},
                {"id": "cost_calc", "type": "mcp_tool", "tool_code": "cost_pricing_calc", "label": "计算成本报价"},
                {"id": "llm_assessment", "type": "llm", "label": "生成乙方初评"},
                {"id": "structured_output", "type": "output", "label": "结构化初评结果"},
            ],
            "edges": [
                {"from": "rag_context", "to": "cost_calc"},
                {"from": "cost_calc", "to": "llm_assessment"},
                {"from": "llm_assessment", "to": "structured_output"},
            ],
        }
