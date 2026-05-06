# TG_parser — `docs/` Entry Point

> **Status:** `Active`
> **Source:** [`methodology/PHASE_A_PLAN.md`](methodology/PHASE_A_PLAN.md) §3.4 (Wave A4); closes G-2
> **Owner:** Methodology Lead
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A4)

---

## §1. Что здесь

`docs/` — каталог проектной документации TG_parser. Здесь живут продуктовые требования, технический стек, архитектура (ADR + контракты), roadmap, planning-документы, START_PROMPT'ы, quality-журналы, runbook'и и нормативный методологический корпус.

Этот файл — **точка входа**. Если ты впервые в проекте — начни отсюда.

---

## §2. Каталоги

| Каталог | Содержит | Когда читать |
|---|---|---|
| [`methodology/`](methodology/) | **Нормативный корпус методологии:** как мы пишем документы и принимаем решения | Перед любой правкой документации |
| [`adr/`](adr/) | Architecture Decision Records — accepted-only нормативны | При изменении архитектуры или для понимания «почему так» |
| [`contracts/`](contracts/) | JSON Schema контракты межмодульных DTO | При изменении DTO между модулями |
| [`plans/`](plans/) | Plan-документы крупных sprint'ов и feature'ов | Перед началом крупной работы |
| [`notes/`](notes/) | START_PROMPT'ы, HANDOFF/COMPLETE, ROADMAP, BUG_LOG, FUTURE_FEATURES, strategy | Контекст к конкретной сессии или фичe |
| [`quality/`](quality/) | INBOX / TRIAGED / TAXONOMY / incidents / AGENT_PLAYBOOK | При работе с наблюдениями и инцидентами |
| [`runbooks/`](runbooks/) | Runbook'и для деплоев, миграций, recovery | Перед деплоем или миграцией |
| [`prompts/`](prompts/) | Production LLM-промпты (processing, topicization, RAG, …) | При изменении LLM-логики |
| [`archive/`](archive/) | Архивные документы (move-only deletion §6 [`08-cross-cutting-policies.md`](methodology/08-cross-cutting-policies.md)) | Историческая справка |

---

## §3. Top-level документы

### Layer 1 — Product & Business

- [`product-overview.md`](product-overview.md) — для кого, что решает, ценность.
- [`business-requirements.md`](business-requirements.md) — BR-N, UC-N, KPI-N.

### Layer 2 — Tech foundation

- [`tech-stack.md`](tech-stack.md) — стек, версии, обоснования.
- [`technical-requirements.md`](technical-requirements.md) — TR-N, NFR-N, traceability к BR.
- [`technical-debt-roadmap.md`](technical-debt-roadmap.md) — TD-N реестр.
- [`python-setup.md`](python-setup.md) — окружение Python.

### Layer 3 — Architecture

- [`architecture.md`](architecture.md) — целевая архитектура, модули, инварианты.
- [`pipeline.md`](pipeline.md) — алгоритмы основного pipeline.
- [`DATA_ARCHITECTURE.md`](DATA_ARCHITECTURE.md), [`DATA_FLOW.md`](DATA_FLOW.md) — описание данных и потоков.
- [`SERVER_ARCHITECTURE.md`](SERVER_ARCHITECTURE.md) — серверная архитектура.
- [`testing-strategy.md`](testing-strategy.md) — стратегия тестирования.
- [`adr/`](adr/) — ADR-0001..ADR-0006 (accepted-only нормативны).
- [`contracts/`](contracts/) — JSON Schema контракты.

### Operations & Integrations

- [`USER_GUIDE.md`](USER_GUIDE.md) — пользовательский гайд.
- [`MCP_AGENT_GUIDE.md`](MCP_AGENT_GUIDE.md) — MCP-агент guide.
- [`mcp-management-tools-spec.md`](mcp-management-tools-spec.md), [`chatgpt-mcp-compatibility.md`](chatgpt-mcp-compatibility.md), [`mcp-clients-compatibility.md`](mcp-clients-compatibility.md) — MCP integration.
- [`LLM_PROMPTS.md`](LLM_PROMPTS.md) — промпты как документация.
- [`session-plan-S1-S3.md`](session-plan-S1-S3.md) — план сессий S1–S3.

