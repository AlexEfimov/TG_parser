# Layer 3 — Architecture

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §4
> **Owner:** Architecture (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2)
> **Applies to:** `docs/architecture.md`, `docs/pipeline.md`, `docs/adr/`, `docs/contracts/`
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Описать «как» на уровне модулей, границ, контрактов между ними и зафиксированных архитектурных решений с обоснованием. Этот слой — самый «жёсткий»: нарушение контракта (JSON Schema) равнозначно багу; изменение ADR без нового ADR — нарушение process. Layer 3 принимает требования из Layer 2 и задаёт рамки для Layer 5 (конкретные сессии реализации).

---

## §2. Required artifacts

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| `architecture.md` | Целевая архитектура, модули, инварианты, code map | [`docs/architecture.md`](../architecture.md) |
| `pipeline.md` | Алгоритмы основного pipeline, данные между этапами | [`docs/pipeline.md`](../pipeline.md) |
| `adr/NNNN-*.md` | Архитектурные решения; только `Accepted`-статус нормативен | [`docs/adr/`](../adr/) |
| `contracts/*.schema.json` | Формальные DTO-контракты между модулями | [`docs/contracts/`](../contracts/) |

Все четыре категории обязательны. Отсутствие контракта для межмодульного DTO — defect; решение без ADR — неформальный долг.

---

## §3. Optional artifacts

- Дополнительные диаграммы (`C4-*.md`, `sequence-*.md`) — при необходимости визуализировать сложные взаимодействия.
- `testing-strategy.md` — если стратегия тестирования достаточно сложна, чтобы жить отдельно от `architecture.md`.

---

## §4. Naming convention

- `architecture.md`, `pipeline.md` — `kebab-case.md`.
- ADR: `NNNN-kebab-slug.md`, монотонный четырёхзначный счётчик. Номер не переиспользуется никогда. Архивный ADR (`Superseded` / `Deprecated`) **остаётся на месте**; новый получает следующий номер.
- Контракты: `entity.schema.json` в `snake_case` (`raw_telegram_message`, `processed_document`, `topic_card`, `topic_card_version`, `topic_bundle`, `knowledge_base_entry`).
- ID: `ADR-NNNN` при ссылках из других документов.

Полные правила naming — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §naming.

---

## §5. Cross-reference contract

- **Up:** каждый ADR ссылается на `TR-N` и/или `BR-N` в секции `## Context`; `architecture.md` ссылается на конкретные `ADR-NNNN`.
- **Down:** код-комментарии и тесты ссылаются на `ADR-NNNN` / `TR-N` / `BR-N` там, где применимо. Реализации контрактов (`tg_parser/domain/models.py`) ссылаются на соответствующий `*.schema.json`.
- **Lateral:** `architecture.md` ↔ `pipeline.md` ↔ ADR ↔ contracts. Каждый ADR может ссылаться на другие ADR (`Supersedes ADR-NNNN`).

---

## §6. Evolution rules

**ADR trigger** — любое решение, которое:
- сложно вернуть назад без миграции данных или кода,
- затрагивает более одного модуля,
- явно противоречит предыдущему ADR.

**Contracts trigger** — любое изменение DTO между модулями, включая добавление обязательного поля или изменение типа.

**Кто меняет:** Architecture-агент (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2). Implementation-агент не меняет ADR и contracts без согласования с Architecture-агентом.

**Breaking change в contracts:** требует ADR с разделом «миграция данных» + `BREAKING` маркер в `CHANGELOG.md`.

---

## §7. ADR template (нормативно с ADR-0007)

Каноническая 7-секционная структура (закрывает G-5 из [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2):

```
## Status               (Accepted | Proposed | Superseded by ADR-NNNN | Deprecated — дата)
## Context              (что побудило решение; ссылки на BR-N / TR-N / incidents)
## Decision             (короткая суть решения)
## Alternatives         (A / B / C с trade-offs)
## Consequences
   ### Positive
   ### Negative / accepted debt
   ### Unchanged
## Review conditions    (триггеры для нового ADR)
## References           (BR, TR, contracts, related ADR, code anchors)
```

Полный шаблон — [`templates/_TEMPLATE_ADR_v2.md`](templates/_TEMPLATE_ADR_v2.md) (создаётся в Wave A3).

Применяется **forward-only**: к `ADR-0007` и далее. Ранние ADR (`0001..0006`) сохраняют свой формат (D-6 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1).

---

## §8. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Решение принято, код смерджен, ADR не написан | ADR пишется до или в одном PR с реализацией. Если решение принято в спешке — `Status: Proposed`, доработать в следующей сессии. |
| Изменение JSON Schema без bump-плана | Внести ADR с разделом «миграция данных» + `BREAKING` в CHANGELOG. |
| Архитектурные выводы в `docs/notes/` вместо ADR | Любое «мы решили X» в notes — кандидат на ADR (история: Living-KB принципы → [`adr/0006`](../adr/0006-karpathy-like-living-kb-principles.md)). |
| Инвариант дублируется в `architecture.md` и в ADR | Инвариант живёт в ADR; `architecture.md` ссылается. SSoT. |
| ADR без ссылки на BR/TR в секции Context | Добавить трассируемость к источнику требования; если источника нет — явно написать «triggered by operational observation». |

---

## §9. Cross-references

**Up:**
- [`02-tech-foundation.md`](02-tech-foundation.md) — TR, на которые ссылаются ADR.

**Down:**
- [`05-process-unit.md`](05-process-unit.md) — START_PROMPT'ы ссылаются на ADR при сессиях реализации.

**Lateral:**
- [`00-overview.md`](00-overview.md) §2 — карта слоёв.
- [`07-agent-contracts.md`](07-agent-contracts.md) §2 — RACI Architecture-агента.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — naming, IDs, lifecycle, deletion, SSoT.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §4 — исходный каркас этого слоя.
- [`templates/_TEMPLATE_ADR_v2.md`](templates/_TEMPLATE_ADR_v2.md) — канонический ADR-шаблон (Wave A3).
