"""BUG-108 (b) / R17 — context ceiling of the Phase 2 discover prompt.

Decision (A), owner 2026-12-02: other channels' topics leave the discover
prompt; Phase 3 cross-channel linking stays. ``CROSS_CHANNEL_TOPICIZATION`` is
the master switch (no context, no Phase 3 when off); other channels' topics go
into the prompt only when ``DISCOVER_CROSS_CHANNEL_CONTEXT`` is on as well.
The system prompt no longer forbids a topic that exists in another channel, and
discovered cards carry ``prompt_name = incremental_discover_v2``.

The orchestrator runs with injected repos; ``_discover_single_batch`` and
``_load_cross_channel_topics`` are the real ones, the LLM is a fake that records
``prompt`` / ``system_prompt``. The prompt shape is therefore checked on the
string the model would actually receive, not on a mock's call args.

The knob is set explicitly in every test (``_set_knob``): ``Settings`` reads
``.env`` and the OS environment, so "the default" is not something a test can
rely on. It is only set when the field exists, so on a tree without the knob
the tests fail on their assertions (FAILED), not on the setup (ERROR).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from structlog.testing import capture_logs

# Imported at collection on purpose: the first ``tg_parser.api`` import runs
# ``configure_logging`` (``cache_logger_on_first_use=True``). Inside a test it
# would cache the service loggers past ``capture_logs``; at collection the
# per-test structlog baseline of conftest overrides it. The orchestrator
# imports ``tg_parser.api.metrics`` lazily, so without this line the log
# assertions depend on which test file ran first.
import tg_parser.api.metrics  # noqa: F401
from tg_parser.config import settings
from tg_parser.config.settings import Settings
from tg_parser.domain.models import (
    Anchor,
    IncrementalTopicizeResult,
    MessageType,
    ProcessedDocument,
    TopicCard,
    TopicType,
)
from tg_parser.processing import topicization as topicization_module
from tg_parser.processing.ports import LLMResponse
from tg_parser.processing.prompt_loader import PromptLoader
from tg_parser.processing.topicization import TopicizationPipelineImpl
from tg_parser.processing.topicization_prompts import INCREMENTAL_DISCOVER_SYSTEM_PROMPT
from tg_parser.services import topicization_service

pytestmark = pytest.mark.asyncio

REPO_ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 4, 12, 0, 0, tzinfo=UTC)
OWN = "own_ch"
DOC_REF = f"tg:{OWN}:post:900"
OWN_TOPIC_IDS = [f"topic:tg:{OWN}:post:{i}" for i in range(1, 6)]
CROSS_SECTION_MARKER = "Topics from OTHER channels"
_SVC = "tg_parser.services.topicization_service"


# ---------------------------------------------------------------------------
# Helpers (own: tests/ is not a package)
# ---------------------------------------------------------------------------


def _set_knob(monkeypatch: pytest.MonkeyPatch, value: bool) -> None:
    if "discover_cross_channel_context" in Settings.model_fields:
        monkeypatch.setattr(settings, "discover_cross_channel_context", value)


def _card(topic_id: str, channel_id: str, title: str) -> TopicCard:
    return TopicCard(
        id=topic_id,
        title=title,
        summary="Summary",
        scope_in=[f"{title} aspect one", f"{title} aspect two"],
        scope_out=["unrelated"],
        type=TopicType.SINGLETON,
        anchors=[
            Anchor(
                channel_id=channel_id,
                message_id="1",
                message_type=MessageType.POST,
                anchor_ref=f"tg:{channel_id}:post:1",
                score=1.0,
            )
        ],
        sources=[channel_id],
        updated_at=NOW,
    )


def _own_cards() -> list[TopicCard]:
    return [_card(tid, OWN, f"Own topic {i}") for i, tid in enumerate(OWN_TOPIC_IDS, 1)]


def _foreign_cards(m: int, channels: int = 3) -> list[TopicCard]:
    """``m`` cards spread over ``channels`` other channels."""
    cards = []
    for i in range(m):
        ch = f"other_ch_{i % channels}"
        cards.append(_card(f"topic:tg:{ch}:post:{i}", ch, f"Foreign topic {ch} #{i}"))
    return cards


def _doc(ref: str = DOC_REF, text_len: int = 600) -> ProcessedDocument:
    return ProcessedDocument(
        id=f"doc:{ref}",
        source_ref=ref,
        source_message_id=ref.split(":")[-1],
        channel_id=OWN,
        processed_at=NOW,
        text_clean=("Substantial text about a brand new subject. " * 40)[:text_len],
        summary="A new subject",
        topics=["subject"],
    )


class _FakeLLM:
    """Records every discover call; answers with ``reply(prompt)``."""

    model = "fake-model"

    def __init__(self, reply) -> None:
        self._reply = reply
        self.calls: list[dict] = []
        self.close = AsyncMock()

    async def generate_with_usage(self, prompt, system_prompt=None, **kwargs):
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        return LLMResponse(
            text=json.dumps(self._reply(prompt)),
            input_tokens=len(prompt) // 3,
            output_tokens=10,
            stop_reason="end_turn",
        )


def _reply_unassignable(_prompt: str) -> dict:
    return {"assignments": [], "new_topics": [], "unassignable": [DOC_REF]}


def _reply_assign_own(_prompt: str) -> dict:
    return {
        "assignments": [{"source_ref": DOC_REF, "topic_id": OWN_TOPIC_IDS[0], "confidence": 0.8}],
        "new_topics": [],
        "unassignable": [],
    }


def _repos(foreign: list[TopicCard]):
    doc = _doc()
    processed_repo = AsyncMock()
    processed_repo.get_by_source_ref.side_effect = lambda ref: doc if ref == DOC_REF else None
    topic_card_repo = AsyncMock()
    # At least one own card, otherwise the BUG-071 zero-card escalation fires.
    topic_card_repo.list_by_channel.return_value = _own_cards()
    topic_card_repo.list_all_except_deleted.return_value = _own_cards() + foreign
    topic_bundle_repo = AsyncMock()
    return processed_repo, topic_card_repo, topic_bundle_repo


async def _fake_assign(self, new_docs, channel_id):
    return [], [d.source_ref for d in new_docs]


_COVERAGE = {
    "total_documents": 1,
    "covered_documents": 0,
    "coverage_pct": 0.0,
    "uncovered_documents": 1,
}


def _orchestrator_patches(fake_llm: _FakeLLM):
    """Everything around Phase 2 is stubbed; discover and the loader are real."""
    return [
        patch.object(TopicizationPipelineImpl, "assign_documents_to_topics", _fake_assign),
        patch(f"{_SVC}._compute_coverage", new_callable=AsyncMock, return_value=_COVERAGE),
        patch(f"{_SVC}._update_bundles_for_assignments", new_callable=AsyncMock),
        patch(f"{_SVC}.resolve_llm_config", return_value=("anthropic", "key", "fake")),
        patch(f"{_SVC}.create_llm_client", return_value=fake_llm),
        patch(f"{_SVC}._run_cross_channel_linking", new_callable=AsyncMock, return_value=0),
    ]


async def _run_orchestrator(
    foreign: list[TopicCard],
    *,
    cross_channel: bool | None,
    reply=_reply_unassignable,
    defer: bool = False,
):
    """Run the real incremental topicization; return (llm, card_repo, link_mock, logs)."""
    fake_llm = _FakeLLM(reply)
    processed_repo, topic_card_repo, topic_bundle_repo = _repos(foreign)
    patches = _orchestrator_patches(fake_llm)
    for p in patches:
        p.start()
    try:
        link_mock = topicization_service._run_cross_channel_linking
        with capture_logs() as logs:
            await topicization_service.run_incremental_topicization(
                OWN,
                [DOC_REF],
                cross_channel=cross_channel,
                defer_cross_channel_linking=defer,
                processed_repo=processed_repo,
                topic_card_repo=topic_card_repo,
                topic_bundle_repo=topic_bundle_repo,
                failure_repo=None,
            )
    finally:
        for p in reversed(patches):
            p.stop()
    return fake_llm, topic_card_repo, link_mock, _messages(logs)


def _messages(logs: list[dict]) -> list[str]:
    out = []
    for entry in logs:
        args = tuple(entry.get("positional_args", ()))
        out.append(entry["event"] % args if args else entry["event"])
    return out


def _line(messages: list[str], prefix: str) -> str:
    found = [m for m in messages if m.startswith(prefix)]
    assert found, f"no log line starting with {prefix!r}"
    return found[0]


# ---------------------------------------------------------------------------
# 1–3. Prompt shape, ceiling, the knob
# ---------------------------------------------------------------------------


async def test_default_mode_prompt_has_own_topics_only(monkeypatch):
    """(A): flag on, knob off — no other channels' topics, every own topic in."""
    monkeypatch.setattr(settings, "cross_channel_topicization", True)
    _set_knob(monkeypatch, False)
    foreign = _foreign_cards(30)

    llm, card_repo, _link, messages = await _run_orchestrator(foreign, cross_channel=None)

    assert len(llm.calls) == 1
    prompt = llm.calls[0]["prompt"]
    assert CROSS_SECTION_MARKER not in prompt
    for card in foreign:
        assert card.title not in prompt
    for tid in OWN_TOPIC_IDS:
        assert f"id: {tid} " in prompt
    assert "cross_channel_context=off cross_channel_topics=0" in _line(
        messages, "Phase 2 discover context:"
    )
    assert "cross_channel_topics=0" in _line(messages, "Phase 2 discover call:")
    card_repo.list_all_except_deleted.assert_not_called()


