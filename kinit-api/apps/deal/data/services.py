#!/usr/bin/python
# -*- coding: utf-8 -*-

import asyncio
import hashlib
import io
import os
import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any
from urllib.parse import quote_plus

import httpx
from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from apps.deal.common.registry import DATA_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService
from apps.deal.data import models as data_models


class DealDataService(DealCrudService):
    REQUIREMENT_MAX_UPLOAD_SIZE = 20 * 1024 * 1024
    REQUIREMENT_SECTION_HEADINGS = (
        "项目概述",
        "项目简介",
        "项目背景",
        "建设背景",
        "需求概述",
        "需求摘要",
        "采购内容",
        "建设内容",
        "业务场景",
        "应用场景",
        "需求范围",
        "建设范围",
        "项目范围",
        "服务范围",
        "功能需求",
        "技术要求",
        "痛点",
        "问题",
        "现状问题",
        "挑战",
        "难点",
        "预算",
        "最高限价",
        "联系人",
    )

    def __init__(self, db: AsyncSession):
        super().__init__(db, DATA_RESOURCE_SPECS)

    async def parse_requirement_file(self, file: UploadFile) -> dict[str, Any]:
        filename = file.filename or ""
        suffix = os.path.splitext(filename)[1].lower()
        content_type = (file.content_type or "").lower()
        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="上传文件不能为空")
        if len(file_bytes) > self.REQUIREMENT_MAX_UPLOAD_SIZE:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="上传文件不能超过 20MB")

        parser_type, text = self._extract_requirement_document_text(file_bytes, suffix, content_type)
        normalized_text = self._normalize_document_text(text)
        if not normalized_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="未解析到可用文本，请确认 PDF 不是扫描件或图片版文件",
            )

        fields = self._extract_requirement_fields(normalized_text, filename)
        return {
            "filename": filename,
            "content_type": content_type,
            "parser_type": parser_type,
            "text_length": len(normalized_text),
            "fields": fields,
            "raw_text": normalized_text[:12000],
        }

    @classmethod
    def _extract_requirement_document_text(
        cls,
        file_bytes: bytes,
        suffix: str,
        content_type: str,
    ) -> tuple[str, str]:
        if suffix == ".pdf" or content_type == "application/pdf":
            return "pdf", cls._extract_pdf_text(file_bytes)
        if (
            suffix == ".docx"
            or content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ):
            return "docx", cls._extract_docx_text(file_bytes)
        if suffix == ".doc" or content_type == "application/msword":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="暂不支持旧版 .doc 文件，请另存为 .docx 后上传",
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅支持 Word(docx) 或 PDF 文件")

    @staticmethod
    def _extract_docx_text(file_bytes: bytes) -> str:
        try:
            from docx import Document
        except ImportError as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="后端缺少 python-docx 依赖，无法解析 Word 文件",
            ) from exc

        try:
            document = Document(io.BytesIO(file_bytes))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Word 文件解析失败") from exc

        lines: list[str] = []
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if text:
                lines.append(text)
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
                if cells:
                    lines.append(" | ".join(cells))
        return "\n".join(lines)

    @staticmethod
    def _extract_pdf_text(file_bytes: bytes) -> str:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="后端缺少 pypdf 依赖，无法解析 PDF 文件",
            ) from exc

        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            if reader.is_encrypted:
                reader.decrypt("")
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PDF 文件读取失败") from exc

        pages: list[str] = []
        for page in reader.pages[:80]:
            try:
                page_text = page.extract_text() or ""
            except Exception:
                page_text = ""
            if page_text.strip():
                pages.append(page_text)
        return "\n".join(pages)

    @classmethod
    def _extract_requirement_fields(cls, text: str, filename: str = "") -> dict[str, Any]:
        lines = cls._document_lines(text)
        buyer_name = cls._extract_labeled_value(
            lines,
            ("甲方名称", "甲方", "采购人", "招标人", "客户名称", "买方", "业主单位", "建设单位"),
            max_len=160,
        )
        requirement_title = cls._extract_labeled_value(
            lines,
            ("需求标题", "项目名称", "招标项目名称", "采购项目名称", "标题"),
            max_len=200,
        ) or cls._guess_title(lines, filename)
        requirement_code = cls._extract_labeled_value(
            lines,
            ("需求编号", "项目编号", "招标编号", "采购编号", "项目代码"),
            max_len=80,
        )
        business_scenario = cls._extract_labeled_value(
            lines,
            ("业务场景", "应用场景", "建设背景", "项目背景", "业务背景"),
            max_len=160,
        ) or cls._extract_section_text(lines, ("业务场景", "应用场景", "建设背景", "项目背景"), 160)
        budget_range = cls._extract_labeled_value(
            lines,
            ("预算范围", "预算金额", "项目预算", "最高限价", "控制价", "采购预算"),
            max_len=80,
        ) or cls._guess_budget(text)
        summary = cls._extract_labeled_value(
            lines,
            ("需求摘要", "需求概述", "项目概述", "项目简介", "建设内容", "采购内容"),
            max_len=600,
        ) or cls._extract_section_text(lines, ("需求摘要", "需求概述", "项目概述", "项目简介", "建设内容", "采购内容"), 600)
        if not summary:
            summary = re.sub(r"\s+", " ", text).strip()[:600]

        scope_json = cls._extract_section_items(
            lines,
            ("需求范围", "建设范围", "项目范围", "服务范围", "功能需求", "技术要求", "采购内容", "建设内容"),
            limit=10,
        ) or cls._extract_keyword_lines(lines, ("需", "功能", "支持", "实现", "建设", "服务"), limit=8)
        pain_points_json = cls._extract_section_items(
            lines,
            ("痛点", "问题", "现状问题", "挑战", "难点"),
            limit=8,
        ) or cls._extract_keyword_lines(lines, ("痛点", "问题", "风险", "难点", "不足", "瓶颈"), limit=6)
        stakeholders_json = cls._extract_stakeholders(lines, buyer_name)
        tags_json = cls._extract_requirement_tags(text, buyer_name, budget_range)

        return cls._compact_fields(
            {
                "requirement_code": requirement_code,
                "requirement_title": requirement_title,
                "buyer_name": buyer_name,
                "business_scenario": business_scenario,
                "budget_range": budget_range,
                "priority": cls._guess_priority(text),
                "summary": summary,
                "scope_json": scope_json,
                "pain_points_json": pain_points_json,
                "stakeholders_json": stakeholders_json,
                "tags_json": tags_json,
            }
        )

    @staticmethod
    def _normalize_document_text(value: str) -> str:
        text = str(value or "").replace("\r", "\n").replace("\u3000", " ")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @classmethod
    def _document_lines(cls, text: str) -> list[str]:
        lines = []
        for line in re.split(r"[\n\f]+", text):
            cleaned = cls._clean_extracted_value(line, max_len=500)
            if cleaned:
                lines.append(cleaned)
        return lines

    @classmethod
    def _extract_labeled_value(
        cls,
        lines: list[str],
        labels: tuple[str, ...],
        max_len: int = 200,
    ) -> str:
        if not lines:
            return ""
        label_group = "|".join(re.escape(label) for label in labels)
        direct_pattern = re.compile(rf"^(?:{label_group})\s*(?:[:：|｜]\s*|\s+)(.+)$")
        for index, line in enumerate(lines):
            match = direct_pattern.search(line)
            if match:
                return cls._clean_extracted_value(match.group(1), max_len=max_len)
            parts = [part.strip() for part in re.split(r"\s*[|｜]\s*", line) if part.strip()]
            if len(parts) >= 2 and parts[0].rstrip(":：") in labels:
                return cls._clean_extracted_value(parts[1], max_len=max_len)
            if line.rstrip(":：") in labels and index + 1 < len(lines):
                return cls._clean_extracted_value(lines[index + 1], max_len=max_len)
        return ""

    @classmethod
    def _extract_section_text(cls, lines: list[str], headings: tuple[str, ...], max_len: int) -> str:
        items = cls._extract_section_items(lines, headings, limit=5)
        return "；".join(items)[:max_len]

    @classmethod
    def _extract_section_items(cls, lines: list[str], headings: tuple[str, ...], limit: int = 8) -> list[str]:
        for index, line in enumerate(lines):
            inline_value = cls._extract_labeled_value([line], headings, max_len=500)
            if inline_value:
                return cls._unique_limited(cls._split_inline_items(inline_value), limit)
            if not cls._matches_heading(line, headings):
                continue

            collected: list[str] = []
            for next_line in lines[index + 1 : index + 18]:
                if cls._looks_like_any_heading(next_line) and collected:
                    break
                cleaned = cls._strip_bullet(next_line)
                if cleaned and not cls._matches_heading(cleaned, headings):
                    collected.extend(cls._split_inline_items(cleaned))
                if len(collected) >= limit:
                    break
            if collected:
                return cls._unique_limited(collected, limit)
        return []

    @classmethod
    def _extract_keyword_lines(cls, lines: list[str], keywords: tuple[str, ...], limit: int) -> list[str]:
        candidates = []
        for line in lines:
            cleaned = cls._strip_bullet(line)
            if 8 <= len(cleaned) <= 180 and any(keyword in cleaned for keyword in keywords):
                candidates.append(cleaned)
        return cls._unique_limited(candidates, limit)

    @classmethod
    def _extract_stakeholders(cls, lines: list[str], buyer_name: str) -> list[dict[str, str]]:
        stakeholders: list[dict[str, str]] = []
        if buyer_name:
            stakeholders.append({"role": "甲方", "name": buyer_name, "influence": "高"})
        contact = cls._extract_labeled_value(lines, ("联系人", "项目负责人", "业务负责人", "采购联系人"), max_len=80)
        if contact and contact != buyer_name:
            stakeholders.append({"role": "联系人", "name": contact, "influence": "中"})
        return stakeholders

    @staticmethod
    def _extract_requirement_tags(text: str, buyer_name: str = "", budget_range: str = "") -> list[str]:
        lower_text = text.lower()
        candidates = (
            "招标",
            "投标",
            "采购",
            "预算",
            "数字化",
            "系统集成",
            "平台",
            "数据",
            "数据治理",
            "数据中台",
            "运维",
            "安全",
            "AI",
            "大模型",
            "知识库",
            "CRM",
            "ERP",
            "BI",
            "SaaS",
            "私有化",
            "国产化",
        )
        tags = [tag for tag in candidates if tag in text or tag.lower() in lower_text]
        if buyer_name:
            tags.insert(0, buyer_name)
        if budget_range and "预算" not in tags:
            tags.append("预算")
        return DealDataService._unique_limited(tags, 10, max_len=40)

    @staticmethod
    def _guess_priority(text: str) -> str:
        if any(word in text for word in ("高优先级", "紧急", "必须", "关键", "核心", "立即", "上线期限")):
            return "high"
        if any(word in text for word in ("低优先级", "可选", "后续", "非关键", "可暂缓")):
            return "low"
        return ""

    @staticmethod
    def _guess_budget(text: str) -> str:
        match = re.search(
            r"(?:预算|最高限价|控制价|金额)[^。\n]{0,30}?([0-9][0-9,，.]*\s*(?:万元|亿元|元|万|亿))",
            text,
        )
        return match.group(1).replace("，", ",") if match else ""

    @classmethod
    def _guess_title(cls, lines: list[str], filename: str = "") -> str:
        ignored = ("目录", "声明", "保密", "版本", "修订记录")
        for line in lines[:30]:
            candidate = cls._strip_bullet(line)
            if 4 <= len(candidate) <= 120 and not candidate.endswith((":", "：")):
                if not any(word in candidate for word in ignored):
                    return candidate[:200]
        fallback = os.path.splitext(filename or "")[0].strip()
        return fallback[:200]

    @staticmethod
    def _matches_heading(line: str, headings: tuple[str, ...]) -> bool:
        normalized = re.sub(r"^[一二三四五六七八九十\d]+[、.．)\s]+", "", line).strip()
        normalized = normalized.rstrip(":：")
        return normalized in headings

    @classmethod
    def _looks_like_any_heading(cls, line: str) -> bool:
        if len(line) > 36:
            return False
        if line.endswith((":", "：")):
            return True
        return cls._matches_heading(line, cls.REQUIREMENT_SECTION_HEADINGS)

    @staticmethod
    def _split_inline_items(value: str) -> list[str]:
        items = re.split(r"[;；]\s*|(?:\s+[0-9]+[、.)]\s*)", value)
        return [item.strip() for item in items if item and item.strip()]

    @classmethod
    def _strip_bullet(cls, value: str) -> str:
        text = re.sub(r"^\s*(?:[-*•●○]|[0-9]+[、.)]|[一二三四五六七八九十]+[、.．])\s*", "", str(value or ""))
        return cls._clean_extracted_value(text, max_len=500)

    @staticmethod
    def _clean_extracted_value(value: Any, max_len: int = 200) -> str:
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        text = text.strip(" \t\r\n:-—-")
        return text[:max_len]

    @staticmethod
    def _unique_limited(items: list[Any], limit: int, max_len: int = 120) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for item in items:
            cleaned = DealDataService._clean_extracted_value(item, max_len=max_len)
            key = cleaned.lower()
            if cleaned and key not in seen:
                result.append(cleaned)
                seen.add(key)
            if len(result) >= limit:
                break
        return result

    @staticmethod
    def _compact_fields(fields: dict[str, Any]) -> dict[str, Any]:
        compacted: dict[str, Any] = {}
        for key, value in fields.items():
            if value is None or value == "" or value == [] or value == {}:
                continue
            compacted[key] = value
        return compacted

    async def mining_search(self, data: dict[str, Any], user_id: int | None = None) -> dict[str, Any]:
        buyer_keyword = str(data.get("buyer_keyword") or data.get("keyword") or "").strip()
        if not buyer_keyword:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="甲方关键词不能为空")

        result_limit = self._bounded_int(data.get("result_limit") or data.get("limit"), 5, 1, 20)
        crawl_depth = self._bounded_int(data.get("crawl_depth"), 1, 0, 3)
        search_scope = str(data.get("search_scope") or "all")
        use_model_extract = 1 if data.get("use_model_extract") else 0
        provider = str(data.get("provider") or self._default_search_provider()).strip().lower()
        now = datetime.now()
        run_id = uuid.uuid4().hex[:16]

        task = data_models.DealCrawlerMiningTask(
            source_id=0,
            task_name=f"甲方搜索-{buyer_keyword}-{now.strftime('%Y%m%d%H%M')}",
            keywords_json=[buyer_keyword],
            buyer_keyword=buyer_keyword,
            search_scope=search_scope,
            provider=provider,
            crawl_depth=crawl_depth,
            use_model_extract=use_model_extract,
            schedule_type="manual",
            task_status="running",
            last_run_at=now,
        )
        self._stamp_creator(task, user_id)
        self.db.add(task)
        await self.db.flush()

        degraded = False
        degraded_message = ""
        try:
            search_results, degraded, degraded_message = await self._collect_search_results(
                buyer_keyword=buyer_keyword,
                search_scope=search_scope,
                provider=provider,
                result_limit=result_limit,
                manual_urls=data.get("manual_urls"),
            )
            result_rows = []
            intel_rows = []
            for index, item in enumerate(search_results[:result_limit], start=1):
                summary = self._clean_text(item.get("summary") or item.get("content") or item.get("snippet") or "")
                url = str(item.get("url") or item.get("source_url") or "")
                title = str(item.get("title") or url or f"{buyer_keyword} 搜索结果 {index}")[:240]
                extracted = self._extract_buyer_intel(
                    buyer_keyword=buyer_keyword,
                    title=title,
                    summary=summary,
                    url=url,
                    use_model_extract=use_model_extract,
                )
                content_hash = hashlib.sha256(f"{url}|{title}|{summary}".encode("utf-8")).hexdigest()
                result = data_models.DealCrawlerResult(
                    task_id=task.id,
                    buyer_keyword=buyer_keyword,
                    source_category=extracted["info_type"],
                    title=title,
                    url=url,
                    publish_time=item.get("publish_time"),
                    content_hash=content_hash,
                    summary=summary,
                    content_markdown=item.get("content_markdown") or summary,
                    extracted_json=extracted,
                    confidence_score=Decimal("0.6500") if not degraded else Decimal("0.3000"),
                    ingest_status="collected",
                    raw_ref=item.get("raw_ref"),
                    matched_tags_json=[buyer_keyword, search_scope, extracted["info_type"]],
                    sort=index,
                )
                self._stamp_creator(result, user_id)
                self.db.add(result)
                result_rows.append(result)

                intel = data_models.DealBuyerIntelRecord(
                    task_id=task.id,
                    buyer_keyword=buyer_keyword,
                    company_name=extracted.get("company_name") or buyer_keyword,
                    info_type=extracted["info_type"],
                    title=title,
                    source_url=url,
                    publish_time=item.get("publish_time"),
                    summary=summary,
                    extracted_json=extracted,
                    confidence_score=result.confidence_score,
                    evidence_json=[{"title": title, "url": url, "summary": summary[:300]}],
                    sort=index,
                )
                self._stamp_creator(intel, user_id)
                self.db.add(intel)
                intel_rows.append(intel)

            task.result_count = len(result_rows)
            task.task_status = "succeeded"
            log_message = degraded_message or f"已采集 {len(result_rows)} 条甲方关键词结果"
            self.db.add(
                self._make_log(task.id, run_id, "warning" if degraded else "info", log_message, user_id)
            )
            await self.db.flush()
            for row in [task, *result_rows, *intel_rows]:
                await self.db.refresh(row)
            return {
                "task": self.serialize(task),
                "results": [self.serialize(row) for row in result_rows],
                "buyer_intel_records": [self.serialize(row) for row in intel_rows],
                "provider": provider,
                "degraded": degraded,
                "message": log_message,
            }
        except Exception as exc:
            task.task_status = "failed"
            self.db.add(self._make_log(task.id, run_id, "error", str(exc)[:480], user_id))
            await self.db.flush()
            raise

    @staticmethod
    def _bounded_int(value: Any, default: int, minimum: int, maximum: int) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            parsed = default
        return max(minimum, min(maximum, parsed))

    @staticmethod
    def _default_search_provider() -> str:
        configured = str(os.getenv("DEAL_SEARCH_PROVIDER") or "").strip().lower()
        if configured:
            return configured
        return "searxng" if os.getenv("DEAL_SEARXNG_BASE_URL") else "ddgs"

    async def _collect_search_results(
        self,
        buyer_keyword: str,
        search_scope: str,
        provider: str,
        result_limit: int,
        manual_urls: Any = None,
    ) -> tuple[list[dict[str, Any]], bool, str]:
        urls = self._normalize_manual_urls(manual_urls)
        if urls:
            return await self._fetch_manual_urls(buyer_keyword, urls, result_limit), False, ""

        if provider == "searxng" and os.getenv("DEAL_SEARXNG_BASE_URL"):
            try:
                return await self._search_searxng(buyer_keyword, search_scope, result_limit), False, ""
            except httpx.HTTPError as exc:
                message = f"SearXNG 搜索失败，已降级为配置提示：{exc}"
                return [self._fallback_search_result(buyer_keyword, message)], True, message

        if provider in {"ddgs", "duckduckgo", "duckduckgo_search"}:
            try:
                return await self._search_ddgs(buyer_keyword, search_scope, result_limit), False, ""
            except Exception as exc:
                message = f"DDGS 搜索失败，已降级为配置提示：{exc}"
                return [self._fallback_search_result(buyer_keyword, message)], True, message

        message = "未配置 DEAL_SEARXNG_BASE_URL，可手工录入 URL，或接入 SearXNG/Crawl4AI/Firecrawl-compatible provider。"
        return [self._fallback_search_result(buyer_keyword, message)], True, message

    async def _search_searxng(
        self,
        buyer_keyword: str,
        search_scope: str,
        result_limit: int,
    ) -> list[dict[str, Any]]:
        base_url = (os.getenv("DEAL_SEARXNG_BASE_URL") or "").rstrip("/")
        query = self._build_search_query(buyer_keyword, search_scope)
        params = {
            "q": query,
            "format": "json",
            "language": "zh-CN",
            "safesearch": 1,
        }
        categories = os.getenv("DEAL_SEARXNG_CATEGORIES")
        if categories:
            params["categories"] = categories
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.get(f"{base_url}/search", params=params)
            response.raise_for_status()
        payload = response.json()
        rows = []
        for item in payload.get("results", [])[:result_limit]:
            rows.append(
                {
                    "title": item.get("title") or item.get("url"),
                    "url": item.get("url"),
                    "summary": item.get("content") or item.get("snippet") or "",
                    "content_markdown": item.get("content") or "",
                    "raw_ref": "searxng",
                }
            )
        if rows:
            return rows
        return [self._fallback_search_result(buyer_keyword, "SearXNG 未返回结果，已保留空结果提示。")]

    async def _search_ddgs(
        self,
        buyer_keyword: str,
        search_scope: str,
        result_limit: int,
    ) -> list[dict[str, Any]]:
        try:
            from ddgs import DDGS
        except ImportError as exc:
            raise RuntimeError("未安装 ddgs 搜索库，请执行 pip install -r requirements.txt") from exc

        query = self._build_search_query(buyer_keyword, search_scope)
        region = str(os.getenv("DEAL_DDGS_REGION") or "cn-zh")
        safesearch = str(os.getenv("DEAL_DDGS_SAFESEARCH") or "moderate")
        backend = str(os.getenv("DEAL_DDGS_BACKEND") or "auto")
        proxy = str(os.getenv("DEAL_DDGS_PROXY") or os.getenv("DDGS_PROXY") or "").strip() or None
        timeout = self._bounded_int(os.getenv("DEAL_DDGS_TIMEOUT"), 10, 3, 60)

        def run_search() -> list[dict[str, str]]:
            return DDGS(proxy=proxy, timeout=timeout).text(
                query,
                region=region,
                safesearch=safesearch,
                max_results=result_limit,
                backend=backend,
            )

        payload = await asyncio.to_thread(run_search)
        rows = []
        for item in payload[:result_limit]:
            url = item.get("href") or item.get("url") or item.get("link")
            summary = item.get("body") or item.get("content") or item.get("snippet") or ""
            rows.append(
                {
                    "title": item.get("title") or url,
                    "url": url,
                    "summary": summary,
                    "content_markdown": summary,
                    "raw_ref": "ddgs",
                }
            )
        rows = [row for row in rows if row.get("url")]
        if rows:
            return rows
        return [self._fallback_search_result(buyer_keyword, "DDGS 未返回结果，已保留空结果提示。")]

    @staticmethod
    def _build_search_query(buyer_keyword: str, search_scope: str) -> str:
        scope_queries = {
            "tender": f"{buyer_keyword} 招标 中标 成交 公告",
            "official": f"{buyer_keyword} 官网 公司简介",
            "news": f"{buyer_keyword} 新闻 公告",
            "company": f"{buyer_keyword} 公司 基础信息",
        }
        return scope_queries.get(search_scope, f"{buyer_keyword} 公司 招投标 中标 成交 新闻")

    async def _fetch_manual_urls(
        self,
        buyer_keyword: str,
        urls: list[str],
        result_limit: int,
    ) -> list[dict[str, Any]]:
        rows = []
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            for url in urls[:result_limit]:
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    html = response.text[:200000]
                    title_match = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.I | re.S)
                    title = self._clean_text(title_match.group(1)) if title_match else url
                    text = self._html_to_text(html)
                    rows.append(
                        {
                            "title": title or url,
                            "url": url,
                            "summary": text[:1000],
                            "content_markdown": text[:6000],
                            "raw_ref": "basic_http",
                        }
                    )
                except httpx.HTTPError as exc:
                    rows.append(
                        {
                            "title": f"{buyer_keyword} 手工 URL 采集失败",
                            "url": url,
                            "summary": str(exc),
                            "raw_ref": "basic_http_error",
                        }
                    )
        return rows

    @staticmethod
    def _normalize_manual_urls(value: Any) -> list[str]:
        if not value:
            return []
        if isinstance(value, str):
            candidates = re.split(r"[\n,，]+", value)
        elif isinstance(value, list):
            candidates = [item.get("url") if isinstance(item, dict) else item for item in value]
        else:
            candidates = []
        return [str(item).strip() for item in candidates if str(item or "").strip().startswith(("http://", "https://"))]

    @staticmethod
    def _fallback_search_result(buyer_keyword: str, message: str) -> dict[str, Any]:
        return {
            "title": f"{buyer_keyword} 甲方搜索待接入",
            "url": f"https://example.invalid/search?q={quote_plus(buyer_keyword)}",
            "summary": message,
            "raw_ref": "search_adapter_fallback",
        }

    @staticmethod
    def _html_to_text(html: str) -> str:
        html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
        text = re.sub(r"(?s)<[^>]+>", " ", html)
        return DealDataService._clean_text(text)

    @staticmethod
    def _clean_text(value: Any) -> str:
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text[:6000]

    @staticmethod
    def _extract_buyer_intel(
        buyer_keyword: str,
        title: str,
        summary: str,
        url: str,
        use_model_extract: int = 0,
    ) -> dict[str, Any]:
        joined = f"{title} {summary}"
        if any(word in joined for word in ("中标", "成交", "采购", "招标", "投标")):
            info_type = "tender_award"
        elif any(word in joined for word in ("官网", "简介", "关于我们", "公司")):
            info_type = "company_profile"
        elif any(word in joined for word in ("公告", "新闻", "动态")):
            info_type = "news_notice"
        else:
            info_type = "search_result"

        amounts = re.findall(r"(?:预算|金额|报价|成交价|中标价)?\s*([0-9]+(?:\.[0-9]+)?\s*(?:万元|万|亿元|元))", joined)
        dates = re.findall(r"20\d{2}[-年/.]\d{1,2}[-月/.]\d{1,2}日?", joined)
        return {
            "company_name": buyer_keyword,
            "info_type": info_type,
            "source_url": url,
            "money_mentions": amounts[:5],
            "date_mentions": dates[:5],
            "procurement_signals": [word for word in ("公开招标", "竞争性磋商", "询价", "单一来源", "中标", "成交") if word in joined],
            "profile_fields": {
                "company_basic_info": summary[:400] if info_type == "company_profile" else "",
                "historical_deals": summary[:400] if info_type == "tender_award" else "",
                "risk_tags": [],
                "evidence_source": url,
            },
            "extractor": "heuristic_with_model_requested" if use_model_extract else "heuristic",
        }

    @staticmethod
    def _stamp_creator(obj: Any, user_id: int | None) -> None:
        if user_id and hasattr(obj, "creator_id"):
            obj.creator_id = user_id
        if user_id and hasattr(obj, "modifier_id"):
            obj.modifier_id = user_id

    def _make_log(
        self,
        task_id: int,
        run_id: str,
        level: str,
        message: str,
        user_id: int | None,
    ) -> data_models.DealCrawlerLog:
        log = data_models.DealCrawlerLog(
            task_id=task_id,
            run_id=run_id,
            level=level,
            message=message[:500],
            detail_json={"module": "buyer_keyword_search"},
            happened_at=datetime.now(),
        )
        self._stamp_creator(log, user_id)
        return log
