"""
BUG-109 (a) / R19 — bundle items are served in pages, never the whole bundle.

Surfaces: MCP tool ``get_topic_details`` (through ``mcp.call_tool``, so the
``extra="forbid"`` argument validation is on the path), MCP resource
``tgparser://topics/{topic_id}`` and HTTP ``GET /topics/{id}/bundle``.
Owner decisions 2026-11-28 (BUG_LOG, BUG-109 «R19: замер и решения (a)»):
default page 25, cap 50, ``offset`` / ``limit``, MCP clamps above the cap,
HTTP answers 422, a bundle without a card is 404 for everybody.

Module-level imports are limited to what exists on ``main`` and the MCP /
HTTP tests use bare numbers (25 / 50): on ``main`` this file still collects
and the paging tests fail on their assertions (red-on-main check).
"""

from __future__ import annotations

import json
import random
from contextlib import ExitStack, asynccontextmanager
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

import tg_parser.mcp_server as ms
from tg_parser.api.auth import resolve_current_user
from tg_parser.api.main import create_app
from tg_parser.auth.models import CurrentUser
from tg_parser.domain.models import (
    Anchor,
    BundleItem,
    BundleItemRole,
    MessageType,
    TopicBundle,
    TopicCard,
    TopicType,
)

CH = "bug109_ch"
TOPIC = f"topic:tg:{CH}:post:1"
NOW = datetime(2026, 11, 28, 12, 0, 0, tzinfo=UTC)
N_ITEMS = 60


def _card(sources: list[str] | None = None) -> TopicCard:
    return TopicCard(
        id=TOPIC,
        title="Wide topic",
        summary="summary",
        scope_in=["in"],
        scope_out=["out"],
        type=TopicType.SINGLETON,
        anchors=[
            Anchor(
                channel_id=CH,
                message_id="1",
                message_type=MessageType.POST,
                anchor_ref=f"tg:{CH}:post:1",
                score=1.0,
            )
        ],
        sources=sources or [CH],
        updated_at=NOW,
    )


def _item(n: int, role: BundleItemRole, score: float | None) -> BundleItem:
    return BundleItem(
        channel_id=CH,
        message_id=str(n),
        message_type=MessageType.POST,
        source_ref=f"tg:{CH}:post:{n}",
        role=role,
        score=score,
        justification=f"item {n}",
    )


def _items(n: int = N_ITEMS) -> list[BundleItem]:
    """3 anchors, then supporting with many equal scores (0.111) and some
    ``None`` scores, stored in shuffled order — read-time sort must fix it."""
    items: list[BundleItem] = [_item(i, BundleItemRole.ANCHOR, 0.5) for i in range(1, 4)]
    for i in range(4, n + 1):
        if i % 7 == 0:
            score = None
        elif i % 2 == 0:
            score = 0.111
        else:
            score = round(0.9 - i * 0.01, 3)
        items.append(_item(i, BundleItemRole.SUPPORTING, score))
    random.Random(109).shuffle(items)
    return items


def _expected_order(items: list[BundleItem]) -> list[str]:
    """TR-63 spelled out independently of the production key."""
    return [
        it.source_ref
        for it in sorted(
            items,
            key=lambda it: (
                it.role != BundleItemRole.ANCHOR,
                -(it.score or 0.0),
                it.source_ref,
            ),
        )
    ]


def _admin() -> MagicMock:
    user = MagicMock()
    user.allowed_channel_ids = None
    user.is_admin = True
    return user


def _mcp_patches(stack: ExitStack, *, card, bundle, user=None, scope=None) -> None:
    card_repo = MagicMock()
    card_repo.get_by_id = AsyncMock(return_value=card)
    bundle_repo = MagicMock()
    bundle_repo.get_by_topic_id = AsyncMock(return_value=bundle)

    @asynccontextmanager
    async def repos():
        yield (MagicMock(), card_repo, bundle_repo, MagicMock())

    stack.enter_context(patch("tg_parser.services.db_context.processing_repos", repos))
    stack.enter_context(
        patch(
            "tg_parser.services.topic_linking_service.get_related_topics_for",
            AsyncMock(return_value=[]),
        )
    )
    stack.enter_context(
        patch("tg_parser.mcp_server.resolve_mcp_user", AsyncMock(return_value=user or _admin()))
    )
    stack.enter_context(
        patch("tg_parser.mcp_server._resolve_workspace_scope", AsyncMock(return_value=scope))
    )


async def _call(args: dict[str, Any], *, card=None, bundle=None, user=None) -> Any:
    """Call the tool through FastMCP and return the parsed text payload."""
    with ExitStack() as stack:
        _mcp_patches(stack, card=card or _card(), bundle=bundle, user=user, scope=[CH])
        out = await ms.mcp.call_tool("get_topic_details", args)
    content = out[0] if isinstance(out, tuple) else out
    text = "".join(c.text for c in content if getattr(c, "text", None))
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _bundle(items: list[BundleItem] | None = None) -> TopicBundle:
    return TopicBundle(topic_id=TOPIC, items=items or _items(), updated_at=NOW)