async def test_prompt_size_does_not_grow_with_other_channels(monkeypatch):
    """Ceiling: ten times more foreign topics, the same prompt."""
    monkeypatch.setattr(settings, "cross_channel_topicization", True)
    _set_knob(monkeypatch, False)

    small, *_ = await _run_orchestrator(_foreign_cards(30), cross_channel=None)
    large, *_ = await _run_orchestrator(_foreign_cards(300), cross_channel=None)

    assert len(small.calls[0]["prompt"]) == len(large.calls[0]["prompt"])


async def test_knob_on_puts_other_channels_topics_into_prompt(monkeypatch):
    monkeypatch.setattr(settings, "cross_channel_topicization", True)
    _set_knob(monkeypatch, True)
    foreign = _foreign_cards(12)

    llm, card_repo, _link, messages = await _run_orchestrator(foreign, cross_channel=None)

    prompt = llm.calls[0]["prompt"]
    assert CROSS_SECTION_MARKER in prompt
    for card in foreign:
        assert card.title in prompt
    assert "cross_channel_context=on cross_channel_topics=12" in _line(
        messages, "Phase 2 discover context:"
    )
    assert "cross_channel_topics=12" in _line(messages, "Phase 2 discover call:")
    card_repo.list_all_except_deleted.assert_awaited_once()


