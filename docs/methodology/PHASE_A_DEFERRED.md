# Phase A — Deferred Items

> **Status:** `Active`
> **Source:** [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §3.5 (Wave A5); R-2 mitigation
> **Owner of this file:** Methodology Lead (TG_parser-methodology worktree)
> **Target reader:** Architecture-агент / Implementation-агент в main worktree
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A5)

---

## §1. Цель этого файла

В Phase A 7 gap'ов из §12 [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) и одно decision (D-4) получили disposition **`defer`** — они не закрываются методологически в этой фазе, а переносятся в `FUTURE_FEATURES.md` как отдельные задачи для main worktree.

По AGENTS.md этого worktree правки `docs/notes/FUTURE_FEATURES.md` запрещены (R-2 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §7). Этот файл — **handoff-документ для main worktree**: после consumption Architecture-/Implementation-агент в main:

1. Создаёт записи в `docs/notes/FUTURE_FEATURES.md` по таблице §3 ниже.
2. Заменяет `Status: Active` в шапке этого файла на `Status: Consumed (<YYYY-MM-DD>)` с pointer'ом на коммит, добавивший записи в FUTURE_FEATURES.

До consumption этот файл — единственный SSoT для deferred-items Phase A.

---

## §2. Контекст

| Ссылка | Назначение |
|---|---|
| [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1 | Locked decisions D-1..D-7 |
| [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2 | Disposition table G-1..G-13 |
| [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §12 | Исходный gap-list |
| [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md) | Smartrelated handoff на ADR-0007 |

---

## §3. Deferred items

| ID | Source gap / decision | Title для FUTURE_FEATURES | Краткое описание | Приоритет |
|---|---|---|---|---|
| **DEF-1** | G-1 | `methodology-canonical-roadmap-merge` | Слияние двух параллельных roadmap-семейств (`DEVELOPMENT_ROADMAP*` + `ROADMAP_V3*`) в один канонический. Нарушает §5.8 канон-rule «один главный roadmap в моменте». Требует ADR + move старых в `docs/archive/` | medium |
| **DEF-2** | G-3 | `archive-stale-notes-readme` | Архивирование `docs/notes/README.md`: помечен `STALE` ≥ 1 квартал, не заархивирован. Move в `docs/archive/notes-README-snapshot-<YYYY-MM-DD>.md` или замена содержимого pointer-баннером | low |
| **DEF-3** | G-4 | `notes-folder-restructure` | Реструктуризация `docs/notes/` по категориям: `prompts/`, `handoffs/`, `strategy/`, `roadmap/`. BUG_LOG и ROADMAP* — перенести ближе к корню `docs/`. Move-only deletion обязателен (audit-trail) | medium |
| **DEF-4** | G-6 | `contracts-schema-versioning` | `$id`-версионирование JSON Schema контрактов в `docs/contracts/`. Сейчас эволюция отслеживается только через git. Требует кода (валидация) + ADR (миграция данных) | medium |
| **DEF-5** | G-12 | `adr-cross-ref-audit` | Аудит cross-ref в `docs/adr/0001..0006`: не все ссылаются на BR/TR в секции Context. По стандарту [`03-architecture.md`](03-architecture.md) §5 это обязательно | low |
| **DEF-6** | G-13 | `contracts-adr-cross-ref-audit` | Аудит cross-ref в `docs/contracts/`: не все JSON Schema ссылаются на ADR. По стандарту — добавить `$comment` или header-комментарий с `Anchored by: ADR-NNNN` | low |
| **DEF-7** | D-4 | `methodology-branching-strategy` | Branching strategy (git-flow / trunk / GitHub flow) — выбор и фиксация как ADR. Out of scope methodology worktree (D-4); решение для всего проекта | medium |
| **DEF-8** | D-3 (tracking) | `methodology-adr-0007-canonization-pending` | Отслеживание создания `ADR-0007-methodology-canonization` в main worktree по handoff'у [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md). Снимается, когда ADR-0007 `Accepted` | high |

**Сводка:** 8 записей (7 gap'ов + 1 tracking-запись для ADR-0007 handoff).

---

## §4. Дополнительные gap'ы Phase 0/A (не вошли в §3)

Эти пункты **не deferred** (закрыты или observe-only), но фиксируются здесь для полноты аудита:

| ID gap | Disposition | Комментарий |
|---|---|---|
| G-2 | **closed** | `docs/README.md` создан в Wave A4 |
| G-5 | **closed** | `_TEMPLATE_ADR_v2.md` создан в Wave A3 |
| G-7 | **closed** | `_TEMPLATE_ACCEPTANCE.md` создан в Wave A3 |
| G-8 | **closed (forward)** | 9 шаблонов покрывают подвиды START_PROMPT (8 — explicit + reuse, см. [`templates/README.md`](templates/README.md)). Retrofit старых — D-6 запретил |
| G-9 | **closed (forward)** | `Forbidden: emoji` зафиксировано во всех шаблонах и per-layer документах. Retrofit старых — D-6 запретил |
| G-10 | **closed** | `_TEMPLATE_HANDOFF.md` создан в Wave A3 + правило HANDOFF/COMPLETE в [`05-process-unit.md`](05-process-unit.md) §7 |
| G-11 | **observe** | CHANGELOG `## [Unreleased]` session-style зафиксирован как allowed в [`06-quality-and-ops.md`](06-quality-and-ops.md) §7 |

**Итого Phase A:** из 13 gap'ов — 6 закрыты, 7 deferred, 1 observe (нумерация G-1..G-13 в [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2).

---

## §5. Action checklist для main worktree

После consumption этого файла Architecture-/Implementation-агент в main worktree:

- [ ] Switches to `main` branch в `/Users/alexanderefimov/TG_parser`.
- [ ] Открывает [`docs/notes/FUTURE_FEATURES.md`](../notes/FUTURE_FEATURES.md) для редактирования.
- [ ] Для каждой строки из §3 (DEF-1..DEF-8) добавляет запись в FUTURE_FEATURES с использованием существующего стиля файла (id из колонки «Title для FUTURE_FEATURES», description из «Краткое описание», priority из «Приоритет»).
- [ ] Каждая запись содержит cross-ref на этот файл: `Source: docs/methodology/PHASE_A_DEFERRED.md DEF-N`.
- [ ] Коммит: `docs(notes): import Phase A deferred items DEF-1..DEF-8 from methodology` или аналогичный.
- [ ] После merge methodology → main, обновляет шапку этого файла: `Status: Consumed (<YYYY-MM-DD>) — see FUTURE_FEATURES.md` + commit SHA.
- [ ] (Опционально) Если ADR-0007 уже `Accepted` к моменту consumption — снять DEF-8 как уже закрытое.

---

## §6. Cross-references

**Up:** [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2 (disposition source), §3.5 (Wave A5 deliverable).

**Down:** будущие записи в [`docs/notes/FUTURE_FEATURES.md`](../notes/FUTURE_FEATURES.md).

**Lateral:**
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §12 — исходный gap-list.
- [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md) — связанный handoff (DEF-8 трекает его consumption).
- [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md) §4 — deferred items указаны там тоже (для навигации; SSoT — этот файл).