### Project root

- [`../CHANGELOG.md`](../CHANGELOG.md) — Keep-a-Changelog + SemVer (Layer 6).
- [`../README.md`](../README.md) — корневой README проекта.

---

## §4. Где живёт что (cheatsheet)

| Хочу… | Иду в… |
|---|---|
| Понять, как мы пишем документацию | [`methodology/00-overview.md`](methodology/00-overview.md) |
| Создать новый ADR | [`methodology/03-architecture.md`](methodology/03-architecture.md) + [`methodology/templates/_TEMPLATE_ADR_v2.md`](methodology/templates/_TEMPLATE_ADR_v2.md) |
| Написать START_PROMPT для fix-сессии | [`methodology/05-process-unit.md`](methodology/05-process-unit.md) + [`methodology/templates/_TEMPLATE_START_PROMPT_FIX.md`](methodology/templates/_TEMPLATE_START_PROMPT_FIX.md) |
| Зафиксировать новое наблюдение / баг | [`quality/AGENT_PLAYBOOK.md`](quality/AGENT_PLAYBOOK.md) + [`quality/INBOX.md`](quality/INBOX.md) или [`notes/BUG_LOG.md`](notes/BUG_LOG.md) |
| Деплоить или мигрировать | соответствующий [`runbooks/`](runbooks/) |
| Узнать, кто что трогает | [`methodology/07-agent-contracts.md`](methodology/07-agent-contracts.md) |
| Найти текущий roadmap | [`notes/ROADMAP_V3_PRODUCTION_FIRST.md`](notes/ROADMAP_V3_PRODUCTION_FIRST.md) |
| Обсудить, что НЕ входит в проект-стандарт | [`methodology/10-boundaries-and-roadmap.md`](methodology/10-boundaries-and-roadmap.md) |

---

## §5. Conventions (минимум)

Полный текст — [`methodology/08-cross-cutting-policies.md`](methodology/08-cross-cutting-policies.md). Здесь — необходимое для понимания каталога:

- **Bilingual:** EN-заголовки структурных блоков (`Status`, `Acceptance`, `Risks`), RU-проза.
- **Naming:** `kebab-case.md` (top-level), `UPPER_SNAKE_CASE.md` (tooling/playbook), `_TEMPLATE_*.md` (шаблоны).
- **IDs:** `BR-N`, `TR-N`, `ADR-NNNN`, `BUG-NNN` — монотонные счётчики, не переиспользуются.
- **Status в шапке:** `Draft → Active → Stale → Archived` (с опциональным `Superseded by <new>`).
- **Move-only deletion:** удаление навсегда невозможно; артефакт перемещается в `archive/` или в `## Triaged` секцию.
- **Emoji:** запрещены в новых артефактах, создаваемых по шаблонам корпуса.
- **Cross-references:** обязательны (Up / Down / Lateral) — изолированный документ умирает.

---

## §6. Status of `docs/notes/`

`docs/notes/` смешивает разные категории артефактов (prompts, handoffs, BUG_LOG, strategy, planning, roadmap). Реструктуризация запланирована, но deferred:
- `notes-folder-restructure` (G-4)
- `archive-stale-notes-readme` (G-3) — `docs/notes/README.md` помечен `STALE`, но не заархивирован

См. [`methodology/10-boundaries-and-roadmap.md`](methodology/10-boundaries-and-roadmap.md) §4.

---

## §7. Cross-references

**Up:** [`../README.md`](../README.md) — корневой README проекта.

**Down:** все каталоги и top-level документы из §2–§3.

**Lateral:**
- [`methodology/README.md`](methodology/README.md) — навигация по корпусу методологии.
- [`../AGENTS.md`](../AGENTS.md) — workspace rules для main worktree.
