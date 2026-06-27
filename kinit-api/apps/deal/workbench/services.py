#!/usr/bin/python
# -*- coding: utf-8 -*-

from typing import Any

from sqlalchemy import false, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_runtime import DealAgentRuntime
from apps.deal.common.registry import WORKBENCH_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService
from apps.deal.workbench import models


class DealWorkbenchService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, WORKBENCH_RESOURCE_SPECS)
        self.runtime = DealAgentRuntime(db)

    async def _get_project(self, project_id: int) -> models.DealOpportunityProject:
        project = await self.db.get(models.DealOpportunityProject, project_id)
        if project is None or project.is_delete:
            raise ValueError("项目不存在")
        return project

    async def _project_payload(self, project_id: int) -> dict[str, Any]:
        return self.serialize(await self._get_project(project_id))

    async def _set_project_stage(self, project_id: int, stage: str) -> None:
        project = await self._get_project(project_id)
        project.project_stage = stage
        await self.db.flush()

    async def _serialize_fresh(self, row: Any) -> dict[str, Any]:
        await self.db.flush()
        await self.db.refresh(row)
        return self.serialize(row)

    @staticmethod
    def _stage_from_round_result(round_result: str | None) -> str:
        mapping = {
            "buyer_accepted": "accepted",
            "buyer_rejected": "rejected",
            "buyer_terminated": "terminated",
            "vendor_stopped": "terminated",
            "judge_stopped": "terminated",
        }
        return mapping.get(round_result or "", "negotiating")

    async def run_vendor_assessment(
        self,
        project_id: int,
        payload: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        await self._project_payload(project_id)
        runtime_result = await self.runtime.run_scenario(project_id, "vendor_assessment", payload, user_id, False)
        await self._set_project_stage(project_id, "negotiating")
        result = runtime_result.get("output") or {}
        assessment = models.DealVendorInitialAssessment(
            project_id=project_id,
            technical_result_json=result.get("technical"),
            delivery_result_json=result.get("delivery"),
            finance_result_json=result.get("finance"),
            legal_result_json=result.get("legal"),
            sales_result_json=result.get("sales"),
            executive_result_json=result.get("executive"),
            overall_score=(result.get("executive") or {}).get("score"),
            assessment_status="succeeded",
            creator_id=user_id,
            modifier_id=user_id,
        )
        self.db.add(assessment)
        await self.db.flush()
        await self._trace(
            project_id,
            (runtime_result.get("run") or {}).get("id"),
            "vendor_assessment",
            "乙方多顾问初评完成",
            "deal_vendor_initial_assessment",
            assessment.id,
            user_id,
        )
        assessment_data = await self._serialize_fresh(assessment)
        return {"task": runtime_result.get("run"), "assessment": assessment_data, "events": runtime_result.get("events")}

    async def run_pressure_test(
        self,
        project_id: int,
        payload: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        await self._project_payload(project_id)
        runtime_result = await self.runtime.run_scenario(project_id, "pressure_test", payload, user_id, False)
        await self._set_project_stage(project_id, "negotiating")
        result = runtime_result.get("output") or {}
        pressure = models.DealBuyerPressureTest(
            project_id=project_id,
            buyer_profile_template_id=payload.get("buyer_profile_template_id"),
            pressure_types_json=payload.get("pressure_types_json")
            or ["price", "schedule", "scope", "acceptance", "payment", "challenge"],
            pressure_result_json=result,
            risk_level=result.get("pressure_level"),
            test_status="succeeded",
            creator_id=user_id,
            modifier_id=user_id,
        )
        self.db.add(pressure)
        await self.db.flush()
        await self._trace(
            project_id,
            (runtime_result.get("run") or {}).get("id"),
            "pressure_test",
            "甲方压力测试完成",
            "deal_buyer_pressure_test",
            pressure.id,
            user_id,
        )
        pressure_data = await self._serialize_fresh(pressure)
        return {"task": runtime_result.get("run"), "pressureTest": pressure_data, "events": runtime_result.get("events")}

    async def create_intervention(
        self,
        project_id: int,
        payload: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        data = self.clean_payload(
            models.DealUserIntervention,
            {**payload, "project_id": project_id, "operator_id": user_id},
            user_id=user_id,
        )
        intervention = models.DealUserIntervention(**data)
        self.db.add(intervention)
        await self.db.flush()
        await self._trace(
            project_id,
            None,
            "user_intervention",
            "用户介入并修改策略或底线",
            "deal_user_intervention",
            intervention.id,
            user_id,
        )
        data = await self._serialize_fresh(intervention)
        return data

    async def create_round(
        self,
        project_id: int,
        payload: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        data = self.clean_payload(models.DealConfrontationRound, {**payload, "project_id": project_id}, user_id=user_id)
        if not data.get("round_no"):
            count = (
                await self.db.execute(
                    select(func.count()).select_from(models.DealConfrontationRound).where(
                        models.DealConfrontationRound.project_id == project_id,
                        models.DealConfrontationRound.is_delete == false(),
                    )
                )
            ).scalar_one()
            data["round_no"] = count + 1
        row = models.DealConfrontationRound(**data)
        self.db.add(row)
        await self.db.flush()
        await self._set_project_stage(project_id, self._stage_from_round_result(row.round_result))
        await self._trace(
            project_id,
            None,
            "round",
            f"保存第 {row.round_no} 轮对抗",
            "deal_confrontation_round",
            row.id,
            user_id,
            round_id=row.id,
        )
        data = await self._serialize_fresh(row)
        return data

    async def generate_decision_report(
        self,
        project_id: int,
        payload: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        await self._project_payload(project_id)
        runtime_result = await self.runtime.run_scenario(project_id, "decision_report", payload, user_id, False)
        await self._set_project_stage(project_id, "reported")
        result = runtime_result.get("output") or {}
        report = models.DealIntakeDecisionReport(
            project_id=project_id,
            decision=result.get("decision") or "conditional_accept",
            decision_score=result.get("decision_score"),
            pricing_strategy_json=result.get("pricing_strategy"),
            concession_path_json=result.get("concession_path"),
            risk_redlines_json=result.get("risk_redlines"),
            communication_summary=result.get("communication_summary"),
            report_ref=f"minio://deal-war-room/reports/project-{project_id}/decision-report-runtime.json",
            creator_id=user_id,
            modifier_id=user_id,
        )
        self.db.add(report)
        await self.db.flush()
        await self._trace(
            project_id,
            (runtime_result.get("run") or {}).get("id"),
            "decision_report",
            "裁判复盘生成接单决策报告",
            "deal_intake_decision_report",
            report.id,
            user_id,
        )
        report_data = await self._serialize_fresh(report)
        return {"task": runtime_result.get("run"), "report": report_data, "events": runtime_result.get("events")}

    async def summary(self, project_id: int) -> dict[str, Any]:
        project = await self._project_payload(project_id)
        tables = {
            "baseline": models.DealSolutionBaseline,
            "assessments": models.DealVendorInitialAssessment,
            "pressureTests": models.DealBuyerPressureTest,
            "interventions": models.DealUserIntervention,
            "rounds": models.DealConfrontationRound,
            "finalScripts": models.DealFinalCommunicationScript,
            "decisionReports": models.DealIntakeDecisionReport,
            "tasks": models.DealAgentRunTask,
            "events": models.DealAgentRunEvent,
            "ragRuns": models.DealRagRun,
            "traces": models.DealAgentTraceIndex,
        }
        data: dict[str, Any] = {"project": project}
        for key, model in tables.items():
            sql = select(model).where(model.is_delete == false())
            if hasattr(model, "project_id"):
                sql = sql.where(model.project_id == project_id)
            rows = (await self.db.scalars(sql.order_by(model.id.desc()).limit(30))).all()
            data[key] = [self.serialize(item) for item in rows]
        return data

    async def _trace(
        self,
        project_id: int,
        task_id: int | None,
        trace_type: str,
        summary: str,
        related_entity_type: str,
        related_entity_id: int,
        user_id: int | None,
        round_id: int | None = None,
    ) -> None:
        self.db.add(
            models.DealAgentTraceIndex(
                project_id=project_id,
                round_id=round_id,
                agent_run_task_id=task_id,
                trace_type=trace_type,
                summary=summary,
                mongo_ref=f"runtime:trace:{trace_type}:{project_id}:{related_entity_id}",
                related_entity_type=related_entity_type,
                related_entity_id=related_entity_id,
                creator_id=user_id,
                modifier_id=user_id,
            )
        )
