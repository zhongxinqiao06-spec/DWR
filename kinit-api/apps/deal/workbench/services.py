#!/usr/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
from typing import Any

from sqlalchemy import delete, false, func, select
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
        project = await self._get_project(project_id)
        await self.db.refresh(project)
        return self.serialize(project)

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
        tables = self._snapshot_tables()
        data: dict[str, Any] = {"project": project}
        for key, model in tables.items():
            sql = select(model).where(model.is_delete == false())
            if hasattr(model, "project_id"):
                sql = sql.where(model.project_id == project_id)
            rows = (await self.db.scalars(sql.order_by(model.id.desc()).limit(30))).all()
            data[key] = [self.serialize(item) for item in rows]
        return data

    async def list_archives(self, project_id: int) -> list[dict[str, Any]]:
        await self._project_payload(project_id)
        rows = (
            await self.db.scalars(
                select(models.DealWorkbenchArchive)
                .where(
                    models.DealWorkbenchArchive.project_id == project_id,
                    models.DealWorkbenchArchive.is_delete == false(),
                )
                .order_by(models.DealWorkbenchArchive.id.desc())
            )
        ).all()
        archives = []
        for row in rows:
            data = self.serialize(row)
            data.pop("snapshot_json", None)
            archives.append(data)
        return archives

    async def save_archive(
        self,
        project_id: int,
        payload: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any]:
        project = await self._get_project(project_id)
        snapshot = await self._build_archive_snapshot(project_id)
        row_counts = {
            key: len(value)
            for key, value in snapshot.items()
            if isinstance(value, list)
        }
        archive_name = (
            payload.get("archive_name")
            or payload.get("name")
            or f"{project.project_name} 存档 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        archive = models.DealWorkbenchArchive(
            project_id=project_id,
            archive_name=archive_name,
            archive_desc=payload.get("archive_desc") or payload.get("description"),
            project_stage=project.project_stage,
            snapshot_json=snapshot,
            row_counts_json=row_counts,
            archive_status="saved",
            creator_id=user_id,
            modifier_id=user_id,
        )
        self.db.add(archive)
        return await self._serialize_fresh(archive)

    async def load_archive(
        self,
        project_id: int,
        archive_id: int,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        await self._project_payload(project_id)
        archive = await self.db.get(models.DealWorkbenchArchive, archive_id)
        if archive is None or archive.is_delete or archive.project_id != project_id:
            raise ValueError("存档不存在")
        snapshot = archive.snapshot_json or {}
        await self._clear_workbench_state(project_id, include_baseline=True)
        await self._restore_archive_snapshot(project_id, snapshot, user_id)
        project = await self._get_project(project_id)
        project.project_stage = (
            (snapshot.get("project") or {}).get("project_stage")
            or archive.project_stage
            or "negotiating"
        )
        project.modifier_id = user_id
        await self.db.flush()
        return {
            "archive": self._archive_public_payload(archive),
            "summary": await self.summary(project_id),
        }

    async def reset_negotiation(self, project_id: int, user_id: int | None = None) -> dict[str, Any]:
        project = await self._get_project(project_id)
        await self._clear_workbench_state(project_id, include_baseline=False)
        project.project_stage = "draft"
        project.modifier_id = user_id
        await self.db.flush()
        return await self.summary(project_id)

    @staticmethod
    def _snapshot_tables() -> dict[str, type[Any]]:
        return {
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

    async def _build_archive_snapshot(self, project_id: int) -> dict[str, Any]:
        snapshot: dict[str, Any] = {"project": await self._project_payload(project_id)}
        for key, model in self._snapshot_tables().items():
            sql = select(model).where(model.is_delete == false())
            if hasattr(model, "project_id"):
                sql = sql.where(model.project_id == project_id)
            rows = (await self.db.scalars(sql.order_by(model.id.asc()))).all()
            snapshot[key] = [self.serialize(row) for row in rows]
        return snapshot

    async def _clear_workbench_state(self, project_id: int, include_baseline: bool) -> None:
        ordered_models = [
            models.DealAgentRunEvent,
            models.DealRagRun,
            models.DealAgentTraceIndex,
            models.DealVendorInitialAssessment,
            models.DealBuyerPressureTest,
            models.DealUserIntervention,
            models.DealConfrontationRound,
            models.DealFinalCommunicationScript,
            models.DealIntakeDecisionReport,
            models.DealAgentRunTask,
        ]
        if include_baseline:
            ordered_models.append(models.DealSolutionBaseline)
        for model in ordered_models:
            await self.db.execute(delete(model).where(model.project_id == project_id))
        await self.db.flush()

    async def _restore_archive_snapshot(
        self,
        project_id: int,
        snapshot: dict[str, Any],
        user_id: int | None,
    ) -> None:
        restore_order = [
            "baseline",
            "tasks",
            "events",
            "ragRuns",
            "assessments",
            "pressureTests",
            "interventions",
            "rounds",
            "finalScripts",
            "decisionReports",
            "traces",
        ]
        table_map = self._snapshot_tables()
        for key in restore_order:
            model = table_map[key]
            for row in snapshot.get(key) or []:
                data = self._restore_payload(model, row, project_id, user_id)
                self.db.add(model(**data))
        await self.db.flush()

    def _restore_payload(
        self,
        model: type[Any],
        row: dict[str, Any],
        project_id: int,
        user_id: int | None,
    ) -> dict[str, Any]:
        columns = self.columns(model)
        payload = {
            key: self._restore_value(key, value)
            for key, value in row.items()
            if key in columns
        }
        if "project_id" in columns:
            payload["project_id"] = project_id
        if user_id and "modifier_id" in columns:
            payload["modifier_id"] = user_id
        return payload

    @staticmethod
    def _restore_value(key: str, value: Any) -> Any:
        if value is None:
            return None
        date_keys = {
            "create_datetime",
            "update_datetime",
            "delete_datetime",
            "started_at",
            "finished_at",
            "happened_at",
        }
        if key in date_keys and isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return value
        return value

    def _archive_public_payload(self, archive: models.DealWorkbenchArchive) -> dict[str, Any]:
        data = self.serialize(archive)
        data.pop("snapshot_json", None)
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