# ---------------------------------------------------------------------------
# 4–5. Master switch and Phase 3 inline
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("setting", "cross_channel"),
    [(False, None), (True, False)],
    ids=["setting-off", "explicit-no-cross-channel"],
)
async def test_master_switch_off_disables_context_and_phase3(monkeypatch, setting, cross_channel):
    monkeypatch.setattr(settings, "cross_channel_topicization", setting)
    _set_knob(monkeypatch, True)

    llm, card_repo, link, messages = await _run_orchestrator(
        _foreign_cards(30), cross_channel=cross_channel, reply=_reply_assign_own
    )

    assert CROSS_SECTION_MARKER not in llm.calls[0]["prompt"]
    card_repo.list_all_except_deleted.assert_not_called()
    link.assert_not_called()


async def test_phase3_inline_runs_without_discover_context(monkeypatch):
    monkeypatch.setattr(settings, "cross_channel_topicization", True)
    _set_knob(monkeypatch, False)

    llm, card_repo, link, _messages_ = await _run_orchestrator(
        _foreign_cards(30), cross_channel=None, reply=_reply_assign_own
    )

    assert CROSS_SECTION_MARKER not in llm.calls[0]["prompt"]
    card_repo.list_all_except_deleted.assert_not_called()
    link.assert_awaited_once()
    assert link.await_args.kwargs["touched_topic_ids"] == {OWN_TOPIC_IDS[0]}


# ---------------------------------------------------------------------------
# 6. The production path: scheduler defers Phase 3 and runs it itself
# ---------------------------------------------------------------------------


