#!/usr/bin/python
# -*- coding: utf-8 -*-

import asyncio
import hashlib
import os
import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any
from urllib.parse import quote_plus

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from apps.deal.common.registry import DATA_RESOURCE_SPECS
from apps.deal.common.services import DealCrudService
from apps.deal.data import models as data_models


class DealDataService(DealCrudService):
    def __init__(self, db: AsyncSession):
        super().__init__(db, DATA_RESOURCE_SPECS)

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