# ---------------------------------------------------------------------------
# MCP tool
# ---------------------------------------------------------------------------


class TestMcpToolPaging:
    async def test_default_call_returns_first_page_not_whole_bundle(self):
        """Red on main: without new args the tool returned all 60 items."""
        bundle = _bundle()
        res = await _call({"topic_id": TOPIC}, bundle=bundle)
        assert len(res["items"]) == 25
        assert res["items_count"] == N_ITEMS
        assert res["has_more"] is True
        assert res["offset"] == 0
        assert res["limit"] == 25
        pp = res["pagination_pending"]
        assert pp["tool_name"] == "get_topic_details"
        assert pp["args"] == {"topic_id": TOPIC, "workspace_id": None, "offset": 25, "limit": 25}
        assert pp["total"] == N_ITEMS
        assert [it["source_ref"] for it in res["items"]] == _expected_order(bundle.items)[:25]

    async def test_replay_hint_verbatim_walks_all_pages(self):
        bundle = _bundle()
        seen: list[str] = []
        res = await _call({"topic_id": TOPIC}, bundle=bundle)
        pages = [res]
        while res.get("pagination_pending"):
            # Strictly the hint's args — must pass extra="forbid" validation.
            res = await _call(res["pagination_pending"]["args"], bundle=bundle)
            pages.append(res)
        for page in pages:
            seen.extend(it["source_ref"] for it in page["items"])

        assert [len(p["items"]) for p in pages] == [25, 25, 10]
        assert pages[-1]["has_more"] is False
        assert pages[-1]["pagination_pending"] is None
        assert seen == _expected_order(bundle.items)
        assert len(set(seen)) == N_ITEMS

    async def test_offset_past_end_is_empty_list_not_none(self):
        res = await _call({"topic_id": TOPIC, "offset": 100}, bundle=_bundle())
        assert res["items"] == []
        assert res["items_count"] == N_ITEMS
        assert res["has_more"] is False
        assert res["pagination_pending"] is None

    async def test_limit_above_cap_is_clamped_to_50(self):
        res = await _call({"topic_id": TOPIC, "limit": 500}, bundle=_bundle())
        assert len(res["items"]) == 50
        assert res["limit"] == 50
        pp = res["pagination_pending"]
        assert pp["args"]["limit"] == 50
        assert pp["args"]["offset"] == 50

    async def test_negative_and_zero_bounds_are_clamped(self):
        res = await _call({"topic_id": TOPIC, "offset": -5, "limit": 0}, bundle=_bundle())
        assert res["offset"] == 0
        assert res["limit"] == 1
        assert len(res["items"]) == 1
        assert res["pagination_pending"]["args"]["offset"] == 1

    async def test_no_bundle_items_none_count_zero(self):
        res = await _call({"topic_id": TOPIC}, bundle=None)
        assert res["items"] is None
        assert res["items_count"] == 0
        assert res["has_more"] is False
        assert res["pagination_pending"] is None

    async def test_small_bundle_single_page(self):
        items = _items(10)
        res = await _call({"topic_id": TOPIC}, bundle=_bundle(items))
        assert len(res["items"]) == 10
        assert res["items_count"] == 10
        assert res["has_more"] is False
        assert res["pagination_pending"] is None

    async def test_workspace_id_does_not_change_page_and_is_kept_in_hint(self):
        """Q4 R3: workspace_id narrows nothing on get-details."""
        bundle = _bundle()
        ws = "11111111-2222-4333-8444-555555555555"
        plain = await _call({"topic_id": TOPIC}, bundle=bundle)
        scoped = await _call({"topic_id": TOPIC, "workspace_id": ws}, bundle=bundle)
        assert scoped["items_count"] == plain["items_count"] == N_ITEMS
        assert scoped["items"] == plain["items"]
        assert scoped["pagination_pending"]["args"]["workspace_id"] == ws
        nxt = await _call(scoped["pagination_pending"]["args"], bundle=bundle)
        assert nxt["offset"] == 25

    async def test_rbac_before_paging(self):
        restricted = MagicMock()
        restricted.allowed_channel_ids = ["someone_else"]
        res = await _call(
            {"topic_id": TOPIC, "offset": 25, "limit": 50}, bundle=_bundle(), user=restricted
        )
        assert isinstance(res, str)
        assert "No access" in res


class TestRegistryException:
    def test_get_topic_details_outside_paginated_registries(self):
        """Owner decision (2): card + page of items is not a flat-list tool."""
        from tg_parser.bot.tools import _PAGINATED_READ_TOOLS as bot_registry

        assert "get_topic_details" not in ms._PAGINATED_READ_TOOLS
        assert "get_topic_details" not in bot_registry


# ---------------------------------------------------------------------------
# MCP resource
# ---------------------------------------------------------------------------