async def test_scheduler_deferred_path_keeps_phase3_without_context(monkeypatch):
    """Scheduler tick: real incremental run (defer=True) + scheduler's Phase 3.

    A test green only on the inline path would miss a prod regression — prod
    goes through ``defer_cross_channel_linking=True`` and the scheduler's own
    Phase 3 after topic embeddings (``scheduler_service`` S4 AC-A).
    """
    from contextlib import asynccontextmanager
    from unittest.mock import MagicMock

    from tg_parser.storage.ports import Source

    monkeypatch.setattr(settings, "cross_channel_topicization", True)
    _set_knob(monkeypatch, False)

    fake_llm = _FakeLLM(_reply_assign_own)
    processed_repo, topic_card_repo, topic_bundle_repo = _repos(_foreign_cards(30))
    real_incremental = topicization_service.run_incremental_topicization
    call_order: list[str] = []
    incremental_calls: list[IncrementalTopicizeResult] = []

    async def _incremental_wrapper(*args, **kwargs):
        call_order.append("incremental")
        assert kwargs.get("defer_cross_channel_linking") is True
        result = await real_incremental(
            *args,
            **kwargs,
            processed_repo=processed_repo,
            topic_card_repo=topic_card_repo,
            topic_bundle_repo=topic_bundle_repo,
            failure_repo=None,
        )
        incremental_calls.append(result)
        return result

    async def _embed(*args, **kwargs):
        call_order.append("embed_touched_force" if kwargs.get("force") is True else "embed_channel")
        return {"embedded_count": 1, "skipped_count": 0, "total_count": 1}

    touched_seen: list[set[str]] = []

    async def _link(**kwargs):
        call_order.append("phase3_link")
        touched_seen.append(set(kwargs["touched_topic_ids"]))
        return 1

    source = Source(source_id="s_own", channel_id=OWN, status="active", include_comments=False)
    state_repo = AsyncMock()
    state_repo.list_sources.return_value = [source]
    sched_processed_repo = AsyncMock()
    sched_processed_repo.list_source_refs_by_channel.side_effect = [[], [DOC_REF]]

    @asynccontextmanager
    async def _state_cm():
        db = MagicMock()
        db.close = AsyncMock()
        yield state_repo, db

    @asynccontextmanager
    async def _ingest_cm():
        db = MagicMock()
        db.close = AsyncMock()
        yield state_repo, sched_processed_repo, db

    patches = [
        *_orchestrator_patches(fake_llm),
        patch("tg_parser.services.scheduler_service.ingestion_state_repo", _state_cm),
        patch("tg_parser.services.scheduler_service.ingestion_and_processing_repos", _ingest_cm),
        patch(
            "tg_parser.services.pipeline_service.run_ingestion",
            new_callable=AsyncMock,
            return_value={"posts_collected": 1, "comments_collected": 0},
        ),
        patch(
            "tg_parser.services.pipeline_service.run_processing",
            new_callable=AsyncMock,
            return_value={
                "processed_count": 1,
                "failed_count": 0,
                "skipped_count": 0,
                "total_count": 1,
            },
        ),
        patch(
            "tg_parser.services.pipeline_service.run_export",
            new_callable=AsyncMock,
            return_value={"kb_entries_count": 1, "topics_count": 0, "channels_count": 1},
        ),
        patch(
            "tg_parser.services.pipeline_service._get_channel_id_from_source",
            new_callable=AsyncMock,
            return_value=OWN,
        ),
        patch(f"{_SVC}.run_incremental_topicization", side_effect=_incremental_wrapper),
        patch("tg_parser.services.embedding_service.run_topic_embedding", side_effect=_embed),
        patch(
            "tg_parser.services.embedding_service.run_incremental_embedding",
            new_callable=AsyncMock,
            return_value={"embedded_count": 1, "skipped_count": 0, "total_count": 1},
        ),
        patch(
            f"{_SVC}.run_reconciliation_for_channel",
            new_callable=AsyncMock,
            return_value={
                "candidates": 0,
                "fed": 0,
                "deferred": False,
                "tokens": 0,
                "skipped_reason": "none",
            },
        ),
        patch(
            "tg_parser.services.scheduler_service.run_resummarize_for_channel",
            new_callable=AsyncMock,
            return_value={"candidates": 0, "resummarized": 0, "skipped": 0, "tokens": 0},
        ),
        patch(
            "tg_parser.services.scheduler_service.run_watchlist_check_for_channel",
            new_callable=AsyncMock,
            return_value={"inserted": 0, "skipped_reason": None},
        ),
    ]
    for p in patches:
        p.start()
    # Phase 3 of the scheduler is _link (the inline stub from
    # _orchestrator_patches is replaced, the inline path is deferred anyway).
    link_patch = patch(f"{_SVC}._run_cross_channel_linking", side_effect=_link)
    link_patch.start()
    try:
        with patch("tg_parser.services.scheduler_service.settings") as mock_settings:
            mock_settings.scheduler_retopicize_threshold = 1
            mock_settings.scheduler_max_concurrent_sources = 1
            mock_settings.cross_channel_topicization = True
            # Explicit False: a bare MagicMock attribute is truthy, and the
            # test must fail if the scheduler's Phase 3 ever starts to
            # depend on the discover-context knob (checked by mutation).
            mock_settings.discover_cross_channel_context = False
            mock_settings.cross_channel_link_threshold = 0.3

            from tg_parser.services.scheduler_service import run_incremental_for_all_sources

            await run_incremental_for_all_sources()
    finally:
        link_patch.stop()
        for p in reversed(patches):
            p.stop()

    assert len(incremental_calls) == 1
    assert len(fake_llm.calls) == 1
    prompt = fake_llm.calls[0]["prompt"]
    assert CROSS_SECTION_MARKER not in prompt
    assert "Foreign topic" not in prompt
    topic_card_repo.list_all_except_deleted.assert_not_called()
    assert call_order == ["incremental", "embed_channel", "embed_touched_force", "phase3_link"]
    assert touched_seen == [{OWN_TOPIC_IDS[0]}]


