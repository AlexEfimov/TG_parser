# Cross-Cutting Policies

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §9
> **Owner:** Methodology Lead
> **Applies to:** все артефакты `docs/methodology/` и все новые артефакты, создаваемые по шаблонам корпуса
> **Forbidden:** emoji (см. §emoji ниже)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Назначение

Этот файл — единый источник истины (SSoT) для всех сквозных политик, которые применяются одинаково во всех семи слоях. Каждый per-layer документ (`01-…` … `07-…`) ссылается сюда, не дублирует правила.

---

## §2. Naming conventions

### §2.1. Категории файлов

| Категория | Правило | Пример |
|---|---|---|
| Top-level docs | `kebab-case.md` | `architecture.md`, `pipeline.md` |
| Tooling / playbook | `UPPER_SNAKE_CASE.md` | `BUG_LOG.md`, `AGENT_PLAYBOOK.md` |
| Dated strategy docs | `UPPER_SNAKE_CASE_TOPIC_YYYY-MM-DD.md` | `PRODUCT_STRATEGY_AUDIENCE_DRIVEN_2026-05-02.md` |
| Templates | `_TEMPLATE_<NAME>.md` (underscore-prefix для сортировки) | `_TEMPLATE_OBSERVATION.md` |
| Incident slug | `incidents/YYYY-MM-DD_<kebab-slug>.md` | `incidents/2026-04-20_genotek_topicization_silent_failure.md` |
| Per-layer methodology | `NN-kebab-name.md` | `05-process-unit.md` |
| ADR | `NNNN-kebab-slug.md` (четырёхзначный счётчик) | `0006-karpathy-like-living-kb-principles.md` |
| Contracts | `entity.schema.json` (snake_case) | `topic_card_version.schema.json` |
| Git branch | `<type>/<topic>[-<bug-id>][-<date>]` | `fix/bug-009-execute-tool-guard-2026-05-01` |

### §2.2. Ключевые правила

- Дата в имени файла — **обязательна** для strategy-документов и dated notes (без даты невозможно отличить актуальный от устаревшего).
- Счётчики в ID не переиспользуются никогда (`ADR-NNNN`, `BUG-NNN`).
- Underscore-prefix у шаблонов (`_TEMPLATE_*`) — намеренно, для сортировки в листинге выше контентных файлов.

---

## §3. ID formats

| ID | Назначение | Пример |
|---|---|---|
| `BR-N` | Business requirement | `BR-3` |
| `UC-N` | Use case | `UC-7` |
| `KPI-N` | Метрика успеха | `KPI-2` |
| `TR-N` | Technical requirement | `TR-21` |
| `NFR-N` | Non-functional requirement | `NFR-4` |
| `TD-NN` | Tech debt | `TD-01` |
| `ADR-NNNN` | Architecture decision record | `ADR-0006` |
| `BUG-NNN` | Bug | `BUG-011` |
| `R-N` | Risk внутри prompt'а | `R-1` |
| `D-N` | Locked decision внутри prompt'а / плана | `D-3` |
| `O-N`, `P-N` | Observation / pre-reference в `PARITY_DECISION_TRACKING` | `O-2`, `P-5` |

Все счётчики — монотонные, без пропусков, без переиспользования.

---

## §4. Cross-reference contract (universal)

Каждый документ в корпусе методологии обязан содержать **минимум одну ссылку** в каждой из категорий (если применимо):

- **Up:** на источник требования / обоснования (BR, ADR, roadmap-узел).
- **Down:** на реализацию / тесты / CHANGELOG-entry.
- **Lateral:** на связанные ADR / incidents / других контрактов / шаблоны.

Документ без cross-references — defect; подлежит исправлению до смены статуса на `Active`.

---

## §5. Lifecycle policy

Каждый документ в шапке содержит поле `Status`:

```
Draft  ──►  Active  ──►  Stale  ──►  Archived
                              │
                              └─ Superseded by <new>
```

- `Draft` — в работе, может ломаться; не является нормативным.
- `Active` — утверждения observable, нормативно; изменения только через согласование.
- `Stale` — содержание устарело, документ не заархивирован (обязателен баннер `> STALE — see <актуальный>`).
- `Archived` — перемещён в `archive/` с pointer-баннером на актуальный документ.
- `Superseded by <new>` — заменён другим документом; остаётся на месте с баннером.

