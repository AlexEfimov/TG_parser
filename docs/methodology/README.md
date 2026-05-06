# Methodology Corpus — Navigation and Meta

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress; `v0.2` фиксируется при closure Wave A5)
> **Source:** [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §3.4 (Wave A4); расширен в Wave A5 как мета-описание корпуса (P-2 = NO)
> **Owner:** Methodology Lead
> **Applies to:** корпус `docs/methodology/`
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A4); meta-section expansion: Wave A5

---

## §1. Что это

Это методологический корпус проекта TG_parser: нормативный набор правил, шаблонов и cross-ссылок для тех, кто пишет документацию или принимает решения в проекте. Фиксирует **как мы пишем**, **кто и что меняет**, **по каким триггерам** меняется сам стандарт.

Корпус предназначен для трёх аудиторий:

- **(a)** людей и AI-агентов, работающих с документацией проекта;
- **(b)** инструментов автоматизации (lint, CI, agent prompts), проверяющих соответствие нормам;
- **(c)** Phase B starter-kit'а как источник для отчуждаемой версии стандарта (см. [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md) §3 Phase B).

Полное обоснование — [`00-overview.md`](00-overview.md) §1.

---

## §2. Philosophy — 7 принципов корпуса

Все семь нормативны для всего корпуса. Полный текст с источниками — [`00-overview.md`](00-overview.md) §4.

1. **Низкий friction > идеальная классификация** — лучше зафиксировать с приблизительной меткой, чем тормозить серией уточнений.
2. **Living standard** — документ растёт по реальной нагрузке; новая глава — только после конкретного сбоя текущей версии.
3. **Документация как первоклассный артефакт** — каждая важная сущность имеет контракт + реализацию + тест + запись в roadmap/CHANGELOG.
4. **Single source of truth (SSoT)** — каждое утверждение живёт ровно в одном файле; остальные ссылаются.
5. **Move-only deletion** — удаление навсегда невозможно; артефакт перемещается в `archive/` или в `## Triaged`.
6. **Observable verification** — любое заявление «работает / закрыто» сопровождается воспроизводимым доказательством.
7. **Cross-references обязательны** — изолированный документ умирает (см. историю STALE-флагов).

---

## §3. Per-layer documents

Корпус разделён на 7 слоёв (карта — [`00-overview.md`](00-overview.md) §2):

| # | Файл | Слой | Назначение |
|---|---|---|---|
| 0 | [`00-overview.md`](00-overview.md) | meta | Карта семи слоёв; философия; lifecycle |
| 1 | [`01-product-business.md`](01-product-business.md) | Product & Business | BR / UC / KPI / strategy |
| 2 | [`02-tech-foundation.md`](02-tech-foundation.md) | Tech foundation | TR / NFR / стек / техдолг |
| 3 | [`03-architecture.md`](03-architecture.md) | Architecture | ADR / contracts / architecture.md / pipeline.md |
| 4 | [`04-roadmap-and-strategy.md`](04-roadmap-and-strategy.md) | Roadmap & Strategy | ROADMAP / FUTURE_FEATURES / plans |
| 5 | [`05-process-unit.md`](05-process-unit.md) | Process unit | START_PROMPT / HANDOFF / COMPLETE |
| 6 | [`06-quality-and-ops.md`](06-quality-and-ops.md) | Quality & Ops | INBOX / TRIAGED / BUG_LOG / runbooks / CHANGELOG |
| 7 | [`07-agent-contracts.md`](07-agent-contracts.md) | Agent contracts | RACI / cross-zone restrictions |

Cross-cutting:

| Файл | Назначение |
|---|---|
| [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) | Naming, IDs, lifecycle, deletion, SSoT, bilingual, emoji |
| [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) | Как стандарт меняется; corpus changelog |
| [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md) | Что НЕ покрывает стандарт; Phase 0/A/B roadmap |

---

## §4. Templates

Канонические шаблоны для артефактов проекта — [`templates/`](templates/). Применяются **forward-only** начиная с Phase A (D-6).

| Шаблон | Назначение |
|---|---|
| [`templates/_TEMPLATE_ADR_v2.md`](templates/_TEMPLATE_ADR_v2.md) | ADR-0007 и далее (7 секций) |
| [`templates/_TEMPLATE_PLAN.md`](templates/_TEMPLATE_PLAN.md) | Plan-документы в `docs/plans/` |
| [`templates/_TEMPLATE_START_PROMPT_FIX.md`](templates/_TEMPLATE_START_PROMPT_FIX.md) | Fix/bug-closure сессии |
| [`templates/_TEMPLATE_START_PROMPT_FEATURE.md`](templates/_TEMPLATE_START_PROMPT_FEATURE.md) | Feature и Sprint сессии (а также Review и Followup через reuse — см. [`templates/README.md`](templates/README.md)) |
| [`templates/_TEMPLATE_START_PROMPT_PLANNING.md`](templates/_TEMPLATE_START_PROMPT_PLANNING.md) | Design-only сессии |
| [`templates/_TEMPLATE_DOC_SESSION.md`](templates/_TEMPLATE_DOC_SESSION.md) | Documentation-only сессии |
| [`templates/_TEMPLATE_HANDOFF.md`](templates/_TEMPLATE_HANDOFF.md) | HANDOFF и COMPLETE документы |
| [`templates/_TEMPLATE_RUNBOOK.md`](templates/_TEMPLATE_RUNBOOK.md) | Runbook'и в `docs/runbooks/` |
| [`templates/_TEMPLATE_ACCEPTANCE.md`](templates/_TEMPLATE_ACCEPTANCE.md) | Блок Acceptance/DoD (переиспользуемый) |

Полный индекс с conventions (placeholder format, cap, reuse strategy) — [`templates/README.md`](templates/README.md).

