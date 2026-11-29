"""
MCP Server for TG_parser Knowledge Base (P6b, D1).

Exposes search, Q&A, topic navigation, and channel statistics
as MCP tools/resources for AI agents (Claude Desktop, Cursor, etc.).

Transports:
    - stdio (default) — for local development and Claude Desktop
    - streamable-http — for production deployment on remote servers

Usage:
    python -m tg_parser.mcp_server          # stdio
    tg-parser mcp                           # stdio (via CLI)
    tg-parser mcp --transport streamable-http --host 0.0.0.0 --port 8080
"""

from __future__ import annotations

import asyncio
import functools
import json
import logging
import sys
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any, get_args

import structlog
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.utilities.func_metadata import ArgModelBase
from pydantic import AnyHttpUrl, BaseModel, ConfigDict
from sqlalchemy.exc import SQLAlchemyError

from tg_parser.utils.channel_id import (
    InvalidChannelUsername,
    normalize_channel_id,
    validate_channel_username,
)
from tg_parser.utils.pagination import (
    TOPIC_ITEMS_DEFAULT_LIMIT,
    build_pagination_pending,
    clamp_page_bounds,
    page_bundle_items,
    paginate_items,
)

logger = structlog.get_logger(__name__)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent

# TD-D-02 (#40): the canonical set of MCP paginated read-tools that emit the
# shared ``pagination_pending`` hint, mirroring the bot's identically-named
# registry in ``tg_parser/bot/tools.py``. The contract-test
# (``tests/test_mcp_pagination_contract.py``) enumerates this frozenset so a
# NEW paginated MCP read-tool that forgets to wire the helper fails CI rather
# than silently shipping an asymmetric surface.
#
# ``list_channels`` is in the registry as of R3 / BUG-098 (a): the
# ``ChannelListResult`` wrapper carries both ``pagination_pending`` and the
# coverage ``degraded`` sidecar. ``get_cross_channel_stats`` stays excluded
# for the same reason the bot excludes it (analytics shape, not a flat list).
#
# ``get_topic_details`` is excluded too (BUG-109 (a) / R19, owner decision
# 2026-11-28): it pages bundle items but its shape is "topic card + one page
# of items" — ``items_count`` instead of ``total``, ``items=None`` when there
# is no bundle — not a flat list, and the bot registry does not carry it. It
# still builds its hint with the shared ``build_pagination_pending``; its own
# tests live in ``tests/test_bug109a_topic_items_pagination.py``.
_PAGINATED_READ_TOOLS: frozenset[str] = frozenset(
    {
        "list_topics",
        "list_users",
        "list_digests",
        "list_watchlists",
        "list_channels",
    }
)

# Reject unknown tool parameters instead of silently ignoring them.
# Must be set before @mcp.tool() decorators run (they create Pydantic
# subclasses of ArgModelBase that inherit this config).
ArgModelBase.model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")


# ---------------------------------------------------------------------------
# BUG-008 mitigation: per-request timeout guard + request-lifecycle logging
#
# A prior diagnostic spike concluded the ~3.5h `list_channels` hang is most
# likely a client/transport stall with no per-request timeout anywhere in the
# path; the server handler itself is fast. This is NOT a root-cause fix — it
# is a cheap server-side guard plus permanent observability so the next
# occurrence is bounded and diagnosable. See BUG-008 in docs/notes/BUG_LOG.md.
#
# Decision rule the lifecycle logs enable on the next occurrence:
#   - if `mcp.request.response_sent` fired but the client still hung
#     => transport/client layer (the true fix lives in the Cursor MCP client).
#   - if `mcp.tool.end` never fired => server-side stall (then check pg locks
#     via pg_stat_activity / pg_locks).
# ---------------------------------------------------------------------------

# Correlation id for one MCP HTTP request, set by the transport-level
# lifecycle middleware and read by the tool guard and auth resolver so a
# single request can be traced end-to-end across log lines. Empty string when
# running over stdio (no HTTP middleware) — the guard then mints a local id.
_mcp_request_id_var: ContextVar[str] = ContextVar("mcp_request_id", default="")


class ReadToolTimeoutError(Exception):
    """Raised when an MCP read-tool handler exceeds the configured timeout.

    The FastMCP runtime wraps this into a typed ``ToolError`` tool-result so
    the client receives a clean, bounded error instead of an unbounded open
    request. See BUG-008.
    """


def _new_request_id() -> str:
    return uuid.uuid4().hex[:12]


def _current_request_id() -> str:
    """Return the active request id, minting a transient one if unset."""
    rid = _mcp_request_id_var.get()
    if not rid:
        rid = _new_request_id()
        _mcp_request_id_var.set(rid)
    return rid