**Переход `Stale → Archived`** не должен быть бессрочным. Цель: ≤ 2 волны между `Stale` и фактическим архивированием.

---

## §6. Deletion policy

**Правило:** удаление файла — **никогда** не безусловное.

Допустимо только:
- Move в `archive/` с заменой содержимого на pointer-баннер (или с сохранением полного текста).
- Move в section `## Triaged` (для INBOX-entries) или `## Resolved bugs` (для BUG_LOG).

Вынужденное удаление (например, секрет в файле) — отдельный security incident, документируется в [`docs/quality/incidents/`](../quality/incidents/).

---

## §7. Single source of truth (SSoT)

Каждое утверждение / требование / решение живёт **ровно в одном файле**. Остальные документы — ссылаются.

Примеры:
- Текст TR живёт только в `technical-requirements.md`; код ссылается на `TR-N`, не копирует текст.
- ADR-решение живёт только в `adr/NNNN-*.md`; `architecture.md` ссылается, не дублирует обоснование.
- BUG-описание живёт только в `BUG_LOG.md`; CHANGELOG-entry ссылается на `BUG-NNN`.

Дублирование — defect, фиксируется gap-анализом.

---

## §8. Bilingual policy (D-1)

Источник решения: D-1 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1.

- **Заголовки секций и identifiers — English:** `Status`, `Acceptance`, `Risks`, `Pre-flight`, `BR-N`, `TR-N`, `ADR-NNNN` — для grep-friendliness.
- **Проза — Russian:** объяснения, обоснования, narrative — для accessibility текущей команды.
- **Timestamps:** ISO-8601 в UTC.
- **Файловые имена — English** (по §2 naming conventions выше).

---

## §9. Emoji policy (G-9)

**Emoji запрещены** во всех файлах корпуса методологии и во всех новых артефактах, создаваемых по шаблонам корпуса.

Источник решения: G-9 disposition [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2 (gap «Стилистика prompt'ов: emoji vs no-emoji»).

Исключение: исторические файлы до Phase A — не переписываются (D-6 forward-only). Новые файлы — без emoji.

---

## §10. Observable verification

Любое заявление «X работает / X закрыто» сопровождается хотя бы одним из:
- PromQL-запросом и ожидаемым диапазоном;
- log-grep-командой и ожидаемым результатом;
- именем теста и счётчиком (`tests/test_X.py::TestY::test_z`);
- commit SHA или PR-номером.

Без одного из этих пунктов — заявление считается `proposed`, не `verified`.

---

## §11. Cursor-plans-friendly

- Каждый plan, согласованный через Cursor plan-mode, рекомендуется зафиксировать как `docs/plans/<topic>_PLAN.md` (не оставлять только в `.cursor/plans/`).
- Ссылка на plan-файл — обязательный cross-ref для соответствующей сессии (Layer 5).

---

## §12. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Дублирование утверждения в нескольких файлах | SSoT (§7): одно место, остальные ссылаются. |
| Emoji в файле корпуса | Удалить. Policy §9 нормативна. |
| RU-заголовок (`## Статус` вместо `## Status`) | Заменить на EN-вариант. Bilingual policy §8. |
| Документ без `Status` в шапке | Добавить `Status: Draft` как минимум. |
| Документ без cross-references | Добавить Up/Down/Lateral согласно §4. |
| `Stale`-документ без баннера | Добавить `> STALE — see <актуальный>` в шапку. |
| Dated doc без даты в имени файла | Переименовать с датой. |

---

## §13. Cross-references

**Up:** — (сквозные политики не ссылаются вверх по слоям).

**Down:** все per-layer документы ссылаются на этот файл для деталей по naming, IDs, lifecycle, deletion, SSoT, bilingual, emoji.

**Lateral:**
- [`00-overview.md`](00-overview.md) §5 — обзорная сводка политик.
- [`07-agent-contracts.md`](07-agent-contracts.md) §5 — universal agent rules, реализующие часть политик.
- [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1 — источники решений D-1, D-6 и G-9.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §9 — исходный каркас этого файла.
