"""Shared ``pagination_pending`` contract (TD-D-02 / #40).

Single source of truth for the ``pagination_pending`` FSM-hint shape so the
bot read-tools (:mod:`tg_parser.bot.tools`) and the MCP read-tools
(:mod:`tg_parser.mcp_server`) stay byte-identical across surfaces. The bot
drives an "ещё" replay FSM off this hint; MCP clients re-call with the
advanced ``offset``. Both want the SAME locked shape
``{tool_name, args, total, offset, limit}`` so a single paginated read-tool
behaves consistently whether reached over the bot or over MCP.

DRY note: the bot centralised this in ``tg_parser/bot/tools.py`` first; this
module hoists the canonical implementation up so MCP can reuse it instead of
duplicating (and drifting from) the contract.

BUG-109 (a) / R19: the bundle-item page helper (:func:`page_bundle_items`)
lives here too, so MCP ``get_topic_details`` and HTTP
``GET /topics/{id}/bundle`` share one order and one cap. This is the first
``utils -> domain`` import (the TR-63 key from :mod:`tg_parser.domain.models`);
``domain.models`` imports nothing from ``tg_parser``, so there is no cycle.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tg_parser.domain.models import BundleItem, bundle_item_sort_key

# BUG-109 (a) / R19 — owner decision 2026-11-28 (BUG_LOG, «R19: замер и решения (a)»).
# Worst measured case: 25 items -> ~28.9k chars, 50 -> ~39.0k, both under the
# Claude Code 50k-char tool-result threshold. MCP clamps a larger ``limit`` to
# the max; HTTP rejects it with 422.
TOPIC_ITEMS_DEFAULT_LIMIT = 25
TOPIC_ITEMS_MAX_LIMIT = 50


def build_pagination_pending(
    tool_name: str,
    args: dict[str, Any],
    *,
    total: int,
    offset: int,
    limit: int,
) -> dict[str, Any]:
    """Build the canonical ``pagination_pending`` hint (TD-D-02 / #40).

    ``args`` is the ORIGINAL tool args; every filter field is preserved
    verbatim and only ``offset`` is advanced to the next page (``limit``
    carried forward). The locked shape is
    ``{tool_name, args, total, offset, limit}``.
    """
    next_args: dict[str, Any] = {k: v for k, v in args.items() if k not in {"offset", "limit"}}
    next_args["offset"] = offset + limit
    next_args["limit"] = limit
    return {
        "tool_name": tool_name,
        "args": next_args,
        "total": total,
        "offset": offset + limit,
        "limit": limit,
    }


def clamp_page_bounds(offset: int, limit: int | None) -> tuple[int, int | None]:
    """Lower-bound clamp for page ``offset`` / ``limit`` (BUG-103 / F-08).

    ``offset < 0`` becomes ``0``. A non-``None`` ``limit < 1`` (zero or
    negative) becomes ``1`` so a Python slice-from-end cannot look like a
    page and the bot-FSM «ещё» cannot replay a negative offset. ``limit``
    is otherwise left as requested — there is no upper page cap here.
    """
    safe_offset = max(int(offset), 0)
    if limit is None:
        return safe_offset, None
    safe_limit = int(limit)
    if safe_limit < 1:
        safe_limit = 1
    return safe_offset, safe_limit


def paginate_items[T](
    items: list[T],
    *,
    offset: int,
    limit: int | None,
) -> tuple[list[T], int, bool]:
    """Slice ``items`` into a single page.

    Returns ``(page, total, has_more)``. ``limit=None`` disables paging — the
    full list is returned, ``has_more`` is ``False`` (used by MCP tools that
    were historically un-paginated so an offset/limit-less call stays
    bit-for-bit backward compatible). A non-negative ``offset`` past the end
    yields an empty page. Negative / zero ``limit`` is clamped to ``1``
    (see :func:`clamp_page_bounds`); there is no upper cap.
    """
    total = len(items)
    safe_offset, safe_limit = clamp_page_bounds(offset, limit)
    if safe_limit is None:
        return list(items), total, False
    page = items[safe_offset : safe_offset + safe_limit]
    has_more = safe_offset + safe_limit < total
    return page, total, has_more


def page_bundle_items(
    items: Sequence[BundleItem],
    *,
    offset: int,
    limit: int,
) -> tuple[list[BundleItem], int, bool, int, int]:
    """One page of bundle items in TR-63 order (BUG-109 a / R19).

    Sorts at read time with :func:`bundle_item_sort_key` (a direct ``upsert``
    does not guarantee stored order), clamps ``offset`` / ``limit`` from below
    (:func:`clamp_page_bounds`) and ``limit`` from above to
    :data:`TOPIC_ITEMS_MAX_LIMIT`. Returns
    ``(page, total, has_more, effective_offset, effective_limit)``; callers
    build ``has_more`` / ``pagination_pending`` from the EFFECTIVE values so a
    replayed hint never asks for more than the cap. An offset past the end
    yields ``[]``.
    """
    safe_offset, safe_limit = clamp_page_bounds(offset, limit)
    # ``limit`` is a required int, so clamp_page_bounds never returns None here.
    safe_limit = min(safe_limit or TOPIC_ITEMS_DEFAULT_LIMIT, TOPIC_ITEMS_MAX_LIMIT)
    ordered = sorted(items, key=bundle_item_sort_key)
    page, total, has_more = paginate_items(ordered, offset=safe_offset, limit=safe_limit)
    return page, total, has_more, safe_offset, safe_limit