---

## §5. Phase A artifacts

Управляющие документы Phase A:

| Файл | Назначение |
|---|---|
| [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) | План Phase A: D-1..D-7, gap disposition G-1..G-13, 5 волн |
| [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) | Skeleton v0.1 — `Snapshot of Phase 0` (P-1 = Snapshot, Wave A5). Содержит уникальные данные §0.4 (источники), §0.5 (workstream isolation), §15 (inventory), не вошедшие в `00-overview.md`. |
| [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md) | Handoff для Architecture-агента в main worktree |
| [`PHASE_A_DEFERRED.md`](PHASE_A_DEFERRED.md) | Список deferred gap'ов (создаётся в Wave A5) |

---

## §6. Versioning and lifecycle

Полный текст — [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md). Здесь — quick-reference:

### §6.1. Версии корпуса

| Версия | Веха |
|---|---|
| `v0.1` | Phase 0 — `STANDARD_SKELETON_v0.1.md` (Draft) |
| `v0.2` | Phase A — расщепление на per-layer + 9 шаблонов + entry points + ADR-0007 handoff |
| `v0.N` | Итерации после ADR-0007 — добавление шаблонов, нормализация |
| `v1.0` | Стандарт фиксируется как `Active`; full canonization |
| `v2.0+` | После Phase B (project-agnostic экстракция) или существенного rework |

### §6.2. Lifecycle документов корпуса

```
Draft ──► Active ──► Stale ──► Archived
              │
              └─ Superseded by <new>
```

Каждый файл корпуса имеет `Status` в шапке (детали — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §lifecycle).

### §6.3. Когда менять корпус

Триггер любого изменения — один из:

1. Конкретный сбой текущей версии (не гипотетический);
2. Новая категория артефактов, которой раньше не было;
3. Reconciling двух противоречащих практик.

Не добавляем главу «на всякий случай» (принцип §2.1 этого README).

---

## §7. How to read

Рекомендованный порядок (источник — [`00-overview.md`](00-overview.md) §6):

1. Этот файл (`README.md`) и [`00-overview.md`](00-overview.md) — карта и философия.
2. [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — общие правила naming, IDs, lifecycle.
3. [`07-agent-contracts.md`](07-agent-contracts.md) — RACI: кто что трогает.
4. Per-layer файл по интересующему слою.
5. Соответствующий шаблон в [`templates/`](templates/) при создании нового артефакта.
6. [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) — когда и как меняется стандарт.

Корпус **не предполагается** к чтению целиком за один присест. Per-layer файлы — справочник по конкретному вопросу.

---

## §8. How to edit

- **Кто меняет:** только Methodology Lead (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2).
- **Trigger изменения:** см. §6.3 выше.
- **Commit policy:** `docs(methodology): …` или `chore(methodology): …` — только по явному запросу пользователя.
- **Каждое изменение** фиксируется в [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) §6 corpus changelog.
- **Bump версии** (например `v0.2` → `v0.3`) — только при существенном переструктурировании; mелкие правки (typo, cross-ref) не требуют bump'а.

---

## §9. How to reference

Из других документов проекта корпус цитируется по шаблону:

```markdown
См. [`docs/methodology/<file>.md`](path/to/docs/methodology/<file>.md) §<N>
```

Примеры (для копирования из артефактов в корне проекта):

```
- На правило: [`08-cross-cutting-policies.md`](docs/methodology/08-cross-cutting-policies.md) §SSoT
- На шаблон: [`_TEMPLATE_ADR_v2.md`](docs/methodology/templates/_TEMPLATE_ADR_v2.md)
- На decision Phase A: [`PHASE_A_PLAN.md`](docs/methodology/PHASE_A_PLAN.md) §1 D-3
```

После Phase A корпус становится нормативным через ADR-0007 (см. [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md)) — ссылки на корпус из других ADR/документов получают официальный статус cross-reference.

---

## §10. Status of corpus

**Текущая версия:** `v0.2-draft` (Phase A in progress; финализируется при closure Wave A5).

**Milestones:**

| Дата | Версия | Веха |
|---|---|---|
| 2026-05-03 | v0.1 | Phase 0 closed: `STANDARD_SKELETON_v0.1.md` (Draft) |
| 2026-05-03 | v0.2-draft | Phase A Wave A1: `PHASE_A_PLAN.md` + D-1..D-7 + G-1..G-13 |
| 2026-05-06 | v0.2-draft | Wave A2: 11 per-layer документов |
| 2026-05-06 | v0.2-draft | Wave A3: 9 канонических шаблонов |
| 2026-05-06 | v0.2-draft | Wave A4: entry points + ADR-0007 handoff |
| TBD | v0.2 | Wave A5 closure: gap audit + retrospective + skeleton lifecycle bump |
| TBD | — | ADR-0007 `Accepted` в main worktree (Architecture-агент) |
| TBD | v1.0 | Full canonization (после Phase B) |

**Open items:**

- ADR-0007 `Proposed` → `Accepted` — ожидает работы в main worktree.
- Deferred gap'ы (G-1, G-3, G-4, G-6, G-12, G-13, branching) — отдельные задачи в main worktree после Phase A; список — [`PHASE_A_DEFERRED.md`](PHASE_A_DEFERRED.md).

---

## §11. Cross-references

**Up:** [`../README.md`](../README.md) — entry point всего `docs/` (закрывает G-2).

**Down:** все per-layer файлы и шаблоны.

**Lateral:**
- [`../../AGENTS.md`](../../AGENTS.md) — workspace-rules этого worktree (forbidden actions).
- [`../notes/agents-roles.md`](../notes/agents-roles.md) — RACI базовых ролей.
- [`../quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — операционный playbook.