# ---------------------------------------------------------------------------
# 7. System prompts and prompt_name
# ---------------------------------------------------------------------------


def _assert_no_cross_channel_rule(text: str) -> None:
    assert "CROSS-CHANNEL" not in text
    assert "another channel" not in text


async def test_yaml_system_prompt_has_no_cross_channel_rule():
    config = PromptLoader(prompts_dir=REPO_ROOT / "prompts").load("incremental_discover")
    _assert_no_cross_channel_rule(config["system"]["prompt"])
    assert config["metadata"]["version"] == "1.1.0"


async def test_fallback_system_prompt_has_no_cross_channel_rule():
    _assert_no_cross_channel_rule(INCREMENTAL_DISCOVER_SYSTEM_PROMPT)
    defaults = PromptLoader(prompts_dir=REPO_ROOT / "no-such-dir").load("incremental_discover")
    assert defaults["metadata"]["version"] == "1.1.0"


async def test_discovered_card_carries_prompt_name_v2():
    min_len = topicization_module.MIN_SINGLETON_LENGTH
    min_score = topicization_module.MIN_SINGLETON_SCORE
    doc = _doc(text_len=min_len + 100)
    assert len(doc.text_clean) >= min_len

    def _reply_new_singleton(_prompt: str) -> dict:
        return {
            "assignments": [],
            "new_topics": [
                {
                    "title": "Brand new subject",
                    "summary": "s",
                    "scope_in": ["a"],
                    "scope_out": ["b"],
                    "type": "singleton",
                    "anchors": [{"source_ref": DOC_REF, "score": max(0.95, min_score)}],
                }
            ],
            "unassignable": [],
        }

    llm = _FakeLLM(_reply_new_singleton)
    pipeline = TopicizationPipelineImpl(
        llm_client=llm,
        processed_doc_repo=AsyncMock(),
        topic_card_repo=AsyncMock(),
        topic_bundle_repo=AsyncMock(),
    )
    own = [{"id": tid, "title": "t", "scope_in": ["x"]} for tid in OWN_TOPIC_IDS]

    _assigned, new_cards, _unassignable, _tokens = await pipeline._discover_single_batch(
        OWN, [doc], own, set(OWN_TOPIC_IDS)
    )

    assert len(new_cards) == 1
    assert new_cards[0].metadata["prompt_name"] == "incremental_discover_v2"