def guard_read_tool[T](fn: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
    """Wrap an MCP read-tool with a wall-clock timeout + lifecycle logging.

    Applied *below* ``@mcp.tool()`` so FastMCP registers the guarded wrapper.
    ``functools.wraps`` preserves ``__wrapped__`` / ``__annotations__`` so the
    SDK's signature introspection (``inspect.signature(..., eval_str=True)``
    and ``typing.get_type_hints``) still sees the original parameters,
    including the ``ctx: Context`` injection point.

    On timeout the inner coroutine is cancelled and a typed
    :class:`ReadToolTimeoutError` is raised (becomes a ``ToolError`` result).
    The timeout is read live from settings on every call so it stays
    configurable/patchable without re-importing the module.
    """

    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> T:
        from tg_parser.config import settings

        timeout = settings.mcp_read_tool_timeout
        tool = fn.__name__
        request_id = _current_request_id()
        start = time.monotonic()
        logger.info(
            "mcp.tool.start",
            request_id=request_id,
            tool=tool,
            timeout_s=timeout,
        )
        try:
            result = await asyncio.wait_for(fn(*args, **kwargs), timeout=timeout)
        except TimeoutError as exc:
            duration_ms = round((time.monotonic() - start) * 1000, 1)
            logger.warning(
                "mcp.tool.timeout",
                request_id=request_id,
                tool=tool,
                timeout_s=timeout,
                duration_ms=duration_ms,
            )
            raise ReadToolTimeoutError(
                f"Read tool '{tool}' exceeded the configured timeout of "
                f"{timeout:.0f}s and was aborted (BUG-008 guard). Retry, or "
                f"if this persists check server logs for request_id="
                f"{request_id}."
            ) from exc
        duration_ms = round((time.monotonic() - start) * 1000, 1)
        logger.info(
            "mcp.tool.end",
            request_id=request_id,
            tool=tool,
            duration_ms=duration_ms,
            status="ok",
        )
        return result

    return wrapper


class _RequestLifecycleMiddleware:
    """ASGI middleware logging the MCP HTTP request lifecycle (BUG-008).

    Emits ``mcp.request.received`` on entry and ``mcp.request.response_sent``
    once the response has been flushed, both tagged with a per-request
    ``request_id`` shared (via :data:`_mcp_request_id_var`) with the tool
    guard and auth resolver. Permanent, low-noise observability — not debug
    cruft. The server runs with ``json_response=True`` so ``response_sent``
    fires at true response completion (no long-lived SSE streams).
    """

    def __init__(self, app: Callable[..., Awaitable[None]]) -> None:
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        request_id = _new_request_id()
        token = _mcp_request_id_var.set(request_id)
        start = time.monotonic()
        logger.info(
            "mcp.request.received",
            request_id=request_id,
            method=scope.get("method"),
            path=scope.get("path"),
        )
        status_holder: dict[str, int] = {}

        async def send_wrapper(message: dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                status_holder["status"] = int(message.get("status", 0))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = round((time.monotonic() - start) * 1000, 1)
            logger.info(
                "mcp.request.response_sent",
                request_id=request_id,
                method=scope.get("method"),
                path=scope.get("path"),
                status_code=status_holder.get("status"),
                duration_ms=duration_ms,
            )
            _mcp_request_id_var.reset(token)


_MCP_INSTRUCTIONS = (
    "MCP server for managing and searching a Telegram-channel knowledge base.\n\n"
    "Channel Management: "
    "add_channel to connect new channels, pause_channel/resume_channel to control them, "
    "remove_channel to soft-delete a channel (data preserved, ingestion stopped). "
    "trigger_pipeline / trigger_topicization / trigger_link_topics to queue one-shot "
    "jobs on tg_parser (HTTP dispatch), get_pipeline_status to monitor progress.\n\n"
    "Search & Q&A: "
    "search_knowledge_base for hybrid search (mode=semantic|keyword|hybrid; "
    "default hybrid), ask_question for topic-weighted RAG Q&A (same mode param).\n\n"
    "Navigation: "
    "list_topics / get_topic_details for topic navigation, "
    "list_channels for channel overview, get_document for full document content.\n\n"
    "Cross-channel Analytics: "
    "get_cross_channel_stats for topic counts, coverage and keyword overlaps, "
    "get_related_topics to find linked topics across channels.\n\n"
    "Channel Export (F2 Parse-Only): "
    "export_channel(channel_id, level=raw|processed|full, format=json|ndjson, "
    "from_date?, to_date?) creates a background export job. Use level='raw' "
    "for pure parse-only output of raw Telegram messages (no LLM); "
    "'processed' for KnowledgeBaseEntry[]; 'full' (legacy) for processed + "
    "topics. Poll get_export_status(job_id) until completed, then fetch via "
    "download_url. raw_payload is never included (privacy invariant).\n\n"
    "LLM Configuration (runtime switching without restart): "
    "get_llm_config to view current provider/model per stage and available providers. "
    "set_llm_config to switch provider/model — scopes: global, processing, topicization, rag, digest, resummarize; "
    "providers: openai, anthropic, gemini, ollama. "
    "reset_llm_config to revert runtime overrides to .env defaults. "
    "Resolution priority: stage override → global override → stage .env → global .env. "
    "Changes are immediate for new requests; in-flight requests finish with the old provider. "
    "Changes are NOT persisted — restart reverts to .env defaults. "
    "Always call get_llm_config first to see what is available.\n\n"
    "User Management (admin only unless noted): "
    "register_user to create users, update_user to change role/name/max_channels, "
    "list_users to see all users with channel counts. "
    "whoami (any user) to see own profile. "
    "add_user_auth / remove_user_auth to manage auth credentials.\n\n"
    "Scheduled Digests (F6): "
    "subscribe_digest(name, channel_ids, chat_id, cron_expression?, timezone?, "
    "format?, language?) creates a recurring digest delivered to chat_id by "
    "the bot scheduler. cron_expression is the standard 5-field syntax "
    "(default '0 9 * * *'), timezone is an IANA name (default 'UTC'), "
    "format is 'summary'|'bullets'|'detailed' (default 'summary'). "
    "list_digests returns the caller's subscriptions (admins see all). "
    "unsubscribe_digest(subscription_id) deletes a subscription (owner-only "
    "for non-admins). Channels in channel_ids must be accessible to the "
    "caller. The 'digest' LLM stage is configurable via DIGEST_LLM_PROVIDER "
    "/ DIGEST_LLM_MODEL or set_llm_config(scope='digest', ...).\n\n"
    "Topic Watchlist (F11): "
    "subscribe_watchlist(title, channel_ids, chat_id, keywords?, description?, "
    "exclude_keywords?, threshold?) creates a persistent thematic alert. After "
    "every incremental pipeline tick, new ProcessedDocuments are scored against "
    "every active interest using a hybrid keyword + semantic match (weights 0.4 "
    "/ 0.6). Matches with combined score >= threshold (default 0.6) are stored "
    "in watch_matches and pushed to chat_id via the bot. "
    "list_watchlists returns the caller's interests (admins see all). "
    "unsubscribe_watchlist(interest_id) soft-deletes the interest while "
    "preserving its match history. "
    "get_watchlist_matches(interest_id, since_iso?) returns saved matches with "
    "scores. Channels in channel_ids must be accessible to the caller. "
    "exclude_keywords act as a hard filter (any token match zeroes the score "
    "for that document). When the bot has been blocked by chat_id, the orphan "
    "interest is auto-deactivated to stop retry storms.\n\n"
    "Evolving Topic Summaries (F5-C): "
    "get_topic_versions(topic_id, limit?) returns the audit trail of past "
    "summaries for a topic — each successful re-summarize stores the "
    "previous TopicCard.summary / scope_in / scope_out plus LLM "
    "provenance. Visibility mirrors get_topic_details (access to at least "
    "one of the topic's sources). force_resummarize(topic_id) is an "
    "admin-only manual trigger that bypasses the N-threshold counter "
    "(advisory-lock applies — concurrent resummarize returns "
    "status='locked'). The scheduler hook itself runs after every "
    "incremental tick when new_items_since_last_summary >= "
    "RESUMMARIZE_TRIGGER_N.\n\n"
    "Workspaces (F4-B Core): thematic collections of the caller's channels. "
    "list_workspaces / create_workspace(name, description?) / "
    "rename_workspace(workspace_id, new_name) / delete_workspace(workspace_id) "
    "manage workspaces (UNIQUE per (owner_id, name); ON DELETE CASCADE drops "
    "the M2M membership). add_workspace_source(workspace_id, channel_id) and "
    "remove_workspace_source(workspace_id, channel_id) manage membership; "
    "list_workspace_sources(workspace_id) lists the channels in a workspace. "
    "To move a channel between workspaces issue remove_workspace_source + "
    "add_workspace_source — the move is NOT atomic in MVP (O-1 deferred). "
    "Read tools (list_channels, list_topics, search_knowledge_base, "
    "ask_question, get_topic_details, get_document, get_cross_channel_stats, "
    "get_related_topics) accept optional workspace_id to narrow the scope; "
    "workspace_id=None or omitted preserves F4-A behavior bit-for-bit. "
    "Unknown / foreign workspace_id returns an empty / 404-like result "
    "(existence is never leaked). Admin tool list_all_workspaces(owner_id?) "
    "cross-inspects every workspace in the system.\n\n"
    "Prompt Management: reload_prompts to reload YAML prompt files without restart. "
    "Prompts live in prompts/ directory (processing, topicization, rag, bot, merge, "
    "incremental_discover, resummarize). Each YAML has system.prompt, user.template, "
    "and model settings. Custom directory via PROMPTS_DIR env var. "
    "Per-stage LLM: RAG_LLM_PROVIDER/RAG_LLM_MODEL env vars."
)


# ---------------------------------------------------------------------------
# D1b: Lifespan — Database singleton lifecycle for all transports
# ---------------------------------------------------------------------------


@asynccontextmanager
async def _mcp_lifespan(server: FastMCP) -> AsyncIterator[dict]:
    """Initialize Database singleton on startup, close on shutdown."""
    from tg_parser.processing.llm.factory import prime_llm_stage_metrics
    from tg_parser.storage.sqlalchemy import Database

    db = Database.get_instance()
    await db.init()
    prime_llm_stage_metrics()
    try:
        yield {}
    finally:
        # O-9b: release the per-loop reused RAG embedding client once on shutdown.
        from tg_parser.services.embedding_service import close_embedding_client

        await close_embedding_client()
        await Database.close_instance()


# ---------------------------------------------------------------------------
# D1c: Bearer-token authentication
# ---------------------------------------------------------------------------


class BearerTokenVerifier(TokenVerifier):
    """Bearer-token verifier: DB lookup first, then static mapping fallback."""

    def __init__(self, tokens: dict[str, str]) -> None:
        self._tokens = tokens

    async def verify_token(self, token: str) -> AccessToken | None:
        from tg_parser.auth.resolvers import hash_credential, resolve_user_by_auth

        hashed = hash_credential(token)
        user = await resolve_user_by_auth("mcp_token", hashed)
        if user is not None:
            return AccessToken(token=token, client_id=str(user.id), scopes=[])

        # Fallback to static token mapping (backward compat -> admin)
        client = self._tokens.get(token)
        if not client:
            return None
        return AccessToken(token=token, client_id=client, scopes=[])


# ---------------------------------------------------------------------------
# D1d: Factory function — creates FastMCP with settings-driven config
# ---------------------------------------------------------------------------


def create_mcp_server() -> FastMCP:
    """Build FastMCP instance from application settings."""
    from tg_parser.config import settings

    kwargs: dict[str, Any] = {
        "name": "TG_parser Knowledge Base",
        "instructions": _MCP_INSTRUCTIONS,
        "host": settings.mcp_host,
        "port": settings.mcp_port,
        "streamable_http_path": settings.mcp_path,
        "stateless_http": True,
        "json_response": True,
        "lifespan": _mcp_lifespan,
    }

    if settings.mcp_auth_enabled:
        # BUG-001b meaning kept: never skip the verifier when auth is on
        # (that was the silent admin fall-through). Empty MCP_AUTH_TOKENS
        # is now a legal DB-only mode — BearerTokenVerifier already looks
        # up mcp_token in the DB before the static map (BUG-099 §3.5).
        kwargs["token_verifier"] = BearerTokenVerifier(settings.mcp_auth_tokens or {})
        kwargs["auth"] = AuthSettings(
            issuer_url=AnyHttpUrl(f"http://{settings.mcp_host}:{settings.mcp_port}"),
            resource_server_url=AnyHttpUrl(f"http://{settings.mcp_host}:{settings.mcp_port}"),
        )

    return FastMCP(**kwargs)


mcp = create_mcp_server()


def _extract_authenticated_user_id(ctx: Context | None) -> str | None:
    """Extract the real authenticated user id from MCP request context.

    Identity is read from ``mcp.server.auth.middleware.auth_context``'s
    ``auth_context_var`` (populated by ``AuthContextMiddleware`` from
    Starlette's ASGI ``scope["user"]: AuthenticatedUser`` after
    ``BearerAuthBackend.authenticate`` ran successfully).

    This explicitly does **not** read ``ctx.client_id``: that property is a
    pass-through of JSON-RPC ``params._meta.client_id``, which is
    client-supplied / attacker-controlled and unrelated to bearer
    authentication. See BUG-001 in ``docs/notes/BUG_LOG.md``.

    Returns:
        - the authenticated principal's ``client_id`` (our DB UUID for
          DB-resolved tokens; static client name for legacy fallback
          tokens), or
        - ``None`` if no authenticated principal is present (stdio
          transport, dev-mode without auth, or unauthenticated HTTP).
    """
    # ctx is unused for extraction — kept for call-site ergonomics and
    # to leave room for a stdio-transport hook in the future.
    del ctx

    try:
        from mcp.server.auth.middleware.auth_context import get_access_token
    except ImportError:  # pragma: no cover - SDK guaranteed at install time
        return None

    token = get_access_token()
    if token is None:
        return None
    client_id = getattr(token, "client_id", None)
    if not client_id:
        return None
    return str(client_id)


def _client_id_is_uuid(client_id: str) -> bool:
    """True when client_id is a UUID, i.e. a DB user id rather than a static name.

    Shape check only — no DB. Required so a down database still refuses a
    lost UUID instead of degrading to admin (BUG-099).
    """
    try:
        uuid.UUID(client_id)
    except ValueError:
        return False
    return True


def _record_identity_outcome(outcome: str) -> None:
    from tg_parser.api.metrics import MCP_IDENTITY_RESOLVE_TOTAL

    MCP_IDENTITY_RESOLVE_TOTAL.labels(outcome=outcome).inc()


async def resolve_mcp_user(client_id: str | None = None):
    """Resolve MCP client_id (already extracted from auth context) to CurrentUser.

    Identity extraction must happen at the call-site via
    :func:`_extract_authenticated_user_id`; this function takes the
    already-extracted id (or ``None``) and resolves it to a
    :class:`CurrentUser`.

    Behaviour:
        - ``client_id is None`` and ``mcp_auth_enabled=False`` (dev/stdio):
          return the default admin (back-compat for unauthenticated
          development flows).
        - ``client_id is None`` and ``mcp_auth_enabled=True``: raise
          :class:`PermissionError` — fail-loud rather than silently
          authenticating as admin (root cause of BUG-001 pre-fix).
        - ``client_id`` is a DB UUID that resolves: that user.
        - ``client_id`` is a DB UUID that does not resolve, or whose
          lookup raises a transport / SQLAlchemy error: ``PermissionError``
          (BUG-099 — must not degrade to admin).
        - ``client_id`` is a legacy static-mapping client name (not a
          UUID, no DB row): fall back to default admin (back-compat with
          ``MCP_AUTH_TOKENS``). Form is checked with ``uuid.UUID``, not a
          second DB round-trip, so the refuse-on-error path works when
          the database is down.
    """
    from tg_parser.auth.resolvers import get_default_admin
    from tg_parser.config import settings

    if client_id is None:
        if settings.mcp_auth_enabled:
            logger.warning(
                "mcp.auth.identity_missing",
                auth_enabled=True,
                fallback_used=False,
                reason="no_authenticated_identity",
            )
            raise PermissionError(
                "MCP auth is enabled but request has no authenticated "
                "identity in context. Refusing to fall back to default "
                "admin. See BUG-001 in docs/notes/BUG_LOG.md."
            )
        logger.debug(
            "mcp.auth.identity_dev_fallback",
            request_id=_mcp_request_id_var.get(),
            auth_enabled=False,
            fallback_used=True,
        )
        return await get_default_admin()

    try:
        from tg_parser.services.db_context import user_repo

        async with user_repo() as (repo, _db):
            db_user = await repo.get_by_id(client_id)
        if db_user is not None:
            from tg_parser.auth.models import CurrentUser
            from tg_parser.auth.resolvers import load_channel_scope

            async with user_repo() as (repo2, _db2):
                allowed = await load_channel_scope(repo2, db_user)
            max_ch = (
                db_user.max_channels
                if db_user.max_channels is not None
                else settings.default_max_channels
            )
            logger.debug(
                "mcp.auth.identity_resolved",
                request_id=_mcp_request_id_var.get(),
                auth_enabled=settings.mcp_auth_enabled,
                user_id=db_user.id,
                role=db_user.role,
            )
            _record_identity_outcome("resolved")
            return CurrentUser(
                id=db_user.id,
                name=db_user.name,
                role=db_user.role,
                allowed_channel_ids=allowed,
                max_channels=max_ch,
            )
    except (SQLAlchemyError, OSError, TimeoutError):
        logger.warning(
            "resolve_mcp_user: DB lookup failed",
            client_id=client_id,
            is_uuid=_client_id_is_uuid(client_id),
        )
        if _client_id_is_uuid(client_id):
            _record_identity_outcome("db_error")
            raise PermissionError(
                "MCP identity is a user UUID whose lookup failed. "
                "Refusing to fall back to default admin. See BUG-099 "
                "in docs/notes/BUG_LOG.md."
            ) from None
        # Non-UUID: static client_name does not need the DB. Fall through.

    if _client_id_is_uuid(client_id):
        _record_identity_outcome("unresolved_uuid")
        raise PermissionError(
            "MCP identity is a user UUID that did not resolve. "
            "Refusing to fall back to default admin. See BUG-099 "
            "in docs/notes/BUG_LOG.md."
        )

    # Static-token fallback path (MCP_AUTH_TOKENS legacy mapping):
    # client_id is the static client_name, not a DB UUID.
    logger.info(
        "mcp.auth.static_fallback_used",
        request_id=_mcp_request_id_var.get(),
        auth_enabled=settings.mcp_auth_enabled,
        client_id=client_id,
        fallback_used=True,
    )
    _record_identity_outcome("static_fallback")
    return await get_default_admin(live_scope=True)


# ---------------------------------------------------------------------------
# Health endpoint (exposed without auth for monitoring / Docker healthcheck)
# ---------------------------------------------------------------------------


@mcp.custom_route("/health", methods=["GET"])
async def mcp_health_check(request):
    from starlette.responses import JSONResponse

    db_status = "unknown"
    try:
        from tg_parser.storage.sqlalchemy import Database

        db = Database.get_instance()
        if db._initialized and db.processing_storage_engine:
            from sqlalchemy import text

            async with db.processing_storage_engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            db_status = "ok"
        else:
            db_status = "not_initialized"
    except Exception as e:
        db_status = f"error: {e}"

    return JSONResponse(
        {"status": "ok" if db_status == "ok" else "degraded", "database": db_status},
        status_code=200,
    )


# ---------------------------------------------------------------------------
# Prometheus metrics endpoint for MCP service
# ---------------------------------------------------------------------------


@mcp.custom_route("/metrics", methods=["GET"])
async def mcp_metrics(request):
    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
    from starlette.responses import Response

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


# ---------------------------------------------------------------------------
# Pydantic schemas (T5) — structured output for MCP tools
# ---------------------------------------------------------------------------


class SearchResultItem(BaseModel):
    source_ref: str
    score: float
    summary: str | None = None
    text_preview: str | None = None
    channel_id: str | None = None
    entry_type: str = "message"
    title: str | None = None


class SearchResults(BaseModel):
    """Query-level envelope for ``search_knowledge_base`` (BUG-084 follow-up).

    FastMCP auto-wraps a bare ``list[SearchResultItem]`` return into structured
    output ``{"result": [...]}`` (see ``_create_wrapped_model``). Returning this
    model keeps that exact ``result`` array key and ADDS a sibling ``degraded``
    flag (default False), so structured-output consumers stay additive/backward
    compatible while gaining parity with HTTP ``SearchResponse.degraded`` and MCP
    ``AnswerResultItem.degraded``.
    """

    result: list[SearchResultItem]
    degraded: bool = False  # BUG-084: keyword-fallback (embedding failure) indicator


class AnswerResultItem(BaseModel):
    answer: str
    sources: list[SearchResultItem]
    model: str | None = None
    degraded: bool = False  # BUG-084: keyword-fallback (embedding failure) indicator


class TopicSummary(BaseModel):
    id: str
    title: str
    type: str
    summary: str
    items_count: int
    sources: list[str]


class TopicListResult(BaseModel):
    total: int
    offset: int
    limit: int
    has_more: bool
    items: list[TopicSummary]
    # BUG-007 (Session F): when a specific channel_id was requested
    # but no topics matched, the read-tool surfaces (a) up to 10
    # available channel IDs (RBAC-filtered) and (b) an optional
    # ``difflib`` typo hint. Both default to ``None`` so existing
    # clients see no behaviour change for the happy path.
    available_channel_ids: list[str] | None = None
    suggestion: str | None = None
    # TD-D-02 (#40): symmetric pagination_pending hint mirroring the bot
    # read-tools — present only when ``has_more`` (carries the advanced
    # offset + every filter). Defaults to ``None`` → additive, existing
    # clients see no change. Shape: {tool_name, args, total, offset, limit}.
    pagination_pending: dict[str, Any] | None = None


class TopicDetail(BaseModel):
    id: str
    title: str
    type: str
    summary: str
    scope_in: list[str]
    scope_out: list[str]
    anchors: list[dict[str, Any]]
    sources: list[str]
    tags: list[str] | None = None
    related_topics: list[str] | None = None
    items: list[dict[str, Any]] | None = None
    summary_version: int = 1
    last_summarized_at: str | None = None
    new_items_since_last_summary: int = 0
    # BUG-109 (a) / R19: ``items`` is one page (TR-63 order) of the bundle.
    # ``items_count`` is the full bundle size; ``pagination_pending`` is set
    # only when ``has_more`` (replay its ``args`` for the next page).
    items_count: int = 0
    has_more: bool = False
    offset: int = 0
    limit: int = TOPIC_ITEMS_DEFAULT_LIMIT
    pagination_pending: dict[str, Any] | None = None


class ChannelSummary(BaseModel):
    channel_id: str
    channel_username: str | None = None
    status: str
    raw_messages: int
    processed_documents: int
    topics_count: int
    coverage_percent: float | None = None


class ChannelListResult(BaseModel):
    """Envelope for ``list_channels`` (BUG-098 (a) / BUG-102).

    A bare ``list[ChannelSummary]`` had nowhere to put a degradation
    sidecar, which is why the tool was excluded from TD-D-02. The wrapper
    carries ``degraded`` (coverage aggregate failed) and the same
    pagination contract as ``list_digests``: ``limit=None`` returns every
    channel, not a surprise page of 20.
    """

    items: list[ChannelSummary]
    degraded: bool = False
    total: int
    offset: int = 0
    limit: int | None = None
    has_more: bool = False
    pagination_pending: dict[str, Any] | None = None


class DocumentDetail(BaseModel):
    id: str
    source_ref: str
    channel_id: str
    text_clean: str
    summary: str | None = None
    topics: list[str] = []


class AddChannelResult(BaseModel):
    channel_id: str
    source_id: str
    status: str
    created: bool
    message: str


class ChannelStatusResult(BaseModel):
    channel_id: str
    status: str
    previous_status: str
    changed: bool
    message: str


class PipelineSourceStatus(BaseModel):
    source_id: str
    channel_id: str
    status: str
    last_attempt_at: str | None = None
    last_success_at: str | None = None
    fail_count: int = 0
    last_error: str | None = None


class PipelineStatusResult(BaseModel):
    scheduler_enabled: bool
    default_interval_seconds: int
    sources: list[PipelineSourceStatus]


class TriggerPipelineResult(BaseModel):
    channel_id: str
    triggered: bool
    message: str
    error_class: str | None = None
    job_id: str | None = None
    job: str | None = None
    workaround: str | None = None


class RemoveChannelResult(BaseModel):
    channel_id: str
    removed: bool
    message: str
    details: dict[str, int]


class CrossChannelStatsResult(BaseModel):
    total_documents: int | None = None
    total_topics: int | None = None
    channels: list[dict[str, Any]] | None = None
    keyword_overlaps: list[dict[str, Any]] | None = None
    overlap_count: int | None = None
    # Single-channel fields
    channel_id: str | None = None
    processed_documents: int | None = None
    singleton_count: int | None = None
    cluster_count: int | None = None
    topics_count: int | None = None
    coverage_percent: float | None = None
    all_keywords: list[str] | None = None
    related_channels: list[dict[str, Any]] | None = None
    # BUG-021: optional topic-link aggregation (total_links, avg_similarity,
    # links_by_channel_pair[]). Backward-compatible; absent on old payloads.
    topic_link_stats: dict[str, Any] | None = None
    error: str | None = None


class RelatedTopicItem(BaseModel):
    topic_id: str
    title: str
    channel_id: str
    similarity_score: float
    shared_keywords: list[str]


# ---------------------------------------------------------------------------
# F4 Phase 5: User Management result models
# ---------------------------------------------------------------------------


class RegisterUserResult(BaseModel):
    success: bool
    user_id: str | None
    message: str


class UpdateUserResult(BaseModel):
    success: bool
    message: str


class UserInfo(BaseModel):
    id: str
    name: str
    role: str
    max_channels: int | None
    owned_channels_count: int


class ListUsersResult(BaseModel):
    success: bool
    users: list[UserInfo]
    message: str = ""
    # TD-D-02 (#40): symmetric pagination contract (mirrors the bot's
    # paginated read-tools). Additive — ``users`` (legacy full/​page list)
    # and ``message`` are preserved. ``items`` mirrors the page; ``total``
    # is the global count; ``pagination_pending`` is present only on a
    # non-terminal page. When the caller passes no ``limit`` the tool stays
    # un-paginated (limit=None → has_more=False, no hint) → bit-for-bit
    # backward compatible.
    total: int | None = None
    offset: int = 0
    limit: int | None = None
    has_more: bool = False
    items: list[UserInfo] = []
    pagination_pending: dict[str, Any] | None = None


class WhoamiResult(BaseModel):
    id: str
    name: str
    role: str
    max_channels: int
    owned_channels: list[str]
    owned_channels_count: int


class AddUserAuthResult(BaseModel):
    success: bool
    mapping_id: str | None
    message: str


class RemoveUserAuthResult(BaseModel):
    success: bool
    message: str


# ---------------------------------------------------------------------------
# F2: Parse-Only Export — result models
# ---------------------------------------------------------------------------


class ExportChannelResult(BaseModel):
    """Result of submitting an export job (F2: Parse-Only Export)."""

    job_id: str
    status: str
    channel_id: str
    level: str
    format: str
    download_url: str | None = None
    message: str


class ExportStatusResult(BaseModel):
    """Status of an export job."""

    job_id: str
    status: str
    channel_id: str | None = None
    level: str
    format: str
    download_url: str | None = None
    file_size: int | None = None
    message: str


# ---------------------------------------------------------------------------
# F6: Scheduled Digests — result models
# ---------------------------------------------------------------------------


class DigestSubscriptionInfo(BaseModel):
    """Public projection of a ``DigestSubscription``."""

    id: str
    owner_id: str
    chat_id: int | None = None
    channel_id: str | None = None
    target_kind: str = "chat"
    name: str
    channel_ids: list[str]
    mode: str = "channel"
    topic_ids: list[str] | None = None
    cron_expression: str
    timezone: str
    format: str
    language: str
    is_active: bool
    last_sent_at: str | None = None
    last_digest_cursor: str | None = None
    workspace_id: str | None = None


class SubscribeDigestResult(BaseModel):
    """Result of ``subscribe_digest``.

    Wave 1 step 3 / BUG-022: adds ``digest_id`` / ``created`` /
    ``changed_fields`` for the natural-key idempotency contract. The
    legacy ``subscription`` payload is preserved so existing callers
    (tests, MCP-only consumers) keep working bit-for-bit.
    """

    success: bool
    subscription: DigestSubscriptionInfo | None = None
    message: str
    digest_id: str | None = None
    created: bool | None = None
    changed_fields: list[str] | None = None


class ListDigestsResult(BaseModel):
    """Result of ``list_digests``.

    R3 / BUG-102: the page lives under ``items`` only. The transitional
    ``subscriptions`` alias is gone — no deprecation window (owner
    2026-08-13). ``count`` stays next to ``total``.
    """

    count: int
    total: int | None = None
    offset: int = 0
    limit: int | None = None
    has_more: bool = False
    items: list[DigestSubscriptionInfo] = []
    pagination_pending: dict[str, Any] | None = None


class UnsubscribeDigestResult(BaseModel):
    """Result of ``unsubscribe_digest``."""

    success: bool
    subscription_id: str
    message: str


# ---------------------------------------------------------------------------
# F11: Topic Watchlist — result models
# ---------------------------------------------------------------------------


class WatchInterestInfo(BaseModel):
    """Public projection of a ``WatchInterest``.

    Wave 1 step 4 (ADR 0008): ``chat_id`` is now optional so that
    ``target_kind=channel`` interests (where the underlying row has
    ``chat_id IS NULL``) round-trip cleanly. ``channel_id`` and
    ``target_kind`` mirror :class:`DigestSubscriptionInfo` so MCP
    callers can read the resolved delivery target without inspecting
    private fields.

    ``last_checked_at`` is a matcher-liveness signal — the ISO timestamp of
    the most recent scheduler tick on which this interest was *evaluated*. It
    advances on EVERY hourly tick covering a watched channel, including quiet
    ticks with no new docs (ENH-001). It is NOT "last tick with new docs" and
    NOT "last match" (see ``last_match_at`` for that). It stays ``null`` only
    until the first tick after creation. NOTE: the manual ``trigger_pipeline``
    path does NOT run the matcher, so it does not advance ``last_checked_at`` —
    a healthy quiet matcher will still show a recent value via the hourly tick.
    """

    id: str
    user_id: str
    chat_id: int | None = None
    channel_id: str | None = None
    target_kind: str = "chat"
    title: str
    description: str | None = None
    keywords: list[str]
    exclude_keywords: list[str]
    channel_ids: list[str]
    threshold: float
    notify_mode: str
    is_active: bool
    last_checked_at: str | None = None
    last_match_at: str | None = None
    created_at: str | None = None
    workspace_id: str | None = None


class WatchMatchInfo(BaseModel):
    """Public projection of a ``WatchMatch``."""

    id: int
    interest_id: str
    source_ref: str
    channel_id: str
    keyword_score: float
    semantic_score: float
    combined_score: float
    notified: bool
    created_at: str | None = None


class SubscribeWatchlistResult(BaseModel):
    """Result of ``subscribe_watchlist``.

    Wave 1 step 3 / BUG-022: adds ``watchlist_id`` / ``created`` /
    ``changed_fields`` for the natural-key idempotency contract. The
    legacy ``interest`` payload is preserved so existing callers
    (tests, MCP-only consumers) keep working bit-for-bit.

    ADR 0012 (S2): when threshold was omitted on a new create and corpus
    calibration ran, ``threshold_calibration`` carries the advisory metadata.
    """

    success: bool
    interest: WatchInterestInfo | None = None
    message: str
    watchlist_id: str | None = None
    created: bool | None = None
    changed_fields: list[str] | None = None
    threshold_calibration: dict[str, object] | None = None


class ListWatchlistsResult(BaseModel):
    """Result of ``list_watchlists``.

    R3 / BUG-102: the page lives under ``items`` only. The transitional
    ``interests`` alias is gone — no deprecation window (owner 2026-08-13).
    ``count`` stays next to ``total``.
    """

    count: int
    total: int | None = None
    offset: int = 0
    limit: int | None = None
    has_more: bool = False
    items: list[WatchInterestInfo] = []
    pagination_pending: dict[str, Any] | None = None


class UnsubscribeWatchlistResult(BaseModel):
    """Result of ``unsubscribe_watchlist``."""

    success: bool
    interest_id: str
    message: str


class GetWatchlistMatchesResult(BaseModel):
    """Result of ``get_watchlist_matches``."""

    count: int
    interest_id: str
    matches: list[WatchMatchInfo]


# ---------------------------------------------------------------------------
# T2: MCP Tools — Search & Q&A
# ---------------------------------------------------------------------------


async def _resolve_workspace_scope(
    user: Any,
    workspace_id: str | None,
) -> list[str] | None:
    """Resolve ``workspace_id`` to the effective channel scope for a read tool.

    F4-B Core surface helper:

    * ``workspace_id is None`` → ``user.allowed_channel_ids`` verbatim
      (bit-for-bit F4-A behavior, no repo I/O).
    * unknown / foreign workspace_id → :class:`WorkspaceNotFound`
      (404-like; callers translate to ``[]`` result or empty list of
      summaries — never leak existence).
    * valid workspace → intersection list (may be ``[]``; explicit
      empty, hidden gotcha § 3).

    Callers that want F4-A semantics for get-details (Q4 R3 —
    ``get_topic_details`` / ``get_document``) should still call this for
    existence validation but pass ``user.allowed_channel_ids`` (not the
    return value) downstream.
    """
    if workspace_id is None:
        return user.allowed_channel_ids
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    async with workspace_repo() as (repo, _db):
        service = WorkspaceService(repo)
        return await service.effective_channel_ids(user, workspace_id)


def _validate_source_channel_ids(channel_ids: list[str]) -> tuple[list[str], str | None]:
    """Validate subscription source ids; blank entries are dropped, not rejected."""
    validated_ids: list[str] = []
    for raw in channel_ids:
        validated, error = validate_channel_username(raw)
        if error is None:
            validated_ids.append(validated or "")
            continue
        try:
            blank = normalize_channel_id(raw) is None
        except InvalidChannelUsername:
            blank = False
        if not blank:
            return [], f"{error['error']} (channel_id={raw})"
    return validated_ids, None


def _validate_search_mode(mode: str) -> str:
    """Validate ``mode`` against ``SearchMode`` literal from retrieval_service.

    Centralised to keep the single source of truth inside the service module and
    to avoid duplicating the string literals in MCP / API / CLI layers.
    """
    from tg_parser.services.retrieval_service import SearchMode

    valid = set(get_args(SearchMode))
    if mode not in valid:
        raise ValueError(f"invalid mode: {mode!r}; expected one of {sorted(valid)}")
    return mode


# BUG-007 (Session F): MCP-symmetric counterpart to the bot helper
# ``_build_no_results_suggestion``. Returns up to 10 channel IDs the
# caller has access to (RBAC-filtered) and an optional ``difflib``
# fuzzy hint when the requested ``channel_id`` is close to an existing
# one. Errors are swallowed so the suggestion never masks the real
# ``total=0`` answer.
_NO_RESULTS_AVAILABLE_CAP_MCP: int = 10
_NO_RESULTS_FUZZY_CUTOFF_MCP: float = 0.7


async def _build_no_results_suggestion_mcp(
    requested_channel_id: str | None,
    allowed_channel_ids: list[str] | None,
) -> tuple[list[str] | None, str | None]:
    import difflib

    try:
        from tg_parser.services.db_context import ingestion_state_repo

        async with ingestion_state_repo() as (state_repo, _db):
            sources_raw = await state_repo.list_sources()
    except Exception:  # noqa: BLE001 — advisory path, never raise
        logger.debug("mcp_no_results_suggestion_lookup_failed", exc_info=True)
        return None, None

    all_ids = [s.channel_id for s in sources_raw if s.channel_id]
    if allowed_channel_ids is not None:
        all_ids = [cid for cid in all_ids if cid in allowed_channel_ids]
    if not all_ids:
        return None, None

    available = all_ids[:_NO_RESULTS_AVAILABLE_CAP_MCP]
    suggestion: str | None = None
    if requested_channel_id:
        matches = difflib.get_close_matches(
            requested_channel_id,
            all_ids,
            n=1,
            cutoff=_NO_RESULTS_FUZZY_CUTOFF_MCP,
        )
        if matches and matches[0] != requested_channel_id:
            suggestion = f"Did you mean '{matches[0]}'? (requested '{requested_channel_id}')"
    return available, suggestion


@mcp.tool()
@guard_read_tool
async def search_knowledge_base(
    query: str,
    channel_id: str | None = None,
    limit: int = 10,
    mode: str = "hybrid",
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> SearchResults:
    """Hybrid search across the Telegram knowledge base.
    Returns documents ranked by relevance with scores and summaries.
    Use this to find specific information in channel posts.

    The response is an envelope: ``result`` holds the ranked hits and
    ``degraded`` (BUG-084) is True when a semantic/hybrid query fell back to
    keyword-only ranking because the query embedding failed (terminal quota
    exhaustion or an exhausted transient rate-limit). Results are still
    returned but the semantic ranking signal was unavailable.

    Args:
        query: Natural-language search query.
        channel_id: Optional channel filter (e.g. "labdiagnostica_logical").
        limit: Maximum number of results (default 10).
        mode: Retrieval strategy — 'semantic' (pgvector cosine), 'keyword'
            (FTS ts_rank_cd), or 'hybrid' (RRF fusion). Defaults to 'hybrid'.
        workspace_id: Optional F4-B workspace UUID to narrow the search to
            channels in that workspace. Omitted / None preserves F4-A
            behavior bit-for-bit. Unknown / foreign workspace_id returns
            an empty result (404-like, never leaks existence).
    """
    from tg_parser.auth.ownership import WorkspaceNotFound

    _validate_search_mode(mode)
    if not query or not query.strip():
        return SearchResults(result=[], degraded=False)

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    channel_id = normalize_channel_id(channel_id)

    try:
        effective = await _resolve_workspace_scope(user, workspace_id)
    except WorkspaceNotFound:
        return SearchResults(result=[], degraded=False)

    from tg_parser.services.retrieval_service import search

    results = await search(
        query=query,
        channel_id=channel_id,
        limit=limit,
        allowed_channel_ids=effective,
        mode=mode,
    )
    from tg_parser.services.search_result_projection import project_search_result

    items: list[SearchResultItem] = [
        SearchResultItem(**project_search_result(r, preview_limit=300)) for r in results
    ]
    return SearchResults(result=items, degraded=getattr(results, "degraded", False))


@mcp.tool()
@guard_read_tool
async def ask_question(
    question: str,
    channel_id: str | None = None,
    mode: str = "hybrid",
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> AnswerResultItem:
    """Ask a question about Telegram channel content.
    Uses RAG: retrieves relevant documents and generates a topic-weighted
    answer with an LLM. Returns the answer text with source references.

    Args:
        question: Question in natural language.
        channel_id: Optional channel filter.
        mode: Retrieval strategy — 'semantic', 'keyword', or 'hybrid' (default).
        workspace_id: Optional F4-B workspace UUID to narrow retrieval to
            channels in that workspace. Omitted / None preserves F4-A
            behavior bit-for-bit. Unknown / foreign workspace_id returns
            a benign no-context answer (404-like, never leaks existence).
    """
    from tg_parser.auth.ownership import WorkspaceNotFound

    _validate_search_mode(mode)
    if not question or not question.strip():
        return AnswerResultItem(
            answer="Please provide a non-empty question.", sources=[], model=None
        )

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    channel_id = normalize_channel_id(channel_id)

    try:
        effective = await _resolve_workspace_scope(user, workspace_id)
    except WorkspaceNotFound:
        return AnswerResultItem(
            answer="Workspace not found.",
            sources=[],
            model=None,
        )

    from tg_parser.services.retrieval_service import answer

    result = await answer(
        question=question,
        channel_id=channel_id,
        allowed_channel_ids=effective,
        mode=mode,
    )
    from tg_parser.services.search_result_projection import project_search_result

    sources = [
        SearchResultItem(**project_search_result(s, preview_limit=300)) for s in result.sources
    ]
    return AnswerResultItem(
        answer=result.answer,
        sources=sources,
        model=result.model,
        degraded=getattr(result, "degraded", False),
    )


# ---------------------------------------------------------------------------
# T3: MCP Tools — Navigation
# ---------------------------------------------------------------------------


@mcp.tool()
@guard_read_tool
async def list_topics(
    channel_id: str | None = None,
    topic_type: str | None = None,
    offset: int = 0,
    limit: int = 50,
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> TopicListResult:
    """List topics (knowledge themes) extracted from channel content.
    Returns a paginated result with total count and has_more flag.
    When has_more is true, increase offset by limit to fetch the next page.

    Each topic has a title, summary, type (singleton/cluster), and item count.
    Use channel_id to filter by a specific channel, topic_type to filter by
    'singleton' or 'cluster'.

    Args:
        channel_id: Optional channel filter.
        topic_type: Optional type filter ('singleton' or 'cluster').
        offset: Number of topics to skip (default 0). Use for pagination.
        limit: Maximum topics to return per page (default 50).
        workspace_id: Optional F4-B workspace UUID to narrow listing to
            channels in that workspace. Omitted / None preserves F4-A
            behavior. Unknown / foreign workspace_id returns an empty
            page (404-like, never leaks existence)."""
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import processing_repos

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    channel_id = normalize_channel_id(channel_id)
    offset, limit = clamp_page_bounds(offset, limit)

    try:
        effective = await _resolve_workspace_scope(user, workspace_id)
    except WorkspaceNotFound:
        return TopicListResult(
            total=0,
            offset=offset,
            limit=limit,
            has_more=False,
            items=[],
            available_channel_ids=None,
            suggestion=None,
        )

    async with processing_repos() as (proc_repo, topic_card_repo, topic_bundle_repo, _db):
        if channel_id:
            if effective is not None and channel_id not in effective:
                cards = []
                bundles = []
            else:
                cards = await topic_card_repo.list_by_channel(channel_id)
                bundles = await topic_bundle_repo.list_by_channel(channel_id)
        elif effective is not None:
            cards = await topic_card_repo.list_by_channels(effective)
            bundles = await topic_bundle_repo.list_all()
        else:
            cards = await topic_card_repo.list_all_except_deleted()
            bundles = await topic_bundle_repo.list_all()

        bundle_map = {b.topic_id: b for b in bundles}

        if topic_type:
            cards = [c for c in cards if c.type.value == topic_type]

        page, total, has_more = paginate_items(cards, offset=offset, limit=limit)

        summaries: list[TopicSummary] = []
        for card in page:
            bundle = bundle_map.get(card.id)
            items_count = len(bundle.items) if bundle else 0
            summaries.append(
                TopicSummary(
                    id=card.id,
                    title=card.title,
                    type=card.type.value,
                    summary=card.summary,
                    items_count=items_count,
                    sources=card.sources,
                )
            )

    available_channel_ids: list[str] | None = None
    suggestion: str | None = None
    if total == 0 and channel_id:
        available_channel_ids, suggestion = await _build_no_results_suggestion_mcp(
            channel_id, effective
        )

    pagination_pending: dict[str, Any] | None = None
    if has_more:
        pagination_pending = build_pagination_pending(
            "list_topics",
            {
                "channel_id": channel_id,
                "topic_type": topic_type,
                "workspace_id": workspace_id,
                "offset": offset,
                "limit": limit,
            },
            total=total,
            offset=offset,
            limit=limit,
        )

    return TopicListResult(
        total=total,
        offset=offset,
        limit=limit,
        has_more=has_more,
        items=summaries,
        available_channel_ids=available_channel_ids,
        suggestion=suggestion,
        pagination_pending=pagination_pending,
    )


@mcp.tool()
@guard_read_tool
async def get_topic_details(
    topic_id: str,
    workspace_id: str | None = None,
    offset: int = 0,
    limit: int = TOPIC_ITEMS_DEFAULT_LIMIT,
    ctx: Context | None = None,
) -> TopicDetail | str:
    """Get full details of a topic: scope, anchors, related topics, and its
    bundle items in pages. Use this after list_topics to dive deeper into a
    specific topic.

    Bundle items come in pages of ``limit`` (default 25, max 50 — a larger
    value is clamped to 50), ordered anchors first, then by score descending,
    then by source_ref. ``items_count`` is the total number of items in the
    bundle. When ``has_more`` is true, ``pagination_pending.args`` holds the
    exact arguments for the next page — call get_topic_details again with
    them. ``items`` is null when the topic has no bundle (``items_count`` 0);
    an ``offset`` past the end returns an empty list.

    Args:
        topic_id: The topic ID (e.g. 'topic:tg:channel:post:123').
        workspace_id: Optional F4-B workspace UUID. Per Q4 R3 all bundle
            items are available (in pages) regardless of workspace scope:
            workspace_id changes neither the set of items nor items_count
            (workspaces narrow list/search, not access-control on
            get-details). Unknown / foreign workspace_id is treated as 404
            (returns a 'not found' message, never leaks existence).
        offset: Index of the first bundle item in the page (default 0).
        limit: Page size for bundle items (default 25, max 50)."""
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import processing_repos
    from tg_parser.services.topic_linking_service import get_related_topics_for

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    if workspace_id is not None:
        try:
            await _resolve_workspace_scope(user, workspace_id)
        except WorkspaceNotFound:
            return f"Topic not found: {topic_id}"

    async with processing_repos() as (_proc_repo, topic_card_repo, topic_bundle_repo, _db):
        card = await topic_card_repo.get_by_id(topic_id)
        if card is None:
            return f"Topic not found: {topic_id}"

        if user.allowed_channel_ids is not None:
            if not any(s in user.allowed_channel_ids for s in card.sources):
                return f"No access to topic: {topic_id}"

        bundle = await topic_bundle_repo.get_by_topic_id(topic_id)
        # BUG-109 (a) / R19: one page in TR-63 order, never the whole bundle.
        # No bundle -> items=None, items_count=0, no hint; the effective
        # offset / limit are still clamped the same way.
        page, items_count, has_more, eff_offset, eff_limit = page_bundle_items(
            bundle.items if bundle is not None else [], offset=offset, limit=limit
        )
        items: list[dict[str, Any]] | None = None
        pagination_pending: dict[str, Any] | None = None
        if bundle is not None:
            items = [item.model_dump(mode="json") for item in page]
            if has_more:
                pagination_pending = build_pagination_pending(
                    "get_topic_details",
                    {
                        "topic_id": topic_id,
                        "workspace_id": workspace_id,
                        "offset": eff_offset,
                        "limit": eff_limit,
                    },
                    total=items_count,
                    offset=eff_offset,
                    limit=eff_limit,
                )

        related_topics = list(card.related_topics) if card.related_topics else []
        try:
            linked = await get_related_topics_for(
                topic_id,
                allowed_channel_ids=user.allowed_channel_ids,
            )
            for lt in linked:
                label = f"{lt['title']} ({lt['channel_id']}, score={lt['similarity_score']:.2f})"
                related_topics.append(label)
        except (SQLAlchemyError, ValueError):
            logger.warning("failed_to_enrich_related_topics", topic_id=topic_id, exc_info=True)

        return TopicDetail(
            id=card.id,
            title=card.title,
            type=card.type.value,
            summary=card.summary,
            scope_in=card.scope_in,
            scope_out=card.scope_out,
            anchors=[
                {**a.model_dump(mode="json"), "source_ref": a.anchor_ref} for a in card.anchors
            ],
            sources=card.sources,
            tags=card.tags,
            related_topics=related_topics if related_topics else None,
            items=items,
            summary_version=card.summary_version,
            last_summarized_at=(
                card.last_summarized_at.isoformat() if card.last_summarized_at else None
            ),
            new_items_since_last_summary=card.new_items_since_last_summary,
            items_count=items_count,
            has_more=has_more,
            offset=eff_offset,
            limit=eff_limit,
            pagination_pending=pagination_pending,
        )


@mcp.tool()
@guard_read_tool
async def list_channels(
    workspace_id: str | None = None,
    offset: int = 0,
    limit: int | None = None,
    ctx: Context | None = None,
) -> ChannelListResult:
    """List all connected Telegram channels with statistics.
    Shows raw/processed message counts, topics, and coverage percentage.

    Args:
        workspace_id: Optional F4-B workspace UUID to narrow the listing
            to channels in that workspace. Omitted / None preserves F4-A
            behavior. Unknown / foreign workspace_id returns an empty
            page (404-like, never leaks existence).
        offset: Number of channels to skip (default 0).
        limit: Max channels per page. Omitted / None returns every channel
            in one page (historical behaviour). When a further page exists
            ``pagination_pending`` carries the advanced offset.
    """
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.channel_service import get_all_channel_stats

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    offset, limit = clamp_page_bounds(offset, limit)

    try:
        effective = await _resolve_workspace_scope(user, workspace_id)
    except WorkspaceNotFound:
        return ChannelListResult(
            items=[],
            degraded=False,
            total=0,
            offset=offset,
            limit=limit,
            has_more=False,
        )

    all_stats = await get_all_channel_stats(allowed_channel_ids=effective)
    summaries = [
        ChannelSummary(
            channel_id=s["channel_id"],
            channel_username=s.get("channel_username"),
            status=s["status"],
            raw_messages=s["raw_messages"],
            processed_documents=s["processed_documents"],
            topics_count=s["topics_count"],
            coverage_percent=s["coverage_percent"],
        )
        for s in all_stats
    ]
    degraded = any(s.get("coverage_degraded") for s in all_stats)
    page, total, has_more = paginate_items(summaries, offset=offset, limit=limit)
    pagination_pending: dict[str, Any] | None = None
    if has_more:
        pagination_pending = build_pagination_pending(
            "list_channels",
            {"workspace_id": workspace_id, "offset": offset, "limit": limit},
            total=total,
            offset=offset,
            limit=limit,
        )
    return ChannelListResult(
        items=page,
        degraded=degraded,
        total=total,
        offset=offset,
        limit=limit,
        has_more=has_more,
        pagination_pending=pagination_pending,
    )


@mcp.tool()
@guard_read_tool
async def get_document(
    source_ref: str,
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> DocumentDetail | str:
    """Get the full content of a processed document by its source reference.
    Source refs have format: tg:channel_id:post:123 or tg:channel_id:comment:456.

    Args:
        source_ref: Document source reference.
        workspace_id: Optional F4-B workspace UUID. Per Q4 R3 the document
            is returned in full regardless of workspace scope (workspaces
            narrow list/search, not access-control on get-details). Unknown
            / foreign workspace_id is treated as 404 (returns a 'not found'
            message, never leaks existence)."""
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import processing_repos

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    if workspace_id is not None:
        try:
            await _resolve_workspace_scope(user, workspace_id)
        except WorkspaceNotFound:
            return f"Document not found: {source_ref}"

    async with processing_repos() as (proc_repo, _tc, _tb, _db):
        doc = await proc_repo.get_by_source_ref(source_ref)

    if doc is None:
        return f"Document not found: {source_ref}"

    if user.allowed_channel_ids is not None and doc.channel_id not in user.allowed_channel_ids:
        return f"No access to document: {source_ref}"

    return DocumentDetail(
        id=doc.id,
        source_ref=doc.source_ref,
        channel_id=doc.channel_id,
        text_clean=doc.text_clean,
        summary=doc.summary,
        topics=doc.topics,
    )


# ---------------------------------------------------------------------------
# T7: MCP Tools — Cross-channel Analytics
# ---------------------------------------------------------------------------


@mcp.tool()
@guard_read_tool
async def get_related_topics(
    topic_id: str,
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> list[RelatedTopicItem]:
    """Get topics from other channels that are related to the given topic.

    Requires link-topics to have been run first (CLI: tg-parser link-topics).
    Returns related topics sorted by similarity score.

    Args:
        topic_id: The topic ID to find related topics for.
        workspace_id: Optional F4-B workspace UUID to narrow the related-topic
            search to channels in that workspace. Omitted / None preserves
            F4-A behavior. Unknown / foreign workspace_id returns an empty
            list (404-like, never leaks existence)."""
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.topic_linking_service import get_related_topics_for

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    try:
        effective = await _resolve_workspace_scope(user, workspace_id)
    except WorkspaceNotFound:
        return []

    related = await get_related_topics_for(
        topic_id,
        allowed_channel_ids=effective,
        source_channel_ids=user.allowed_channel_ids,
    )
    return [
        RelatedTopicItem(
            topic_id=r["topic_id"],
            title=r["title"],
            channel_id=r["channel_id"],
            similarity_score=round(r["similarity_score"], 4),
            shared_keywords=r["shared_keywords"],
        )
        for r in related
    ]


@mcp.tool()
@guard_read_tool
async def get_cross_channel_stats(
    channel_id: str | None = None,
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> CrossChannelStatsResult:
    """Get cross-channel analytics: topic counts, coverage, and keyword overlaps.

    Without channel_id: returns aggregated stats for all channels with keyword
    intersections (which topics appear in 2+ channels).

    With channel_id: returns detailed stats for a specific channel including
    all keywords and related channels by shared keywords.

    Args:
        channel_id: Optional channel filter for single-channel detail view.
        workspace_id: Optional F4-B workspace UUID to narrow analytics to
            channels in that workspace. Omitted / None preserves F4-A
            behavior. Unknown / foreign workspace_id returns an empty
            analytics result (404-like, never leaks existence)."""
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.analytics_service import get_cross_channel_analytics

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    channel_id = normalize_channel_id(channel_id)

    try:
        effective = await _resolve_workspace_scope(user, workspace_id)
    except WorkspaceNotFound:
        return CrossChannelStatsResult(
            total_documents=0,
            total_topics=0,
            channels=[],
            keyword_overlaps=[],
            overlap_count=0,
        )

    result = await get_cross_channel_analytics(
        channel_id=channel_id,
        allowed_channel_ids=effective,
    )
    return CrossChannelStatsResult(**result)


# ---------------------------------------------------------------------------
# T5: MCP Tools — Channel Management
# ---------------------------------------------------------------------------


async def _resolve_source(normalized: str, state_repo, *, include_deleted: bool = False):
    """BUG-010 (Session I): PK-first, username-fallback lookup.

    Tries numeric ``source_id`` lookup first for backward compat (admin
    tooling that uses raw Telegram chat IDs), then falls back to
    ``channel_username`` for the common user-facing case.
    ``normalized`` must already be passed through ``normalize_channel_id``.

    ``include_deleted=True`` is for ``add_channel`` (BUG-094): a soft-deleted
    row is ``existing``, not a create. Pause/resume/remove keep the default
    so they do not reanimate via upsert's ``deleted_at = NULL``.
    """
    if include_deleted:
        source = await state_repo.get_source(normalized, include_deleted=True)
        if source is None:
            source = await state_repo.get_source_by_username(normalized, include_deleted=True)
        return source
    source = await state_repo.get_source(normalized)
    if source is None:
        source = await state_repo.get_source_by_username(normalized)
    return source


@mcp.tool()
async def add_channel(
    channel_id: str,
    channel_username: str | None = None,
    include_comments: bool | None = None,
    batch_size: int | None = None,
    ctx: Context | None = None,
) -> AddChannelResult:
    """Add a Telegram channel to the knowledge base.
    The channel becomes active immediately. The background scheduler will
    automatically start ingesting and processing its content on the next cycle.
    To process immediately, use trigger_pipeline after adding.

    Args:
        channel_id: Telegram channel ID or username (with or without @).
        channel_username: Optional display username.
        include_comments: Whether to collect post comments. Omitted on an
            existing channel leaves the current value; on create defaults
            to false.
        batch_size: Ingestion batch size. Omitted on an existing channel
            leaves the current value; on create defaults to 100."""
    from tg_parser.auth.ownership import (
        PermissionDenied,
        assert_source_mutable,
        check_channel_limit,
    )
    from tg_parser.services.channel_placeholders import (
        blocked_message,
        is_blocked_placeholder,
    )
    from tg_parser.services.db_context import ingestion_state_repo
    from tg_parser.storage.source_overlay import source_for_add_channel

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    validated, channel_error = validate_channel_username(channel_id)
    if channel_error is not None:
        return AddChannelResult(
            channel_id=str(channel_id or ""),
            source_id=str(channel_id or ""),
            status="rejected",
            created=False,
            message=channel_error["error"],
        )
    normalized = validated or ""

    # M2 (BUG-002): symmetrical guard with the bot tool. Reject any
    # known-placeholder channel id before any DB lookup, so the MCP
    # surface cannot be coerced into materialising a hallucinated
    # placeholder either. See `tg_parser/services/channel_placeholders.py`.
    if is_blocked_placeholder(normalized):
        return AddChannelResult(
            channel_id=normalized,
            source_id=normalized,
            status="rejected",
            created=False,
            message=blocked_message(normalized),
        )

    async with ingestion_state_repo() as (state_repo, _db):
        existing = await _resolve_source(normalized, state_repo, include_deleted=True)
        restoring = existing is not None and existing.deleted_at is not None

        if existing is not None:
            # BUG-093: an existing channel id makes this call an UPDATE of
            # someone else's source row (status / include_comments /
            # batch_size). Without this guard a tester token silently
            # reconfigured the operator's channels while `owner_id` — and
            # therefore read access — stayed unchanged.
            try:
                assert_source_mutable(user, existing)
            except PermissionDenied as e:
                return AddChannelResult(
                    channel_id=normalized,
                    source_id=normalized,
                    status="rejected",
                    created=False,
                    message=e.message,
                )

        # BUG-107: restoring a soft-deleted channel brings it back into the
        # owner's count, so it is limited like a create — otherwise
        # "remove, add another, restore" exceeds max_channels.
        if existing is None or restoring:
            if user.is_admin:
                user_sources = await state_repo.list_sources(status="active")
            else:
                user_sources = await state_repo.list_sources(status="active", owner_id=user.id)
            try:
                check_channel_limit(user, len(user_sources))
            except PermissionDenied as e:
                return AddChannelResult(
                    channel_id=normalized,
                    source_id=normalized,
                    status="rejected",
                    created=False,
                    message=e.message,
                )

        source = source_for_add_channel(
            existing,
            source_id=normalized,
            channel_id=normalized,
            owner_id=existing.owner_id if existing else user.id,
            channel_username=channel_username,
            include_comments=include_comments,
            batch_size=batch_size,
        )
        await state_repo.upsert_source(source)

    if existing is None or restoring:
        from tg_parser.auth.resolvers import invalidate_channel_scopes

        invalidate_channel_scopes()

    created = existing is None
    from tg_parser.auth.audit import ACTION_CHANNEL_ADD, audit_channel_event

    await audit_channel_event(
        action=ACTION_CHANNEL_ADD,
        actor_user_id=user.id,
        channel_id=normalized,
        meta={"created": created, "restored": restoring},
    )

    verb = "added" if created else ("restored" if restoring else "updated")
    return AddChannelResult(
        channel_id=normalized,
        source_id=normalized,
        status="active",
        created=created,
        message=f"Channel '{normalized}' {verb} (status=active)."
        " Scheduler will pick it up on the next cycle, or use trigger_pipeline to start immediately.",
    )


@mcp.tool()
async def pause_channel(channel_id: str, ctx: Context | None = None) -> ChannelStatusResult:
    """Pause ingestion for a channel. The scheduler will skip it on subsequent cycles.
    Idempotent: pausing an already-paused channel returns changed=false.

    Args:
        channel_id: Channel ID (with or without @)."""
    from tg_parser.auth.ownership import PermissionDenied, assert_channel_access
    from tg_parser.services.db_context import ingestion_state_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    normalized = normalize_channel_id(channel_id) or ""
    try:
        await assert_channel_access(user, normalized)
    except PermissionDenied as e:
        return ChannelStatusResult(
            channel_id=normalized,
            status="error",
            previous_status="unknown",
            changed=False,
            message=e.message,
        )

    async with ingestion_state_repo() as (state_repo, _db):
        source = await _resolve_source(normalized, state_repo)
        if source is None:
            return ChannelStatusResult(
                channel_id=normalized,
                status="unknown",
                previous_status="unknown",
                changed=False,
                message=f"Channel '{normalized}' not found. Use add_channel first.",
            )

        previous_status = source.status
        if source.status == "paused":
            return ChannelStatusResult(
                channel_id=normalized,
                status="paused",
                previous_status=previous_status,
                changed=False,
                message=f"Channel '{normalized}' is already paused.",
            )

        source.status = "paused"
        await state_repo.upsert_source(source)

    from tg_parser.auth.audit import ACTION_CHANNEL_PAUSE, audit_channel_event

    await audit_channel_event(
        action=ACTION_CHANNEL_PAUSE,
        actor_user_id=user.id,
        channel_id=normalized,
        meta={"previous_status": previous_status},
    )

    return ChannelStatusResult(
        channel_id=normalized,
        status="paused",
        previous_status=previous_status,
        changed=True,
        message=f"Channel '{normalized}' paused (was '{previous_status}').",
    )


@mcp.tool()
async def resume_channel(channel_id: str, ctx: Context | None = None) -> ChannelStatusResult:
    """Resume ingestion for a paused or errored channel.
    If the channel was in error state, resets fail_count and last_error.
    Idempotent: resuming an already-active channel returns changed=false.

    Args:
        channel_id: Channel ID (with or without @)."""
    from tg_parser.auth.ownership import PermissionDenied, assert_channel_access
    from tg_parser.services.db_context import ingestion_state_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    normalized = normalize_channel_id(channel_id) or ""
    try:
        await assert_channel_access(user, normalized)
    except PermissionDenied as e:
        return ChannelStatusResult(
            channel_id=normalized,
            status="error",
            previous_status="unknown",
            changed=False,
            message=e.message,
        )

    async with ingestion_state_repo() as (state_repo, _db):
        source = await _resolve_source(normalized, state_repo)
        if source is None:
            return ChannelStatusResult(
                channel_id=normalized,
                status="unknown",
                previous_status="unknown",
                changed=False,
                message=f"Channel '{normalized}' not found. Use add_channel first.",
            )

        previous_status = source.status
        if source.status == "active":
            return ChannelStatusResult(
                channel_id=normalized,
                status="active",
                previous_status=previous_status,
                changed=False,
                message=f"Channel '{normalized}' is already active.",
            )

        if source.status == "error":
            source.fail_count = 0
            source.last_error = None

        source.status = "active"
        await state_repo.upsert_source(source)

    from tg_parser.auth.audit import ACTION_CHANNEL_RESUME, audit_channel_event

    await audit_channel_event(
        action=ACTION_CHANNEL_RESUME,
        actor_user_id=user.id,
        channel_id=normalized,
        meta={"previous_status": previous_status},
    )

    return ChannelStatusResult(
        channel_id=normalized,
        status="active",
        previous_status=previous_status,
        changed=True,
        message=f"Channel '{normalized}' resumed (was '{previous_status}').",
    )


@mcp.tool()
async def remove_channel(
    channel_id: str,
    confirm: bool = False,
    ctx: Context | None = None,
) -> RemoveChannelResult:
    """Soft-delete a channel: mark its source as deleted and stop ingestion.

    BUG-002 mitigation M3: this tool no longer cascade-deletes raw
    messages, processed documents, embeddings, topics, or any other
    data — those rows remain in storage. Only the `sources` row is
    marked `deleted_at = now()`; BUG-107 makes the channel invisible
    everywhere from then on, admin included — search, topics,
    analytics, linking, the scheduler. Re-adding it with add_channel
    restores the channel and its data.

    Args:
        channel_id: Channel ID (with or without @).
        confirm: Safety flag — must be true to actually mark deleted.
    """
    from tg_parser.auth.ownership import PermissionDenied, assert_channel_access
    from tg_parser.services.channel_service import is_own_removed_channel

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    normalized = normalize_channel_id(channel_id) or ""
    try:
        await assert_channel_access(user, normalized)
    except PermissionDenied as e:
        if await is_own_removed_channel(user, normalized):
            return RemoveChannelResult(
                channel_id=normalized,
                removed=False,
                message=f"Channel '{normalized}' not found.",
                details={},
            )
        return RemoveChannelResult(
            channel_id=normalized,
            removed=False,
            message=e.message,
            details={},
        )

    if not confirm:
        return RemoveChannelResult(
            channel_id=normalized,
            removed=False,
            message=(
                "Safety check: set confirm=true to mark this channel as "
                "deleted. (Soft-delete: associated raw_messages, "
                "processed_documents, topic_cards, etc. are preserved but "
                "hidden from every read; add_channel restores them.)"
            ),
            details={},
        )

    from tg_parser.services.pipeline_dispatch_service import is_channel_pipeline_busy

    if is_channel_pipeline_busy(normalized):
        return RemoveChannelResult(
            channel_id=normalized,
            removed=False,
            message=f"Pipeline for '{normalized}' is currently running on tg_parser. "
            "Wait for it to finish before removing.",
            details={},
        )

    from tg_parser.services.db_context import removal_repos

    async with removal_repos() as (
        state_repo,
        _raw_repo,
        _proc_repo,
        _failure_repo,
        _embedding_repo,
        _topic_card_repo,
        _topic_bundle_repo,
        _job_repo,
        _task_history_repo,
        _db,
    ):
        source = await _resolve_source(normalized, state_repo)
        if source is None:
            return RemoveChannelResult(
                channel_id=normalized,
                removed=False,
                message=f"Channel '{normalized}' not found.",
                details={},
            )

        soft_deleted = await state_repo.delete_source(normalized)

    if soft_deleted:
        from tg_parser.auth.audit import ACTION_CHANNEL_REMOVE, audit_channel_event
        from tg_parser.auth.resolvers import invalidate_channel_scopes

        invalidate_channel_scopes()
        await audit_channel_event(
            action=ACTION_CHANNEL_REMOVE,
            actor_user_id=user.id,
            channel_id=normalized,
        )

    return RemoveChannelResult(
        channel_id=normalized,
        removed=soft_deleted,
        message=(
            f"Channel '{normalized}' marked as deleted (soft-delete). "
            "Data preserved; ingestion stopped."
        ),
        details={"source": 1 if soft_deleted else 0, "soft_delete": True},
    )


# ---------------------------------------------------------------------------
# T6: MCP Tools — Pipeline Control
# ---------------------------------------------------------------------------


async def _mcp_trigger_pipeline_job(
    channel_id: str,
    *,
    job: str,
    force: bool,
    ctx: Context | None,
) -> TriggerPipelineResult:
    from tg_parser.auth.ownership import PermissionDenied, assert_channel_access
    from tg_parser.services.pipeline_dispatch_client import (
        extract_mcp_dispatch_api_key,
        post_pipeline_trigger,
    )

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    normalized = normalize_channel_id(channel_id) or ""
    try:
        await assert_channel_access(user, normalized)
    except PermissionDenied as e:
        return TriggerPipelineResult(
            channel_id=normalized,
            triggered=False,
            message=e.message,
            error_class="PermissionDenied",
            job=job,
        )

    api_key = extract_mcp_dispatch_api_key(ctx)
    dispatch = await post_pipeline_trigger(
        channel_id=normalized,
        job=job,
        force=force,
        api_key=api_key,
        surface="mcp",
    )
    return TriggerPipelineResult(
        channel_id=dispatch.channel_id,
        triggered=dispatch.triggered,
        message=dispatch.message,
        error_class=dispatch.error_class,
        job_id=dispatch.job_id,
        job=dispatch.job or job,
        workaround=dispatch.workaround,
    )


@mcp.tool()
@guard_read_tool
async def get_pipeline_status(
    channel_id: str | None = None,
    ctx: Context | None = None,
) -> PipelineStatusResult:
    """Check pipeline and scheduler status for all or a specific channel.
    Shows last attempt/success times, fail counts, and scheduler configuration.

    Args:
        channel_id: Optional channel filter. If omitted, returns all sources."""
    from tg_parser.services.scheduler_service import get_scheduler_status

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    normalized = normalize_channel_id(channel_id) if channel_id else None
    status = await get_scheduler_status()

    sources_raw = status["sources"]
    if channel_id:
        sources_raw = [s for s in sources_raw if s["channel_id"] == (normalized or "")]

    if user.allowed_channel_ids is not None:
        sources_raw = [s for s in sources_raw if s["channel_id"] in user.allowed_channel_ids]

    sources = [
        PipelineSourceStatus(
            source_id=s["source_id"],
            channel_id=s["channel_id"],
            status=s["status"],
            last_attempt_at=s.get("last_attempt_at"),
            last_success_at=s.get("last_success_at"),
            fail_count=s.get("fail_count", 0),
            last_error=s.get("last_error"),
        )
        for s in sources_raw
    ]

    return PipelineStatusResult(
        scheduler_enabled=status["scheduler_enabled"],
        default_interval_seconds=status["default_interval_seconds"],
        sources=sources,
    )


@mcp.tool()
async def trigger_pipeline(
    channel_id: str,
    force: bool = False,
    ctx: Context | None = None,
) -> TriggerPipelineResult:
    """Queue full ingestion+processing on the tg_parser scheduler host.

    Dispatches via HTTP to ``POST /api/v1/pipeline/trigger`` (ADR 0007).
    Use get_pipeline_status to monitor progress.

    Args:
        channel_id: Channel ID (with or without @).
        force: Re-process already processed documents (default false)."""
    return await _mcp_trigger_pipeline_job(
        channel_id,
        job="full_pipeline",
        force=force,
        ctx=ctx,
    )


@mcp.tool()
async def trigger_topicization(
    channel_id: str,
    force: bool = False,
    ctx: Context | None = None,
) -> TriggerPipelineResult:
    """Queue topicization for a channel on tg_parser (CLI: tg-parser topicize).

    Args:
        channel_id: Channel ID (with or without @).
        force: Regenerate topics even if they exist (default false)."""
    return await _mcp_trigger_pipeline_job(
        channel_id,
        job="topicization",
        force=force,
        ctx=ctx,
    )


@mcp.tool()
async def trigger_link_topics(
    channel_id: str,
    ctx: Context | None = None,
) -> TriggerPipelineResult:
    """Queue cross-channel topic linking on tg_parser (CLI: tg-parser link-topics).

    ``channel_id`` is used for RBAC only; linking runs across all channels.

    Args:
        channel_id: Channel ID the caller must have access to."""
    return await _mcp_trigger_pipeline_job(
        channel_id,
        job="link_topics",
        force=False,
        ctx=ctx,
    )


# ---------------------------------------------------------------------------
# T8: MCP Tools — LLM Configuration
# ---------------------------------------------------------------------------


class LLMConfigResult(BaseModel):
    config: dict[str, Any]


class LLMConfigSetResult(BaseModel):
    success: bool
    message: str
    config: dict[str, Any]


@mcp.tool()
@guard_read_tool
async def get_llm_config(ctx: Context | None = None) -> LLMConfigResult:
    """Show the current active LLM configuration.

    Returns global and per-stage (processing, topicization) provider/model,
    whether each is overridden at runtime, and which providers have API keys
    configured.  Use this before set_llm_config to see available options."""
    from tg_parser.config import llm_config

    return LLMConfigResult(config=llm_config.get_all())


@mcp.tool()
async def set_llm_config(
    scope: str,
    provider: str,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    ctx: Context | None = None,
) -> LLMConfigSetResult:
    """Change the LLM provider/model at runtime (no restart needed).

    New pipeline runs will use the updated provider immediately.
    In-flight requests keep the old provider until they finish.
    Changes are NOT persisted to .env — a restart reverts to defaults.

    Args:
        scope: Which config to change: 'global', 'processing', 'topicization', 'rag',
               'digest', 'resummarize', or 'bot'. 'bot' controls the Gemini model for
               the Telegram bot agent (provider must be 'gemini'; temperature and
               max_tokens are not supported for bot scope per ADR 0005 D-2).
        provider: LLM provider name: 'openai', 'anthropic', 'gemini', or 'ollama'.
        model: Optional model name override (e.g. 'gpt-4o', 'claude-sonnet-4-20250514').
               If omitted, the provider's default model is used.
        temperature: Optional temperature override (0.0-2.0).
        max_tokens: Optional max_tokens override."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.config import llm_config

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return LLMConfigSetResult(success=False, message=e.message, config=llm_config.get_all())

    try:
        updated = llm_config.set(
            scope=scope,
            provider=provider,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except ValueError as exc:
        return LLMConfigSetResult(
            success=False,
            message=str(exc),
            config=llm_config.get_all(),
        )

    from tg_parser.auth.audit import (
        ACTION_LLM_CONFIG_SET,
        OUTCOME_SUCCESS,
        record_audit_event,
    )

    await record_audit_event(
        action=ACTION_LLM_CONFIG_SET,
        outcome=OUTCOME_SUCCESS,
        actor_user_id=user.id,
        resource_type="llm_config",
        resource_id=scope,
        meta={"scope": scope, "provider": provider},
    )

    return LLMConfigSetResult(
        success=True,
        message=f"LLM config updated: scope={scope}, provider={provider}"
        + (f", model={model}" if model else ""),
        config=updated,
    )


@mcp.tool()
async def reset_llm_config(
    scope: str | None = None,
    ctx: Context | None = None,
) -> LLMConfigSetResult:
    """Reset runtime LLM overrides, reverting to .env defaults.

    Args:
        scope: Scope to reset ('global', 'processing', 'topicization', 'rag',
               'digest', 'resummarize', or 'bot'). If omitted, resets ALL overrides."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.config import llm_config

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return LLMConfigSetResult(success=False, message=e.message, config=llm_config.get_all())

    updated = llm_config.clear(scope=scope)
    label = scope or "all scopes"

    from tg_parser.auth.audit import (
        ACTION_LLM_CONFIG_RESET,
        OUTCOME_SUCCESS,
        record_audit_event,
    )

    await record_audit_event(
        action=ACTION_LLM_CONFIG_RESET,
        outcome=OUTCOME_SUCCESS,
        actor_user_id=user.id,
        resource_type="llm_config",
        resource_id=scope,
        meta={"scope": scope or "all"},
    )

    return LLMConfigSetResult(
        success=True,
        message=f"LLM config reset for {label}. Now using .env defaults.",
        config=updated,
    )


# ---------------------------------------------------------------------------
# F4 Phase 5: User Management MCP Tools
# ---------------------------------------------------------------------------


@mcp.tool()
async def register_user(
    name: str,
    role: str = "user",
    max_channels: int | None = None,
    ctx: Context | None = None,
) -> RegisterUserResult:
    """Register a new user. Admin only.
    max_channels: per-user channel limit (None = use global default from settings)."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.services.db_context import user_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return RegisterUserResult(success=False, user_id=None, message=e.message)

    async with user_repo() as (repo, _db):
        new_user = await repo.create_user(name, role, max_channels)

    from tg_parser.auth.audit import (
        ACTION_USER_REGISTER,
        OUTCOME_SUCCESS,
        record_audit_event,
    )

    await record_audit_event(
        action=ACTION_USER_REGISTER,
        outcome=OUTCOME_SUCCESS,
        actor_user_id=user.id,
        resource_type="user",
        resource_id=new_user.id,
        meta={"role": role},
    )

    return RegisterUserResult(
        success=True,
        user_id=new_user.id,
        message=f"User '{name}' created with role '{role}'.",
    )


@mcp.tool()
async def update_user(
    user_id: str,
    name: str | None = None,
    role: str | None = None,
    max_channels: int | None = None,
    reset_max_channels: bool = False,
    ctx: Context | None = None,
) -> UpdateUserResult:
    """Update user properties. Admin only.
    Only provided fields are changed.
    To reset max_channels to global default, set reset_max_channels=true.
    To set a specific limit, provide max_channels with an integer value."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.services.db_context import user_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return UpdateUserResult(success=False, message=e.message)

    mc_val: Any = ...
    if reset_max_channels:
        mc_val = None
    elif max_channels is not None:
        mc_val = max_channels

    async with user_repo() as (repo, _db):
        updated = await repo.update_user(user_id, name=name, role=role, max_channels=mc_val)

    if updated is None:
        return UpdateUserResult(success=False, message=f"User '{user_id}' not found.")

    from tg_parser.auth.audit import (
        ACTION_USER_UPDATE,
        OUTCOME_SUCCESS,
        record_audit_event,
    )

    await record_audit_event(
        action=ACTION_USER_UPDATE,
        outcome=OUTCOME_SUCCESS,
        actor_user_id=user.id,
        resource_type="user",
        resource_id=user_id,
        meta={"role": updated.role},
    )

    return UpdateUserResult(success=True, message=f"User '{user_id}' updated.")


@mcp.tool()
@guard_read_tool
async def list_users(
    offset: int = 0,
    limit: int | None = None,
    ctx: Context | None = None,
) -> ListUsersResult:
    """List all users with their channel counts. Admin only.

    Args:
        offset: Number of users to skip (default 0). Use for pagination.
        limit: Max users per page. Omitted / None returns every user in one
            page (bit-for-bit backward compatible); pass a limit to paginate.
            When a further page exists ``pagination_pending`` carries the
            advanced offset (TD-D-02 / #40 symmetry with the bot)."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.services.db_context import user_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return ListUsersResult(success=False, users=[], message=e.message)

    async with user_repo() as (repo, _db):
        all_users = await repo.list_users()
        infos: list[UserInfo] = []
        for u in all_users:
            channel_ids = await repo.get_owned_channel_ids(u.id)
            infos.append(
                UserInfo(
                    id=u.id,
                    name=u.name,
                    role=u.role,
                    max_channels=u.max_channels,
                    owned_channels_count=len(channel_ids),
                )
            )

    offset, limit = clamp_page_bounds(offset, limit)
    page, total, has_more = paginate_items(infos, offset=offset, limit=limit)
    pagination_pending: dict[str, Any] | None = None
    if has_more:
        pagination_pending = build_pagination_pending(
            "list_users",
            {"offset": offset, "limit": limit},
            total=total,
            offset=offset,
            limit=limit,
        )

    return ListUsersResult(
        success=True,
        users=page,
        total=total,
        offset=offset,
        limit=limit,
        has_more=has_more,
        items=page,
        pagination_pending=pagination_pending,
    )


@mcp.tool()
@guard_read_tool
async def whoami(ctx: Context | None = None) -> WhoamiResult:
    """Show current user's profile: name, role, channels count / limit."""
    from tg_parser.config import settings as app_settings
    from tg_parser.services.db_context import user_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    async with user_repo() as (repo, _db):
        channel_ids = await repo.get_owned_channel_ids(user.id)
        db_user = await repo.get_by_id(user.id)

    effective_max = user.max_channels
    if db_user and db_user.max_channels is not None:
        effective_max = db_user.max_channels
    elif db_user:
        effective_max = app_settings.default_max_channels

    return WhoamiResult(
        id=user.id,
        name=user.name,
        role=user.role,
        max_channels=effective_max,
        owned_channels=channel_ids,
        owned_channels_count=len(channel_ids),
    )


@mcp.tool()
async def add_user_auth(
    user_id: str,
    auth_type: str,
    identifier: str,
    client_name: str | None = None,
    ctx: Context | None = None,
) -> AddUserAuthResult:
    """Add auth mapping for a user. Admin only.
    auth_type: 'api_key' | 'telegram' | 'mcp_token'
    identifier: raw value (hashed automatically for api_key/mcp_token)."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.auth.resolvers import hash_credential, invalidate_user_cache
    from tg_parser.services.db_context import user_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return AddUserAuthResult(success=False, mapping_id=None, message=e.message)

    valid_types = {"api_key", "telegram", "mcp_token"}
    if auth_type not in valid_types:
        return AddUserAuthResult(
            success=False,
            mapping_id=None,
            message=f"Invalid auth_type '{auth_type}'. Must be one of: {', '.join(sorted(valid_types))}",
        )

    stored_identifier = (
        hash_credential(identifier) if auth_type in ("api_key", "mcp_token") else identifier
    )

    async with user_repo() as (repo, _db):
        mapping = await repo.add_auth_mapping(user_id, auth_type, stored_identifier, client_name)

    invalidate_user_cache(auth_type, stored_identifier)

    from tg_parser.auth.audit import (
        ACTION_USER_AUTH_ADD,
        OUTCOME_SUCCESS,
        record_audit_event,
    )

    await record_audit_event(
        action=ACTION_USER_AUTH_ADD,
        outcome=OUTCOME_SUCCESS,
        actor_user_id=user.id,
        resource_type="user_auth",
        resource_id=mapping.id,
        meta={"auth_type": auth_type, "target_user_id": user_id},
    )

    return AddUserAuthResult(
        success=True,
        mapping_id=mapping.id,
        message=f"Auth mapping added for user '{user_id}' (type={auth_type}).",
    )


@mcp.tool()
async def remove_user_auth(
    mapping_id: str,
    ctx: Context | None = None,
) -> RemoveUserAuthResult:
    """Remove an auth mapping by ID. Admin only."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.services.db_context import user_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return RemoveUserAuthResult(success=False, message=e.message)

    async with user_repo() as (repo, _db):
        removed = await repo.remove_auth_mapping(mapping_id)

    if not removed:
        return RemoveUserAuthResult(success=False, message=f"Mapping '{mapping_id}' not found.")

    from tg_parser.auth.audit import (
        ACTION_USER_AUTH_REMOVE,
        OUTCOME_SUCCESS,
        record_audit_event,
    )

    await record_audit_event(
        action=ACTION_USER_AUTH_REMOVE,
        outcome=OUTCOME_SUCCESS,
        actor_user_id=user.id,
        resource_type="user_auth",
        resource_id=mapping_id,
    )

    return RemoveUserAuthResult(success=True, message=f"Auth mapping '{mapping_id}' removed.")


# ---------------------------------------------------------------------------
# F5-C: Evolving Topic Summaries — version history + manual trigger
# ---------------------------------------------------------------------------


@mcp.tool()
@guard_read_tool
async def get_topic_versions(
    topic_id: str,
    limit: int = 10,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """Return the F5-C summary version history for a topic (audit trail).

    Each successful re-summarize appends one row to ``topic_card_versions``
    with the *previous* summary, scope_in, scope_out, supporting items
    count, and the LLM provenance (provider/model/prompt version). Use
    this to inspect how a topic's understanding has evolved as new
    supporting items landed in its bundle.

    Visibility: a topic is readable if the caller has access to **at
    least one** of its ``sources`` channels (mirrors
    ``TopicCardRepo.list_by_channels``). Admins always pass.

    Companion diff read-tool: ``get_topic_history_diff`` shows what
    *changed* between two versions. There ``current`` / ``latest`` reads the
    **live card** (``topic_cards``, ``summary_version = N``) while archival
    versions come from ``topic_card_versions``; gaps in ``version_no`` are
    the retention policy (ADR-0018), not data loss.

    Args:
        topic_id: The topic ID, e.g. ``topic:tg:channel:post:123``.
        limit: Max versions to return (newest first), 1..200, default 10.
    """
    from tg_parser.auth.ownership import PermissionDenied, assert_topic_access
    from tg_parser.services.db_context import resummarization_repos

    if limit < 1 or limit > 200:
        return {"error": "limit must be between 1 and 200", "topic_id": topic_id}

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    async with resummarization_repos() as (
        card_repo,
        _bundle_repo,
        version_repo,
        _proc_repo,
        _db,
    ):
        card = await card_repo.get_by_id(topic_id)
        if card is None:
            return {"error": f"Topic not found: {topic_id}", "topic_id": topic_id}

        try:
            await assert_topic_access(user, card.sources)
        except PermissionDenied as e:
            return {"error": e.message, "topic_id": topic_id}

        versions = await version_repo.list_by_topic(topic_id, limit=limit)

    return {
        "topic_id": topic_id,
        "current_version": card.summary_version,
        "last_summarized_at": (
            card.last_summarized_at.isoformat() if card.last_summarized_at else None
        ),
        "new_items_since_last_summary": card.new_items_since_last_summary,
        "versions": [v.model_dump(mode="json") for v in versions],
    }


@mcp.tool()
@guard_read_tool
async def get_topic_history_diff(
    topic_id: str,
    version_a: int | None = None,
    version_b: int | str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """Diff two versions of a topic's evolving summary (F5-C #15 item #2).

    Companion read-tool to ``get_topic_versions``: instead of listing what
    each version *was*, it shows what *changed* between two versions — the
    ``summary`` text delta (stdlib ``difflib``) plus the ``scope_in`` /
    ``scope_out`` set deltas (added / removed / unchanged_count).

    Version selection (owner-decision D4 — both allowed):

    * **archival pair** — both ``version_a`` and ``version_b`` are integer
      ``version_no`` values read from ``topic_card_versions``;
    * **current** — ``version_b`` is the token ``"current"`` / ``"latest"``,
      which reads the **live card** (``topic_cards`` — ``summary`` /
      ``scope_in`` / ``scope_out`` at ``summary_version = N``), the state that
      is *not* stored in the versions table.

    Default (no args) = **genesis (v1) → current**. ``version_a`` is always the
    older (left) side, ``version_b`` the newer (right) side.

    Retention (ADR-0018) may leave ``version_no`` gaps: a requested version
    that has been reclaimed returns a typed not-found
    (``{"error": "version not found (reclaimed by retention policy)",
    "missing_version": N}``), **never** a 500. Genesis (v1) and the last N are
    always present, so ``genesis → current`` always resolves.

    Visibility mirrors ``get_topic_versions`` / ``get_topic_details``: a topic
    is readable if the caller has access to at least one of its ``sources``
    (admins always pass).

    Args:
        topic_id: The topic ID, e.g. ``topic:tg:channel:post:123``.
        version_a: Older side ``version_no`` (archival). Default 1 (genesis).
        version_b: Newer side — an integer ``version_no`` OR the token
            ``"current"`` / ``"latest"`` (live card). Default ``"current"``.
    """
    from tg_parser.auth.ownership import PermissionDenied, assert_topic_access
    from tg_parser.domain.topic_history_diff import (
        diff_topic_summaries,
        snapshot_from_card,
        snapshot_from_version,
    )
    from tg_parser.services.db_context import resummarization_repos

    _CURRENT_TOKENS = {"current", "latest"}

    # Default pair (no args) = genesis (v1) → current (live card). Also fill in
    # a single omitted side sensibly (left → v1, right → current).
    if version_a is None:
        version_a = 1
    if version_b is None:
        version_b = "current"

    right_is_current = isinstance(version_b, str) and version_b.lower() in _CURRENT_TOKENS
    if isinstance(version_b, str) and not right_is_current:
        return {
            "error": "version_b must be an int version_no or the token 'current'/'latest'",
            "topic_id": topic_id,
        }

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    async with resummarization_repos() as (
        card_repo,
        _bundle_repo,
        version_repo,
        _proc_repo,
        _db,
    ):
        card = await card_repo.get_by_id(topic_id)
        if card is None:
            return {"error": f"Topic not found: {topic_id}", "topic_id": topic_id}

        try:
            await assert_topic_access(user, card.sources)
        except PermissionDenied as e:
            return {"error": e.message, "topic_id": topic_id}

        if right_is_current:
            # Left side archival, right side = live card (already loaded above).
            fetched = await version_repo.get_two_versions(topic_id, version_a, version_a)
            if version_a not in fetched:
                return {
                    "error": "version not found (reclaimed by retention policy)",
                    "topic_id": topic_id,
                    "missing_version": version_a,
                }
            left = snapshot_from_version(fetched[version_a])
            right = snapshot_from_card(card)
        else:
            # Both sides archival.
            fetched = await version_repo.get_two_versions(topic_id, version_a, version_b)
            for missing in (version_a, version_b):
                if missing not in fetched:
                    return {
                        "error": "version not found (reclaimed by retention policy)",
                        "topic_id": topic_id,
                        "missing_version": missing,
                    }
            left = snapshot_from_version(fetched[version_a])
            right = snapshot_from_version(fetched[version_b])

    return {"topic_id": topic_id, **diff_topic_summaries(left, right)}


@mcp.tool()
async def force_resummarize(
    topic_id: str,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """Manually trigger F5-C re-summarize for one topic (admin only).

    Bypasses the N-threshold counter and immediately re-summarizes the
    topic. Subject to the same advisory-lock semantics as the scheduler:
    if another tick (or another manual call) is already re-summarizing
    this topic, returns ``status='locked'`` instead of blocking.

    Useful for debugging prompts, refreshing a stale topic before a
    digest run, or recovering from a transient LLM error without waiting
    for the next bundle item to bump the trigger counter.

    Returns the same shape as the internal
    :meth:`ResummarizationService.resummarize_topic` outcome dict —
    ``status`` is one of ``ok``, ``locked``, ``no_card``, ``no_bundle``,
    ``empty_scope``, ``llm_error``, ``db_error``, ``version_raced``,
    ``refusal``, ``refusal_cooldown``.

    Note that forcing does NOT bypass the BUG-083 refusal quarantine: a topic
    inside its cooldown window returns ``refusal_cooldown`` without an LLM call.
    """
    from tg_parser.auth.ownership import PermissionDenied, assert_admin, assert_topic_access
    from tg_parser.services.db_context import resummarization_repos
    from tg_parser.services.resummarization_service import ResummarizationService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return {"error": e.message, "topic_id": topic_id}

    async with resummarization_repos() as (
        card_repo,
        bundle_repo,
        version_repo,
        proc_repo,
        _db,
    ):
        # BUG-107: a topic of a soft-deleted channel is outside the admin scope.
        card = await card_repo.get_by_id(topic_id)
        if card is not None:
            try:
                await assert_topic_access(user, card.sources)
            except PermissionDenied as e:
                return {"error": e.message, "topic_id": topic_id}
        service = ResummarizationService(
            topic_card_repo=card_repo,
            topic_bundle_repo=bundle_repo,
            topic_card_version_repo=version_repo,
            processed_document_repo=proc_repo,
        )
        try:
            outcome = await service.resummarize_topic(topic_id)
        finally:
            await service.aclose()

    return {"topic_id": topic_id, **outcome}


# ---------------------------------------------------------------------------
# T3b: Prompt Management
# ---------------------------------------------------------------------------


@mcp.tool()
async def reload_prompts(
    name: str | None = None,
    ctx: Context | None = None,
) -> dict:
    """Reload prompt templates from YAML files (no restart needed).

    Clears the prompt cache so that next use picks up changes from disk.
    Use after editing prompts/*.yaml files.

    Args:
        name: Optional prompt name to reload ('rag', 'bot', 'processing',
              'topicization', 'incremental_discover', 'merge', 'supporting_items').
              If omitted, reloads ALL prompts."""
    from tg_parser.auth.ownership import PermissionDenied, assert_admin
    from tg_parser.processing.prompt_loader import get_prompt_loader

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        assert_admin(user)
    except PermissionDenied as e:
        return {"error": e.message, "success": False}

    loader = get_prompt_loader()
    loader.reload(name)
    return {"reloaded": name or "all", "success": True}


# ---------------------------------------------------------------------------
# F2: Parse-Only Export — MCP tools
# ---------------------------------------------------------------------------


def _parse_iso_datetime(value: str | None, *, field: str) -> Any:
    """Parse an ISO-8601 datetime string (UTC). Accepts 'YYYY-MM-DD' too."""
    from datetime import datetime as _dt

    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 string, got {type(value).__name__}")
    try:
        return _dt.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} is not a valid ISO-8601 datetime: {value!r}") from exc


@mcp.tool()
async def export_channel(
    channel_id: str,
    level: str = "raw",
    format: str = "json",
    from_date: str | None = None,
    to_date: str | None = None,
    ctx: Context | None = None,
) -> ExportChannelResult:
    """Submit a channel export job (F2: Parse-Only Export).

    Creates a background job that exports channel content at the requested
    ``level``. Use ``get_export_status`` to poll for completion, then fetch
    the file via ``download_url``.

    Args:
        channel_id: Telegram channel ID (required for level='raw').
        level: 'raw' (parse-only, no LLM; default) | 'processed'
            (KnowledgeBaseEntry[]) | 'full' (legacy: processed + topics).
        format: 'json' | 'ndjson' — applies to level='raw'; for
            processed/full the legacy convention (kb_entries.ndjson +
            topics.json) is used.
        from_date: Optional ISO-8601 UTC datetime filter (inclusive).
        to_date: Optional ISO-8601 UTC datetime filter (inclusive).

    Returns:
        ``ExportChannelResult`` with ``job_id`` and ``status='pending'``.
        Poll via ``get_export_status(job_id)`` until ``status='completed'``,
        then download from ``download_url``.
    """
    from tg_parser.api.schemas import ExportFormat, ExportLevel
    from tg_parser.auth.ownership import PermissionDenied, assert_channel_access
    from tg_parser.services.pipeline_dispatch_client import (
        extract_mcp_dispatch_api_key,
        post_export,
    )

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    try:
        level_enum = ExportLevel(level)
    except ValueError as exc:
        raise ValueError(
            f"invalid level: {level!r}; expected one of {[lv.value for lv in ExportLevel]}"
        ) from exc

    try:
        format_enum = ExportFormat(format)
    except ValueError as exc:
        raise ValueError(
            f"invalid format: {format!r}; expected one of {[fm.value for fm in ExportFormat]}"
        ) from exc

    normalized = normalize_channel_id(channel_id) if channel_id else channel_id

    if level_enum == ExportLevel.RAW and not normalized:
        raise ValueError("level='raw' requires channel_id")

    if normalized:
        try:
            await assert_channel_access(user, normalized)
        except PermissionDenied as e:
            return ExportChannelResult(
                job_id="",
                status="rejected",
                channel_id=normalized,
                level=level_enum.value,
                format=format_enum.value,
                download_url=None,
                message=e.message,
            )

    parsed_from = _parse_iso_datetime(from_date, field="from_date")
    parsed_to = _parse_iso_datetime(to_date, field="to_date")

    api_key = extract_mcp_dispatch_api_key(ctx)
    dispatch = await post_export(
        channel_id=normalized or "",
        level=level_enum.value,
        format=format_enum.value,
        api_key=api_key,
        from_date=parsed_from,
        to_date=parsed_to,
    )

    if dispatch.status != "pending" or not dispatch.job_id:
        logger.info(
            "mcp_export_channel_rejected",
            channel_id=normalized,
            level=level_enum.value,
            format=format_enum.value,
            message=dispatch.message,
        )
        return ExportChannelResult(
            job_id="",
            status="rejected",
            channel_id=normalized or "",
            level=level_enum.value,
            format=format_enum.value,
            download_url=None,
            message=dispatch.message,
        )

    logger.info(
        "mcp_export_channel_submitted",
        job_id=dispatch.job_id,
        channel_id=normalized,
        level=level_enum.value,
        format=format_enum.value,
    )

    return ExportChannelResult(
        job_id=dispatch.job_id,
        status="pending",
        channel_id=normalized or "",
        level=level_enum.value,
        format=format_enum.value,
        download_url=dispatch.download_url,
        message=dispatch.message
        or (
            f"Export job created for channel '{normalized}' "
            f"(level={level_enum.value}, format={format_enum.value}). "
            "Poll with get_export_status until status='completed'."
        ),
    )


@mcp.tool()
@guard_read_tool
async def get_export_status(
    job_id: str,
    ctx: Context | None = None,
) -> ExportStatusResult:
    """Check the status of a previously submitted export job (F2).

    Args:
        job_id: Job identifier returned by ``export_channel``.
    """
    from tg_parser.api.job_store import ensure_job_store_initialized
    from tg_parser.api.schemas import ExportFormat
    from tg_parser.services.export_job_access import (
        export_job_visible_to,
        resolve_job_level,
    )

    _user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    job_store = await ensure_job_store_initialized()
    job = await job_store.get_job(job_id)

    if job is None or not export_job_visible_to(_user, job):
        return ExportStatusResult(
            job_id=job_id,
            status="unknown",
            channel_id=None,
            level="full",
            format="ndjson",
            download_url=None,
            file_size=None,
            message=f"Export job {job_id} not found.",
        )

    export_format = ExportFormat(job.export_format) if job.export_format else ExportFormat.NDJSON
    export_level = resolve_job_level(job)

    file_size: int | None = None
    if job.result and isinstance(job.result, dict):
        size = job.result.get("file_size")
        if isinstance(size, int):
            file_size = size

    return ExportStatusResult(
        job_id=job.job_id,
        status=job.status.value,
        channel_id=job.channel_id,
        level=export_level.value,
        format=export_format.value,
        download_url=job.download_url,
        file_size=file_size,
        message=job.error or f"Status: {job.status.value}",
    )


# ---------------------------------------------------------------------------
# F6: Scheduled Digests — MCP tools
# ---------------------------------------------------------------------------


def _digest_to_info(sub: Any) -> DigestSubscriptionInfo:
    from tg_parser.domain.models import subscription_target_from_digest

    resolved = subscription_target_from_digest(sub)
    return DigestSubscriptionInfo(
        id=sub.id,
        owner_id=sub.owner_id,
        chat_id=sub.chat_id,
        channel_id=sub.channel_id,
        target_kind=resolved.kind,
        name=sub.name,
        channel_ids=list(sub.channel_ids),
        mode=sub.mode.value if hasattr(sub.mode, "value") else str(sub.mode),
        topic_ids=list(sub.topic_ids) if sub.topic_ids else None,
        cron_expression=sub.cron_expression,
        timezone=sub.timezone,
        format=sub.format.value,
        language=sub.language,
        is_active=sub.is_active,
        last_sent_at=sub.last_sent_at.isoformat() if sub.last_sent_at else None,
        last_digest_cursor=sub.last_digest_cursor.isoformat() if sub.last_digest_cursor else None,
        workspace_id=getattr(sub, "workspace_id", None),
    )


@mcp.tool()
async def subscribe_digest(
    name: str,
    channel_ids: list[str],
    chat_id: int | None = None,
    target: dict | None = None,
    cron_expression: str = "0 9 * * *",
    timezone: str = "UTC",
    format: str = "summary",
    language: str = "ru",
    mode: str = "channel",
    topic_ids: list[str] | None = None,
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> SubscribeDigestResult:
    """Create or update a recurring digest subscription (F6 + F5-C topic-digest).

    The subscription is owned by the calling user and delivered to ``chat_id``
    on the cron schedule. For private chats ``chat_id`` equals the user's
    Telegram id; for groups/supergroups it is a negative integer (Telegram
    convention). Each ``channel_id`` must be accessible by the caller
    (admin sees all, regular user sees only owned channels).

    Wave 1 step 3 (BUG-022 + ENH-9):

    - Idempotent on the ``(owner_id, name)`` natural key. Re-calling
      with the same ``name`` updates the existing subscription instead
      of creating a duplicate; response carries ``created=False`` and
      ``changed_fields=[...]`` listing the Pydantic fields that
      changed.
    - ``workspace_id`` is an optional FK to an existing workspace the
      caller owns (admin: any workspace). Unknown / foreign
      ``workspace_id`` yields a 404-like ``WorkspaceNotFound`` error.

    Args:
        name: Human-readable subscription name (natural-key idempotent).
        channel_ids: One or more channel ids (or @usernames) to digest.
        chat_id: Telegram chat id to deliver into.
        cron_expression: Standard 5-field cron (default '0 9 * * *' = 09:00 daily).
        timezone: IANA timezone for the cron (default 'UTC').
        format: 'summary' | 'bullets' | 'detailed' (default 'summary').
        language: Output language code (default 'ru').
        mode: 'channel' (default, raw-document F6 digest) | 'topic' (ADR-0019
            evolving topic-summary-delta digest). Topic mode requires a
            non-empty ``topic_ids`` and every topic must be visible to the
            caller. Changing the mode of an existing subscription resets its
            digest cursor (M3).
        topic_ids: Explicit topic ids for ``mode='topic'`` (ignored otherwise).
        workspace_id: Optional workspace UUID context (ENH-9).
    """
    from tg_parser.auth.ownership import (
        PermissionDenied,
        WorkspaceNotFound,
        assert_channel_access,
        assert_topic_access,
    )
    from tg_parser.domain.models import (
        DigestFormat,
        DigestMode,
        SubscriptionTargetConflictError,
        resolve_subscription_target,
    )
    from tg_parser.services.background_scheduler import (
        get_scheduler,
        register_digest_subscription,
        unregister_digest_subscription,
    )
    from tg_parser.services.db_context import digest_subscription_repo, workspace_repo
    from tg_parser.services.digest_service import DigestService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    try:
        resolved_target = resolve_subscription_target(chat_id=chat_id, target=target)
    except SubscriptionTargetConflictError as exc:
        return SubscribeDigestResult(success=False, subscription=None, message=str(exc))
    except ValueError as exc:
        return SubscribeDigestResult(success=False, subscription=None, message=str(exc))

    if not name or not name.strip():
        return SubscribeDigestResult(success=False, subscription=None, message="name is required")
    if not channel_ids:
        return SubscribeDigestResult(
            success=False, subscription=None, message="channel_ids must be non-empty"
        )

    normalized, channel_error = _validate_source_channel_ids(channel_ids)
    if channel_error is not None:
        return SubscribeDigestResult(success=False, subscription=None, message=channel_error)
    if not normalized:
        return SubscribeDigestResult(
            success=False,
            subscription=None,
            message="channel_ids must contain at least one channel",
        )

    for cid in normalized:
        try:
            await assert_channel_access(user, cid)
        except PermissionDenied as exc:
            return SubscribeDigestResult(
                success=False,
                subscription=None,
                message=f"{exc.message} (channel_id={cid})",
            )

    try:
        format_enum = DigestFormat(format)
    except ValueError:
        return SubscribeDigestResult(
            success=False,
            subscription=None,
            message=(
                f"invalid format: {format!r}; expected one of {[fm.value for fm in DigestFormat]}"
            ),
        )

    try:
        mode_enum = DigestMode(mode)
    except ValueError:
        return SubscribeDigestResult(
            success=False,
            subscription=None,
            message=(f"invalid mode: {mode!r}; expected one of {[m.value for m in DigestMode]}"),
        )

    # ADR-0019 topic-mode: require non-empty topic_ids and verify the caller
    # can see each topic (visible if it owns >=1 of the topic's sources).
    normalized_topic_ids: list[str] | None = None
    if mode_enum == DigestMode.TOPIC:
        clean_topics = [t.strip() for t in (topic_ids or []) if t and t.strip()]
        if not clean_topics:
            return SubscribeDigestResult(
                success=False,
                subscription=None,
                message="mode='topic' requires a non-empty topic_ids",
            )
        from tg_parser.services.db_context import processing_repos

        async with processing_repos() as (_proc_repo, tc_repo, _bundle_repo, _dbp):
            for tid in clean_topics:
                card = await tc_repo.get_by_id(tid)
                if card is None:
                    return SubscribeDigestResult(
                        success=False,
                        subscription=None,
                        message=f"topic not found: {tid}",
                    )
                try:
                    await assert_topic_access(user, card.sources)
                except PermissionDenied as exc:
                    return SubscribeDigestResult(
                        success=False,
                        subscription=None,
                        message=f"{exc.message} (topic_id={tid})",
                    )
        normalized_topic_ids = clean_topics
    elif topic_ids:
        return SubscribeDigestResult(
            success=False,
            subscription=None,
            message="topic_ids is only valid when mode='topic'",
        )

    # Pre-validate cron/timezone before the DB write so a bad spec
    # never leaves a half-written row behind.
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        from apscheduler.triggers.cron import CronTrigger

        try:
            CronTrigger.from_crontab(cron_expression, timezone=ZoneInfo(timezone))
        except (ValueError, ZoneInfoNotFoundError) as exc:
            return SubscribeDigestResult(
                success=False,
                subscription=None,
                message=(
                    f"cron/timezone validation failed: invalid cron task spec "
                    f"({cron_expression!r} / tz={timezone!r}): {exc}"
                ),
            )
    except ImportError:
        logger.debug("mcp_subscribe_digest_cron_prevalidate_skipped", exc_info=True)

    try:
        async with digest_subscription_repo() as (sub_repo, _db):
            if workspace_id is not None:
                # workspace_repo() opens its own session against the same
                # ingestion DB; the validation runs in a short-lived
                # context to avoid leaking the session beyond subscribe().
                async with workspace_repo() as (ws_repo_inst, _db2):
                    service = DigestService(
                        processed_repo=None,
                        subscription_repo=sub_repo,
                        prompt_loader=None,
                        llm_client_factory=None,
                        workspace_repo=ws_repo_inst,
                    )
                    result = await service.subscribe(
                        owner_id=user.id,
                        target=resolved_target,
                        name=name.strip(),
                        channel_ids=normalized,
                        cron_expression=cron_expression.strip(),
                        timezone=timezone.strip(),
                        format=format_enum,
                        language=language.strip(),
                        mode=mode_enum,
                        topic_ids=normalized_topic_ids,
                        workspace_id=workspace_id,
                        is_admin=user.is_admin,
                    )
            else:
                service = DigestService(
                    processed_repo=None,
                    subscription_repo=sub_repo,
                    prompt_loader=None,
                    llm_client_factory=None,
                    workspace_repo=None,
                )
                result = await service.subscribe(
                    owner_id=user.id,
                    target=resolved_target,
                    name=name.strip(),
                    channel_ids=normalized,
                    cron_expression=cron_expression.strip(),
                    timezone=timezone.strip(),
                    format=format_enum,
                    language=language.strip(),
                    mode=mode_enum,
                    topic_ids=normalized_topic_ids,
                    workspace_id=None,
                    is_admin=user.is_admin,
                )
    except WorkspaceNotFound as exc:
        return SubscribeDigestResult(
            success=False,
            subscription=None,
            message=exc.message,
        )
    except SQLAlchemyError as exc:
        logger.exception("mcp_subscribe_digest_persist_failed")
        return SubscribeDigestResult(
            success=False,
            subscription=None,
            message=f"failed to persist subscription: {exc}",
        )

    # (Re-)register the scheduler job on every successful subscribe so
    # cron/timezone edits propagate to the running scheduler. If the
    # validation fails we surface the error and roll the row back to
    # the pre-subscribe state where possible.
    try:
        unregister_digest_subscription(
            result.subscription.id, reason="mcp_subscribe_digest_reregister"
        )
    except Exception:
        logger.debug("mcp_subscribe_digest_unregister_pre_register_failed", exc_info=True)
    try:
        register_digest_subscription(result.subscription, get_scheduler())
    except ValueError as exc:
        return SubscribeDigestResult(
            success=False,
            subscription=_digest_to_info(result.subscription),
            message=f"cron/timezone validation failed: {exc}",
            digest_id=result.subscription.id,
            created=result.created,
            changed_fields=list(result.changed_fields),
        )

    logger.info(
        "mcp_subscribe_digest_done",
        subscription_id=result.subscription.id,
        owner_id=result.subscription.owner_id,
        channel_count=len(result.subscription.channel_ids),
        created=result.created,
        changed_fields=result.changed_fields,
        workspace_id=workspace_id,
    )
    verb = "created" if result.created else "updated"
    return SubscribeDigestResult(
        success=True,
        subscription=_digest_to_info(result.subscription),
        message=(
            f"Subscription '{result.subscription.name}' {verb}. "
            f"Schedule: {result.subscription.cron_expression} "
            f"({result.subscription.timezone}). "
            f"Channels: {len(result.subscription.channel_ids)}."
        ),
        digest_id=result.subscription.id,
        created=result.created,
        changed_fields=list(result.changed_fields),
    )


@mcp.tool()
@guard_read_tool
async def list_digests(
    offset: int = 0,
    limit: int | None = None,
    ctx: Context | None = None,
) -> ListDigestsResult:
    """List digest subscriptions (F6).

    Admins see every subscription in the system; regular users see only their
    own. Inactive (paused) subscriptions are included so the caller can
    inspect / re-create them.

    Args:
        offset: Number of subscriptions to skip (default 0). Use for pagination.
        limit: Max subscriptions per page. Omitted / None returns every
            subscription in one page (bit-for-bit backward compatible); pass a
            limit to paginate. When a further page exists ``pagination_pending``
            carries the advanced offset (TD-D-02 / #40 symmetry with the bot).
    """
    from tg_parser.services.db_context import digest_subscription_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    async with digest_subscription_repo() as (repo, _db):
        if user.is_admin:
            subs = await repo.list_all()
        else:
            subs = await repo.list_by_owner(user.id)

    infos = [_digest_to_info(s) for s in subs]
    offset, limit = clamp_page_bounds(offset, limit)
    page, total, has_more = paginate_items(infos, offset=offset, limit=limit)
    pagination_pending: dict[str, Any] | None = None
    if has_more:
        pagination_pending = build_pagination_pending(
            "list_digests",
            {"offset": offset, "limit": limit},
            total=total,
            offset=offset,
            limit=limit,
        )

    return ListDigestsResult(
        count=total,
        total=total,
        offset=offset,
        limit=limit,
        has_more=has_more,
        items=page,
        pagination_pending=pagination_pending,
    )


@mcp.tool()
async def unsubscribe_digest(
    subscription_id: str,
    ctx: Context | None = None,
) -> UnsubscribeDigestResult:
    """Delete a digest subscription by id (F6).

    Owner-only for non-admins; admins can delete any subscription. The
    matching scheduler job is removed atomically — the next reconciliation
    tick is *not* required for the deletion to take effect inside the bot
    process.
    """
    from tg_parser.services.background_scheduler import unregister_digest_subscription
    from tg_parser.services.db_context import digest_subscription_repo

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    sub_id = subscription_id.strip()
    if not sub_id:
        return UnsubscribeDigestResult(
            success=False,
            subscription_id=subscription_id,
            message="subscription_id is required",
        )

    async with digest_subscription_repo() as (repo, _db):
        existing = await repo.get(sub_id)
        if existing is None:
            return UnsubscribeDigestResult(
                success=False,
                subscription_id=sub_id,
                message=f"Subscription {sub_id!r} not found.",
            )
        if not user.is_admin and existing.owner_id != user.id:
            return UnsubscribeDigestResult(
                success=False,
                subscription_id=sub_id,
                message="Permission denied (owner-only).",
            )
        deleted = await repo.delete(sub_id)

    if deleted:
        # BUG-035: synchronously invalidate the in-process scheduler job
        # **after** the DB delete commits so the very next cron tick that
        # fires inside *this* process becomes a no-op (idempotent: if the
        # reconcile loop already removed the job it logs at debug and
        # returns False; if APScheduler raises ``JobLookupError`` it is
        # swallowed inside ``remove_task``).  In a cross-process
        # MCP↔bot deployment the bot's scheduler still has the job until
        # its reconcile loop next ticks (≤ ``digest_refresh_interval``
        # seconds) — that gap is closed by the existing tick-time DB
        # re-check in ``run_scheduled_digests_task`` which bails with
        # ``status="not_found"`` for any tick that fires after the row
        # is gone (anti-regression covered by the new test suite).
        unregister_digest_subscription(sub_id, reason="mcp_unsubscribe_digest")
        return UnsubscribeDigestResult(
            success=True,
            subscription_id=sub_id,
            message=f"Subscription {sub_id!r} deleted.",
        )
    return UnsubscribeDigestResult(
        success=False,
        subscription_id=sub_id,
        message=f"Subscription {sub_id!r} delete failed.",
    )


# ---------------------------------------------------------------------------
# F11: Topic Watchlist — MCP tools
# ---------------------------------------------------------------------------


def _interest_to_info(interest: Any) -> WatchInterestInfo:
    from tg_parser.domain.models import subscription_target_from_watch

    resolved = subscription_target_from_watch(interest)
    return WatchInterestInfo(
        id=interest.id,
        user_id=interest.user_id,
        chat_id=interest.chat_id,
        channel_id=interest.channel_id,
        target_kind=resolved.kind,
        title=interest.title,
        description=interest.description,
        keywords=list(interest.keywords),
        exclude_keywords=list(interest.exclude_keywords),
        channel_ids=list(interest.channel_ids),
        threshold=interest.threshold,
        notify_mode=interest.notify_mode.value,
        is_active=interest.is_active,
        last_checked_at=interest.last_checked_at.isoformat() if interest.last_checked_at else None,
        last_match_at=interest.last_match_at.isoformat() if interest.last_match_at else None,
        created_at=interest.created_at.isoformat() if interest.created_at else None,
        workspace_id=getattr(interest, "workspace_id", None),
    )


def _watch_match_to_info(match: Any) -> WatchMatchInfo:
    return WatchMatchInfo(
        id=match.id,
        interest_id=match.interest_id,
        source_ref=match.source_ref,
        channel_id=match.channel_id,
        keyword_score=match.keyword_score,
        semantic_score=match.semantic_score,
        combined_score=match.combined_score,
        notified=match.notified,
        created_at=match.created_at.isoformat() if match.created_at else None,
    )


@mcp.tool()
async def subscribe_watchlist(
    title: str,
    channel_ids: list[str],
    chat_id: int | None = None,
    target: dict | None = None,
    keywords: list[str] | None = None,
    description: str | None = None,
    exclude_keywords: list[str] | None = None,
    threshold: float | None = None,
    workspace_id: str | None = None,
    ctx: Context | None = None,
) -> SubscribeWatchlistResult:
    """Create or update a persistent thematic alert (F11 Topic Watchlist).

    The interest is owned by the calling user. After every incremental
    pipeline tick, new ProcessedDocuments from the listed channels are
    scored against this interest using a hybrid keyword + semantic match;
    scores at or above ``threshold`` are saved in ``watch_matches`` and
    pushed to ``chat_id`` via the bot (notify_mode=instant).

    Wave 1 step 3 (BUG-022 + ENH-9):

    - Idempotent on the ``(user_id, title)`` natural key. Re-calling
      with the same ``title`` updates the existing interest instead
      of creating a duplicate; response carries ``created=False`` and
      ``changed_fields=[...]``.
    - ``workspace_id`` is an optional FK to an existing workspace the
      caller owns (admin: any workspace). Unknown / foreign
      ``workspace_id`` yields a 404-like ``WorkspaceNotFound`` error.

    Args:
        title: Short human label (natural-key idempotent).
        channel_ids: Non-empty list of channels to watch (must be accessible).
        chat_id: Telegram chat to deliver pushes into. For private chats this
            equals the user's Telegram id; for groups/supergroups the bot must
            be a member of that chat.
        keywords: Optional positive keywords (recall-like overlap component).
        description: Optional free-form text used as the embedding source. If
            omitted, the embedding falls back to ``title`` + ``keywords``.
        exclude_keywords: Optional negative filter — any matching token zeroes
            the score for that document.
        threshold: Combined-score cutoff in [0, 1]. Omit to auto-calibrate from
            the channel corpus score distribution (ADR 0012); falls back to
            ``settings.watchlist_default_threshold`` when calibration is disabled.
            Lower = more matches (less precise); higher = fewer (more precise).
        workspace_id: Optional workspace UUID context (ENH-9).
    """
    from tg_parser.auth.ownership import (
        PermissionDenied,
        WorkspaceNotFound,
        assert_channel_access,
    )
    from tg_parser.domain.models import SubscriptionTargetConflictError, resolve_subscription_target
    from tg_parser.services.db_context import watchlist_repos, workspace_repo
    from tg_parser.services.watchlist_service import make_watchlist_service

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    try:
        resolved_target = resolve_subscription_target(chat_id=chat_id, target=target)
    except SubscriptionTargetConflictError as exc:
        return SubscribeWatchlistResult(success=False, interest=None, message=str(exc))
    except ValueError as exc:
        return SubscribeWatchlistResult(success=False, interest=None, message=str(exc))

    if not title or not title.strip():
        return SubscribeWatchlistResult(success=False, interest=None, message="title is required")
    if not channel_ids:
        return SubscribeWatchlistResult(
            success=False, interest=None, message="channel_ids must be non-empty"
        )
    if threshold is not None and (threshold < 0.0 or threshold > 1.0):
        return SubscribeWatchlistResult(
            success=False,
            interest=None,
            message=f"threshold must be in [0.0, 1.0], got {threshold}",
        )

    normalized, channel_error = _validate_source_channel_ids(channel_ids)
    if channel_error is not None:
        return SubscribeWatchlistResult(success=False, interest=None, message=channel_error)
    if not normalized:
        return SubscribeWatchlistResult(
            success=False,
            interest=None,
            message="channel_ids must contain at least one non-empty channel",
        )

    for cid in normalized:
        try:
            await assert_channel_access(user, cid)
        except PermissionDenied as exc:
            return SubscribeWatchlistResult(
                success=False,
                interest=None,
                message=f"{exc.message} (channel_id={cid})",
            )

    try:
        async with watchlist_repos() as (
            interest_repo,
            match_repo,
            processed_doc_repo,
            embedding_repo,
            _db,
        ):
            if workspace_id is not None:
                async with workspace_repo() as (ws_repo_inst, _db2):
                    service = make_watchlist_service(
                        interest_repo=interest_repo,
                        match_repo=match_repo,
                        processed_doc_repo=processed_doc_repo,
                        embedding_repo=embedding_repo,
                        workspace_repo=ws_repo_inst,
                    )
                    try:
                        result = await service.subscribe(
                            user_id=user.id,
                            target=resolved_target,
                            title=title.strip(),
                            channel_ids=normalized,
                            keywords=list(keywords or []),
                            description=description,
                            exclude_keywords=list(exclude_keywords or []),
                            threshold=threshold,
                            workspace_id=workspace_id,
                            is_admin=user.is_admin,
                        )
                    finally:
                        await service.aclose()
            else:
                service = make_watchlist_service(
                    interest_repo=interest_repo,
                    match_repo=match_repo,
                    processed_doc_repo=processed_doc_repo,
                    embedding_repo=embedding_repo,
                )
                try:
                    result = await service.subscribe(
                        user_id=user.id,
                        target=resolved_target,
                        title=title.strip(),
                        channel_ids=normalized,
                        keywords=list(keywords or []),
                        description=description,
                        exclude_keywords=list(exclude_keywords or []),
                        threshold=threshold,
                        workspace_id=None,
                        is_admin=user.is_admin,
                    )
                finally:
                    await service.aclose()
    except WorkspaceNotFound as exc:
        return SubscribeWatchlistResult(
            success=False,
            interest=None,
            message=exc.message,
        )
    except SQLAlchemyError as exc:
        logger.exception("mcp_subscribe_watchlist_persist_failed")
        return SubscribeWatchlistResult(
            success=False,
            interest=None,
            message=f"failed to persist interest: {exc}",
        )

    logger.info(
        "mcp_subscribe_watchlist_done",
        interest_id=result.interest.id,
        owner_id=result.interest.user_id,
        channel_count=len(result.interest.channel_ids),
        created=result.created,
        changed_fields=result.changed_fields,
        workspace_id=workspace_id,
    )
    verb = "created" if result.created else "updated"
    cal_msg = ""
    cal_payload: dict[str, object] | None = None
    if result.threshold_calibration is not None:
        cal = result.threshold_calibration
        cal_payload = {
            "suggested_threshold": cal.suggested_threshold,
            "scored_docs": cal.scored_docs,
            "max_combined": cal.max_combined,
            "would_match": cal.would_match,
            "target_matches": cal.target_matches,
            "confidence": cal.confidence,
            "strategy": cal.strategy,
            "fallback_used": cal.fallback_used,
            "reason": cal.reason,
            "floor_applied": cal.floor_applied,
            "pre_floor_threshold": cal.pre_floor_threshold,
        }
        cal_msg = (
            f" Calibrated threshold {cal.suggested_threshold} "
            f"(would_match={cal.would_match}, confidence={cal.confidence})."
        )
    return SubscribeWatchlistResult(
        success=True,
        interest=_interest_to_info(result.interest),
        message=(
            f"Interest {result.interest.title!r} {verb}. "
            f"Channels: {len(result.interest.channel_ids)}, "
            f"threshold: {result.interest.threshold}.{cal_msg}"
        ),
        watchlist_id=result.interest.id,
        created=result.created,
        changed_fields=list(result.changed_fields),
        threshold_calibration=cal_payload,
    )


@mcp.tool()
@guard_read_tool
async def list_watchlists(
    offset: int = 0,
    limit: int | None = None,
    is_active: bool | None = None,
    ctx: Context | None = None,
) -> ListWatchlistsResult:
    """List the caller's topic watchlists (F11).

    Admins see every interest in the system; regular users see only their
    own. Inactive (soft-deleted) interests are included so the caller can
    inspect / re-create them. Pass ``is_active=True`` for only active
    interests, ``is_active=False`` for only inactive; omit / ``None`` keeps
    the historical «all, including inactive» behaviour.

    Telemetry note (ENH-001): each interest's ``last_checked_at`` is a
    matcher-liveness signal — "last tick this interest was evaluated" — and
    advances on EVERY hourly tick covering a watched channel, even quiet ones
    with no new docs. It is not "last match" (use ``last_match_at``) and is
    not advanced by the manual ``trigger_pipeline`` path (which doesn't run
    the matcher). A stale ``last_checked_at`` therefore means the scheduler
    tick isn't running, not that the matcher is broken.

    Args:
        offset: Number of interests to skip (default 0). Use for pagination.
        limit: Max interests per page. Omitted / None returns every interest
            in one page (bit-for-bit backward compatible); pass a limit to
            paginate. When a further page exists ``pagination_pending`` carries
            the advanced offset (TD-D-02 / #40 symmetry with the bot).
        is_active: Optional filter. ``None`` (default) returns all interests
            including inactive; ``True`` only active; ``False`` only inactive.
    """
    from tg_parser.services.db_context import watchlist_repos

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    async with watchlist_repos() as (
        interest_repo,
        _match_repo,
        _proc_repo,
        _emb_repo,
        _db,
    ):
        if user.is_admin:
            interests = await interest_repo.list_all()
        else:
            interests = await interest_repo.list_for_user(user.id)

    if is_active is not None:
        interests = [i for i in interests if i.is_active == is_active]

    infos = [_interest_to_info(i) for i in interests]
    offset, limit = clamp_page_bounds(offset, limit)
    page, total, has_more = paginate_items(infos, offset=offset, limit=limit)
    pagination_pending: dict[str, Any] | None = None
    if has_more:
        pagination_pending = build_pagination_pending(
            "list_watchlists",
            {"offset": offset, "limit": limit, "is_active": is_active},
            total=total,
            offset=offset,
            limit=limit,
        )

    return ListWatchlistsResult(
        count=total,
        total=total,
        offset=offset,
        limit=limit,
        has_more=has_more,
        items=page,
        pagination_pending=pagination_pending,
    )


@mcp.tool()
async def unsubscribe_watchlist(
    interest_id: str,
    ctx: Context | None = None,
) -> UnsubscribeWatchlistResult:
    """Soft-delete a topic watchlist by id (F11).

    Owner-only for non-admins; admins can delete any interest. Soft-delete
    preserves match history (``watch_matches`` rows stay) so historical
    queries continue to work.
    """
    from tg_parser.services.db_context import watchlist_repos
    from tg_parser.services.watchlist_service import make_watchlist_service

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    target_id = (interest_id or "").strip()
    if not target_id:
        return UnsubscribeWatchlistResult(
            success=False,
            interest_id=interest_id,
            message="interest_id is required",
        )

    async with watchlist_repos() as (
        interest_repo,
        match_repo,
        processed_doc_repo,
        embedding_repo,
        _db,
    ):
        service = make_watchlist_service(
            interest_repo=interest_repo,
            match_repo=match_repo,
            processed_doc_repo=processed_doc_repo,
            embedding_repo=embedding_repo,
            with_embedding_client=False,
        )
        try:
            deleted, error = await service.delete_interest_for_user(
                target_id,
                requesting_user_id=user.id,
                is_admin=user.is_admin,
            )
        finally:
            await service.aclose()

    if deleted:
        return UnsubscribeWatchlistResult(
            success=True,
            interest_id=target_id,
            message=f"Interest {target_id!r} deactivated.",
        )
    return UnsubscribeWatchlistResult(
        success=False,
        interest_id=target_id,
        message=error or "delete failed",
    )


@mcp.tool()
@guard_read_tool
async def get_watchlist_matches(
    interest_id: str,
    since_iso: str | None = None,
    ctx: Context | None = None,
) -> GetWatchlistMatchesResult:
    """Return saved matches for a watchlist interest (F11).

    Owner-only for non-admins; admins can read any interest. ``since_iso`` is
    an optional ISO-8601 datetime filter (``created_at >= since_iso``) used
    for incremental polling without dropping the persistent log.
    """
    from datetime import datetime as _dt

    from tg_parser.services.db_context import watchlist_repos
    from tg_parser.services.watchlist_service import make_watchlist_service

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    target_id = (interest_id or "").strip()
    if not target_id:
        return GetWatchlistMatchesResult(
            count=0,
            interest_id=interest_id,
            matches=[],
        )

    parsed_since: Any = None
    if since_iso:
        try:
            parsed_since = _dt.fromisoformat(since_iso)
        except ValueError:
            return GetWatchlistMatchesResult(
                count=0,
                interest_id=target_id,
                matches=[],
            )

    async with watchlist_repos() as (
        interest_repo,
        match_repo,
        processed_doc_repo,
        embedding_repo,
        _db,
    ):
        service = make_watchlist_service(
            interest_repo=interest_repo,
            match_repo=match_repo,
            processed_doc_repo=processed_doc_repo,
            embedding_repo=embedding_repo,
            with_embedding_client=False,
        )
        try:
            interest = await service.get_interest(target_id)
            if interest is None:
                return GetWatchlistMatchesResult(
                    count=0,
                    interest_id=target_id,
                    matches=[],
                )
            if not user.is_admin and interest.user_id != user.id:
                return GetWatchlistMatchesResult(
                    count=0,
                    interest_id=target_id,
                    matches=[],
                )
            matches = await service.get_matches(target_id, since=parsed_since)
        finally:
            await service.aclose()

    return GetWatchlistMatchesResult(
        count=len(matches),
        interest_id=target_id,
        matches=[_watch_match_to_info(m) for m in matches],
    )


@mcp.tool()
async def backfill_watchlist(
    interest_id: str,
    since_iso: str | None = None,
    limit: int | None = None,
    dry_run: bool = True,
    confirm: bool = False,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """Retroactively score a watchlist interest against historical docs (ADR-0011).

    The scheduler only scores documents that become *new* within a tick, so a
    corpus ingested before the interest existed is never matched (DIAG
    2026-06-07 hypothesis B2). This tool walks every watched channel's
    ``processed_documents`` since ``since_iso`` (default: the full corpus — no
    lower date bound), scores the whole matched corpus with the hybrid matcher,
    and — when ``dry_run`` is False — silently persists ALL new matches
    (idempotently; ``notified=True`` so there is NO retroactive push).

    Owner-only for non-admins; admins can backfill any interest.

    Args:
        interest_id: Interest UUID to rescore.
        since_iso: Optional ISO-8601 cutoff; only docs processed at/after this
            are scored. Defaults to the full corpus (no lower date bound), so a
            freshly created interest is scored against its whole history.
        limit: Optional newest-first cap on docs to score. ADR-0011 default is
            uncapped — the whole matched corpus is scored.
        dry_run: When True (default) only previews — no rows written, no push.
            The ``would_match`` / ``max_combined`` fields show the impact.
        confirm: Required (``True``) to run a mutating apply (``dry_run=False``).
            This is a bulk, retroactive op; without confirmation it is rejected.

    Returns:
        A dict with ``scored_docs``, ``candidates``, ``inserted``,
        ``max_combined``, ``would_match``, ``dry_run`` (and ``error`` on
        failure or a missing confirmation).
    """
    from datetime import datetime as _dt

    from tg_parser.services.db_context import watchlist_repos
    from tg_parser.services.watchlist_service import make_watchlist_service

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))

    target_id = (interest_id or "").strip()
    if not target_id:
        return {"interest_id": interest_id, "error": "interest_id is required"}

    parsed_since: Any = None
    if since_iso:
        try:
            parsed_since = _dt.fromisoformat(since_iso.replace("Z", "+00:00"))
        except ValueError:
            return {"interest_id": target_id, "error": f"invalid since_iso: {since_iso!r}"}

    # ADR-0011: apply is a bulk, mutating, retroactive op — require explicit
    # confirmation before persisting anything.
    if not dry_run and not confirm:
        return {
            "interest_id": target_id,
            "error": "confirmation required: pass confirm=true to apply a retroactive backfill",
        }

    async with watchlist_repos() as (
        interest_repo,
        match_repo,
        processed_doc_repo,
        embedding_repo,
        _db,
    ):
        service = make_watchlist_service(
            interest_repo=interest_repo,
            match_repo=match_repo,
            processed_doc_repo=processed_doc_repo,
            embedding_repo=embedding_repo,
        )
        try:
            interest = await service.get_interest(target_id)
            if interest is None:
                return {"interest_id": target_id, "error": "interest not found"}
            if not user.is_admin and interest.user_id != user.id:
                return {"interest_id": target_id, "error": "permission denied (owner-only)"}
            result = await service.backfill_interest(
                target_id,
                since=parsed_since,
                limit=limit,
                dry_run=dry_run,
            )
        finally:
            await service.aclose()

    return {
        "interest_id": result.interest_id,
        "scored_docs": result.scored_docs,
        "candidates": result.candidates,
        "inserted": result.inserted,
        "max_combined": result.max_combined,
        "would_match": result.would_match,
        "dry_run": result.dry_run,
        "error": result.error,
    }


# ---------------------------------------------------------------------------
# F4-B Core: Workspaces — result models
# ---------------------------------------------------------------------------


class WorkspaceInfo(BaseModel):
    """Public projection of a :class:`Workspace`."""

    id: str
    owner_id: str
    name: str
    description: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ListWorkspacesResult(BaseModel):
    """Result of ``list_workspaces`` / ``list_all_workspaces``."""

    count: int
    workspaces: list[WorkspaceInfo]


class CreateWorkspaceResult(BaseModel):
    """Result of ``create_workspace``."""

    success: bool
    workspace: WorkspaceInfo | None = None
    message: str


class RenameWorkspaceResult(BaseModel):
    """Result of ``rename_workspace``."""

    success: bool
    workspace: WorkspaceInfo | None = None
    message: str


class DeleteWorkspaceResult(BaseModel):
    """Result of ``delete_workspace``."""

    success: bool
    workspace_id: str
    message: str


class WorkspaceSourceOpResult(BaseModel):
    """Result of ``add_workspace_source`` / ``remove_workspace_source``."""

    success: bool
    workspace_id: str
    channel_id: str
    changed: bool
    message: str


class ListWorkspaceSourcesResult(BaseModel):
    """Result of ``list_workspace_sources``."""

    workspace_id: str
    count: int
    channel_ids: list[str]


def _workspace_to_info(ws: Any) -> WorkspaceInfo:
    return WorkspaceInfo(
        id=ws.id,
        owner_id=ws.owner_id,
        name=ws.name,
        description=ws.description,
        created_at=ws.created_at.isoformat() if ws.created_at else None,
        updated_at=ws.updated_at.isoformat() if ws.updated_at else None,
    )


# ---------------------------------------------------------------------------
# F4-B Core: Workspaces — MCP tools
# ---------------------------------------------------------------------------


@mcp.tool()
@guard_read_tool
async def list_workspaces(ctx: Context | None = None) -> ListWorkspacesResult:
    """List the caller's workspaces (F4-B Core).

    Admins see only their own here; cross-user inspection happens via
    :func:`list_all_workspaces`.
    """
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    async with workspace_repo() as (repo, _db):
        service = WorkspaceService(repo)
        workspaces = await service.list_workspaces(user)
    return ListWorkspacesResult(
        count=len(workspaces),
        workspaces=[_workspace_to_info(ws) for ws in workspaces],
    )


@mcp.tool()
async def create_workspace(
    name: str,
    description: str | None = None,
    ctx: Context | None = None,
) -> CreateWorkspaceResult:
    """Create a new workspace owned by the caller (F4-B Core).

    ``name`` must be unique within the caller's workspaces (UNIQUE
    ``(owner_id, name)`` — per-owner namespace). Returns a structured error
    on duplicates or whitespace-only names; never raises.
    """
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            ws = await service.create_workspace(user, name=name, description=description)
    except ValueError as exc:
        return CreateWorkspaceResult(success=False, workspace=None, message=str(exc))
    except SQLAlchemyError as exc:
        logger.exception("mcp_create_workspace_failed")
        return CreateWorkspaceResult(
            success=False,
            workspace=None,
            message=f"failed to create workspace: {exc}",
        )
    logger.info("mcp_workspace_created", workspace_id=ws.id, owner_id=ws.owner_id)
    return CreateWorkspaceResult(
        success=True,
        workspace=_workspace_to_info(ws),
        message=f"Workspace {ws.name!r} created.",
    )


@mcp.tool()
async def rename_workspace(
    workspace_id: str,
    new_name: str,
    ctx: Context | None = None,
) -> RenameWorkspaceResult:
    """Rename an owned workspace (F4-B Core)."""
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            ws = await service.rename_workspace(user, workspace_id, new_name)
    except WorkspaceNotFound:
        return RenameWorkspaceResult(
            success=False,
            workspace=None,
            message=f"Workspace {workspace_id} not found",
        )
    except ValueError as exc:
        return RenameWorkspaceResult(success=False, workspace=None, message=str(exc))
    except SQLAlchemyError as exc:
        logger.exception("mcp_rename_workspace_failed")
        return RenameWorkspaceResult(
            success=False,
            workspace=None,
            message=f"failed to rename workspace: {exc}",
        )
    return RenameWorkspaceResult(
        success=True,
        workspace=_workspace_to_info(ws),
        message=f"Workspace {ws.id} renamed to {ws.name!r}.",
    )


@mcp.tool()
async def delete_workspace(
    workspace_id: str,
    ctx: Context | None = None,
) -> DeleteWorkspaceResult:
    """Delete an owned workspace (F4-B Core).

    The workspace's M2M membership rows are removed via
    ``ON DELETE CASCADE``; the underlying ``sources`` themselves are
    preserved and remain visible through the null-workspace scope.
    """
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            existed = await service.delete_workspace(user, workspace_id)
    except WorkspaceNotFound:
        return DeleteWorkspaceResult(
            success=False,
            workspace_id=workspace_id,
            message=f"Workspace {workspace_id} not found",
        )
    return DeleteWorkspaceResult(
        success=existed,
        workspace_id=workspace_id,
        message=(
            f"Workspace {workspace_id} deleted."
            if existed
            else f"Workspace {workspace_id} delete failed."
        ),
    )


@mcp.tool()
async def add_workspace_source(
    workspace_id: str,
    channel_id: str,
    ctx: Context | None = None,
) -> WorkspaceSourceOpResult:
    """Attach a channel to a workspace (F4-B Core).

    Idempotent via ``ON CONFLICT DO NOTHING``: ``changed=False`` means the
    channel was already in the workspace. To move a channel between
    workspaces use ``remove_workspace_source`` + ``add_workspace_source``
    (the move is NOT atomic in MVP — O-1 deferred to Wave 1 step 3 / Wave 2).
    """
    from tg_parser.auth.ownership import PermissionDenied, WorkspaceNotFound
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import (
        WorkspaceService,
        WorkspaceSourceNotFound,
    )

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    validated, channel_error = validate_channel_username(channel_id)
    if channel_error is not None:
        return WorkspaceSourceOpResult(
            success=False,
            workspace_id=workspace_id,
            channel_id=str(channel_id or ""),
            changed=False,
            message=channel_error["error"],
        )
    normalized = validated or channel_id
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            inserted = await service.add_source(user, workspace_id, normalized)
    except WorkspaceNotFound:
        return WorkspaceSourceOpResult(
            success=False,
            workspace_id=workspace_id,
            channel_id=normalized,
            changed=False,
            message=f"Workspace {workspace_id} not found",
        )
    except WorkspaceSourceNotFound:
        return WorkspaceSourceOpResult(
            success=False,
            workspace_id=workspace_id,
            channel_id=normalized,
            changed=False,
            message=f"Channel {normalized} not found",
        )
    except PermissionDenied as exc:
        return WorkspaceSourceOpResult(
            success=False,
            workspace_id=workspace_id,
            channel_id=normalized,
            changed=False,
            message=exc.message,
        )
    return WorkspaceSourceOpResult(
        success=True,
        workspace_id=workspace_id,
        channel_id=normalized,
        changed=inserted,
        message=(
            f"Channel {normalized} added to workspace {workspace_id}."
            if inserted
            else f"Channel {normalized} already in workspace {workspace_id}."
        ),
    )


@mcp.tool()
async def remove_workspace_source(
    workspace_id: str,
    channel_id: str,
    ctx: Context | None = None,
) -> WorkspaceSourceOpResult:
    """Detach a channel from a workspace (F4-B Core).

    Removes only the M2M row; the underlying ``sources`` row is preserved
    and remains visible via the null-workspace scope. To move a channel
    between workspaces this is the first call of the documented
    ``remove + add`` pair (Q4 R2 / O-1 deferred — non-atomic gap window).
    """
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import (
        WorkspaceService,
        WorkspaceSourceNotFound,
    )

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    normalized = normalize_channel_id(channel_id) or channel_id
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            removed = await service.remove_source(user, workspace_id, normalized)
    except WorkspaceNotFound:
        return WorkspaceSourceOpResult(
            success=False,
            workspace_id=workspace_id,
            channel_id=normalized,
            changed=False,
            message=f"Workspace {workspace_id} not found",
        )
    except WorkspaceSourceNotFound:
        return WorkspaceSourceOpResult(
            success=False,
            workspace_id=workspace_id,
            channel_id=normalized,
            changed=False,
            message=f"Channel {normalized} not found",
        )
    return WorkspaceSourceOpResult(
        success=True,
        workspace_id=workspace_id,
        channel_id=normalized,
        changed=removed,
        message=(
            f"Channel {normalized} removed from workspace {workspace_id}."
            if removed
            else f"Channel {normalized} was not in workspace {workspace_id}."
        ),
    )


@mcp.tool()
@guard_read_tool
async def list_workspace_sources(
    workspace_id: str,
    ctx: Context | None = None,
) -> ListWorkspaceSourcesResult:
    """List channel_ids attached to a workspace (F4-B Core).

    Returns ``channel_id`` values (not raw ``source_id``) so the result is
    drop-in usable in any F4-A scoped tool's ``channel_id`` parameter.
    """
    from tg_parser.auth.ownership import WorkspaceNotFound
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            channels = await service.list_workspace_sources(user, workspace_id)
    except WorkspaceNotFound:
        return ListWorkspaceSourcesResult(
            workspace_id=workspace_id,
            count=0,
            channel_ids=[],
        )
    return ListWorkspaceSourcesResult(
        workspace_id=workspace_id,
        count=len(channels),
        channel_ids=channels,
    )


@mcp.tool()
@guard_read_tool
async def list_all_workspaces(
    owner_id: str | None = None,
    ctx: Context | None = None,
) -> ListWorkspacesResult:
    """Admin-only: list every workspace in the system (F4-B Core, Q2 EC3).

    Returns the unscoped view. Non-admin callers receive an empty list
    with no error — the surface deliberately mirrors how
    ``list_workspaces`` reports zero rows so that probing the tool name
    cannot reveal whether admin access exists.
    """
    from tg_parser.auth.ownership import PermissionDenied
    from tg_parser.services.db_context import workspace_repo
    from tg_parser.services.workspace_service import WorkspaceService

    user = await resolve_mcp_user(_extract_authenticated_user_id(ctx))
    try:
        async with workspace_repo() as (repo, _db):
            service = WorkspaceService(repo)
            workspaces = await service.list_all_workspaces(user, owner_id=owner_id)
    except PermissionDenied:
        return ListWorkspacesResult(count=0, workspaces=[])
    return ListWorkspacesResult(
        count=len(workspaces),
        workspaces=[_workspace_to_info(ws) for ws in workspaces],
    )


# ---------------------------------------------------------------------------
# T4: MCP Resources
# ---------------------------------------------------------------------------


@mcp.resource("tgparser://channels")
async def resource_channels() -> str:
    """List of connected Telegram channels with statistics."""
    result = await list_channels()
    return json.dumps(
        [ch.model_dump() for ch in result.items],
        ensure_ascii=False,
        indent=2,
    )


@mcp.resource("tgparser://channels/{channel_id}/topics")
async def resource_channel_topics(channel_id: str) -> str:
    """Topics for a specific channel."""
    topics = await list_topics(channel_id=channel_id)
    return json.dumps(
        [t.model_dump() for t in topics.items],
        ensure_ascii=False,
        indent=2,
    )


@mcp.resource("tgparser://topics/{topic_id}")
async def resource_topic(topic_id: str) -> str:
    """Topic card details with the first page of bundle items.

    BUG-109 (a) / R19: the resource takes no paging arguments, so it returns
    the first page (default size) plus ``items_count``, ``has_more`` and
    ``pagination_pending``. The remaining items come from the
    ``get_topic_details`` tool with the ``offset`` / ``limit`` from
    ``pagination_pending.args``.
    """
    detail = await get_topic_details(topic_id)
    if isinstance(detail, str):
        return json.dumps({"error": detail})
    return json.dumps(detail.model_dump(), ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# MCP-specific logging (keep stdout clean for JSON-RPC)
# ---------------------------------------------------------------------------


def _configure_mcp_logging() -> None:
    """Redirect all logging to stderr so stdout carries only JSON-RPC."""
    import structlog

    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
    )

    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    root.setLevel(logging.WARNING)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


async def _run_mcp() -> None:
    """Run MCP server via stdio (local development).

    Lifespan handles Database init/close automatically.
    Logging is redirected to stderr to keep stdout clean for JSON-RPC.
    """
    _configure_mcp_logging()
    await mcp.run_stdio_async()


async def _run_http() -> None:
    """Run MCP server via Streamable HTTP (production).

    Mirrors FastMCP.run_streamable_http_async but wraps the ASGI app with
    :class:`_RequestLifecycleMiddleware` so every request gets permanent
    received/response_sent lifecycle logging (BUG-008).
    """
    import uvicorn

    from tg_parser.config import settings

    app = mcp.streamable_http_app()
    app.add_middleware(_RequestLifecycleMiddleware)

    config = uvicorn.Config(
        app,
        host=settings.mcp_host,
        port=settings.mcp_port,
        log_level=mcp.settings.log_level.lower(),
    )
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(_run_mcp())