class TestMcpResource:
    async def test_resource_returns_first_page_with_continuation(self):
        with ExitStack() as stack:
            _mcp_patches(stack, card=_card(), bundle=_bundle())
            payload = json.loads(await ms.resource_topic(TOPIC))
        assert len(payload["items"]) == 25
        assert payload["items_count"] == N_ITEMS
        assert payload["has_more"] is True
        assert payload["pagination_pending"]["tool_name"] == "get_topic_details"
        assert payload["pagination_pending"]["args"]["offset"] == 25


# ---------------------------------------------------------------------------
# Shared key and helper (new code — imported inside the tests)
# ---------------------------------------------------------------------------


class TestSortKeyAndHelper:
    def test_sort_key_tr63(self):
        from tg_parser.domain.models import bundle_item_sort_key

        a = _item(9, BundleItemRole.ANCHOR, None)
        s_hi = _item(5, BundleItemRole.SUPPORTING, 0.9)
        s_eq_b = _item(2, BundleItemRole.SUPPORTING, 0.111)
        s_eq_a = _item(10, BundleItemRole.SUPPORTING, 0.111)
        s_none = _item(3, BundleItemRole.SUPPORTING, None)
        ordered = sorted([s_none, s_eq_b, a, s_eq_a, s_hi], key=bundle_item_sort_key)
        # anchor first even with score None; equal scores tie-break on source_ref
        assert [it.message_id for it in ordered] == ["9", "5", "10", "2", "3"]

    def test_page_helper_effective_bounds(self):
        from tg_parser.utils.pagination import (
            TOPIC_ITEMS_DEFAULT_LIMIT,
            TOPIC_ITEMS_MAX_LIMIT,
            page_bundle_items,
        )

        assert (TOPIC_ITEMS_DEFAULT_LIMIT, TOPIC_ITEMS_MAX_LIMIT) == (25, 50)
        items = _items()
        page, total, has_more, off, lim = page_bundle_items(items, offset=-3, limit=999)
        assert (total, has_more, off, lim, len(page)) == (N_ITEMS, True, 0, 50, 50)
        page, total, has_more, off, lim = page_bundle_items(items, offset=59, limit=0)
        assert (has_more, off, lim, len(page)) == (False, 59, 1, 1)
        page, *_ = page_bundle_items(items, offset=200, limit=25)
        assert page == []
        page, *_ = page_bundle_items([], offset=0, limit=25)
        assert page == []


# ---------------------------------------------------------------------------
# HTTP /bundle
# ---------------------------------------------------------------------------


def _http_repos(card: TopicCard | None, bundle: TopicBundle | None):
    card_repo = AsyncMock()
    card_repo.get_by_id.return_value = card
    bundle_repo = AsyncMock()
    bundle_repo.get_by_topic_id.return_value = bundle

    @asynccontextmanager
    async def fake():
        yield (MagicMock(), card_repo, bundle_repo, MagicMock())

    return fake


def _http_user(allowed: list[str] | None) -> CurrentUser:
    role = "admin" if allowed is None else "user"
    return CurrentUser(
        id=f"{role}-1", name=role, role=role, allowed_channel_ids=allowed, max_channels=10
    )


async def _get(path: str, *, card, bundle, allowed: list[str] | None = None):
    app = create_app()
    app.dependency_overrides[resolve_current_user] = lambda: _http_user(allowed)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            with patch("tg_parser.services.db_context.processing_repos", _http_repos(card, bundle)):
                return await c.get(path)
    finally:
        app.dependency_overrides.clear()


class TestHttpBundle:
    async def test_default_page_and_full_total(self):
        bundle = _bundle()
        resp = await _get(f"/api/v1/topics/{TOPIC}/bundle", card=_card(), bundle=bundle)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 25
        assert data["total_items"] == N_ITEMS
        assert data["has_more"] is True
        assert (data["offset"], data["limit"]) == (0, 25)
        assert [it["source_ref"] for it in data["items"]] == _expected_order(bundle.items)[:25]

    async def test_offset_limit(self):
        bundle = _bundle()
        resp = await _get(
            f"/api/v1/topics/{TOPIC}/bundle?offset=50&limit=50", card=_card(), bundle=bundle
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 10
        assert data["has_more"] is False
        assert [it["source_ref"] for it in data["items"]] == _expected_order(bundle.items)[50:]

    @pytest.mark.parametrize("query", ["limit=51", "limit=0", "offset=-1"])
    async def test_out_of_range_is_422(self, query):
        resp = await _get(f"/api/v1/topics/{TOPIC}/bundle?{query}", card=_card(), bundle=_bundle())
        assert resp.status_code == 422

    @pytest.mark.parametrize("allowed", [None, [CH]])
    async def test_bundle_without_card_is_404(self, allowed):
        resp = await _get(
            f"/api/v1/topics/{TOPIC}/bundle", card=None, bundle=_bundle(), allowed=allowed
        )
        assert resp.status_code == 404
        assert "items" not in resp.json()
        assert "item 5" not in resp.text and f"tg:{CH}:post:5" not in resp.text

    async def test_foreign_topic_is_403(self):
        resp = await _get(
            f"/api/v1/topics/{TOPIC}/bundle", card=_card(), bundle=_bundle(), allowed=["other"]
        )
        assert resp.status_code == 403
