# Layer 4 — Roadmap and Strategy

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §5
> **Owner:** Product/BA + Architecture (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2)
> **Applies to:** `docs/notes/ROADMAP_*`, `docs/notes/FUTURE_FEATURES.md`, `docs/plans/`
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Зафиксировать «что и в каком порядке» — на уровне волн, спринтов и сессий. Связать business pull (Layer 1) с tech push (Layer 2/3) и process throughput (Layer 5). Этот слой отвечает на вопрос «что мы делаем сейчас, что потом, и почему в таком порядке».

---

## §2. Hierarchy

Артефакты слоя образуют иерархию «стратегия → тактика → исполнение»:

```
Strategy (PRODUCT_STRATEGY_*)
  └─ Roadmap (ROADMAP_*)
      └─ Wave (1, 2, …)
          └─ Sprint / Feature (F11, F5-C, D.1, A.4, …)
              └─ Plan (docs/plans/<FEATURE>_PLAN.md)
                  └─ Prompt (docs/notes/START_PROMPT_*)
                      └─ Session execution (Layer 5)
```

---

## §3. Required artifacts

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| Активный roadmap (единственный) | «карта на сейчас», status waves/features | [`docs/notes/ROADMAP_V3_PRODUCTION_FIRST.md`](../notes/ROADMAP_V3_PRODUCTION_FIRST.md) |
| `FUTURE_FEATURES.md` | Полный реестр планируемых фич с зависимостями | [`docs/notes/FUTURE_FEATURES.md`](../notes/FUTURE_FEATURES.md) |
| Plan-документ на крупный sprint/wave | Детальный WBS, acceptance criteria, риски | [`docs/plans/F6_SCHEDULED_DIGESTS_PLAN.md`](../plans/F6_SCHEDULED_DIGESTS_PLAN.md) |

**Канон-правило:** в каждый момент времени активен **ровно один** «главный» roadmap. Все остальные — либо в `docs/archive/` с баннером-указателем, либо узкоспециальные с явным `Scope:` в шапке.

---

## §4. Optional artifacts

- `PARITY_DECISION_TRACKING.md` — журнал отложенных/нерешённых архитектурных вопросов (`P-N`, `O-N`), которые не созрели для ADR.
- `ROADMAP_<TOPIC>_*.md` — параллельные roadmap'ы для отдельных контрактов/направлений (как [`ROADMAP_KARPATHY_LIKE_LIVING_KB.md`](../notes/ROADMAP_KARPATHY_LIKE_LIVING_KB.md)). Обязан содержать `Scope:` в шапке.
- Review-документы (`REVIEW_YYYY-MM-DD_*`) после крупных wave-closure.
- Snapshot-roadmap: `<roadmap>_snapshot_<date>.md` — исторический срез, не главный документ.

---

## §5. Naming convention

- Главный roadmap: `ROADMAP_<VERSION_OR_THEME>.md` в `docs/notes/`. При устаревании — move в `docs/archive/` с баннером.
- Plan-документ: `<FEATURE>_<PHASE>_PLAN.md` или `<TOPIC>_PLAN.md` в `docs/plans/`.
- Strategy: `PRODUCT_STRATEGY_<TOPIC>_<YYYY-MM-DD>.md` в `docs/notes/` — дата обязательна.
- Параллельный roadmap: `ROADMAP_<TOPIC>[_<YYYY-MM-DD>].md` — всегда с явным `Scope:`.

Полные правила naming — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §naming.

---

## §6. Plan document structure

Нормативная структура plan-документа (источник: [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §5.5; референс: [`docs/plans/F6_SCHEDULED_DIGESTS_PLAN.md`](../plans/F6_SCHEDULED_DIGESTS_PLAN.md)):

```
## Context
## Architecture / Design  (DB / domain / service / prompt / scheduling / tools)
## Commit 1 — <name>
   - sub-step 1
   - sub-step 2
   - suggested commit message
## Commit 2 — <name>
…
## Order of work
## Acceptance / DoD
## Out of scope
## Risks and mitigation
## Related documents
```

Полный шаблон — [`templates/_TEMPLATE_PLAN.md`](templates/_TEMPLATE_PLAN.md) (создаётся в Wave A3).

---

## §7. Cross-reference contract

- **Up:** каждый roadmap-элемент обязан ссылаться на минимум один `BR-N` (Layer 1).
- **Down:** каждый START_PROMPT (Layer 5) ссылается на свой roadmap-узел; каждый ADR (Layer 3) — на wave/sprint, в рамках которого создан.
- **Lateral:** plan ↔ START_PROMPT ↔ записи в `FUTURE_FEATURES`; review-документ ↔ план, который он суммирует.

---

## §8. Evolution rules

- **Trigger:** закрытие волны, появление новой стратегической инициативы, существенный re-rank приоритетов.
- **Кто меняет:** Product/BA-агент (roadmap, strategy); Architecture-агент (plan-документы с архитектурным scope).
- **Snapshot:** допустимо иметь `<roadmap>_snapshot_<date>.md` для исторических срезов, но это всегда производный, не главный документ.
- **После создания plan'а:** обязательно добавить/обновить соответствующую запись в `FUTURE_FEATURES.md` в той же сессии.

---

## §9. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Два «главных» roadmap'а одновременно (G-1 gap) | Один из них — в `docs/archive/` с баннером. Если нет консенсуса — через ADR. |
| Plan без ссылки на roadmap-узел | Перед написанием plan'а — добавить узел в roadmap. |
| Strategy-документ без даты в имени | Дата обязательна в имени файла. |
| `FUTURE_FEATURES` не отражает фичи из plan'ов | После создания plan'а — обновить `FUTURE_FEATURES.md` в той же сессии. |
| Wave закрыта без review-документа | Для крупных wave — `REVIEW_YYYY-MM-DD_*.md` обязателен. |

---

## §10. Cross-references

**Up:**
- [`01-product-business.md`](01-product-business.md) — `BR-N`, на которые ссылаются roadmap-элементы.
- [`03-architecture.md`](03-architecture.md) — ADR, которые возникают в рамках этого слоя.

**Down:**
- [`05-process-unit.md`](05-process-unit.md) — START_PROMPT'ы ссылаются на roadmap-узлы.

**Lateral:**
- [`00-overview.md`](00-overview.md) §2 — карта слоёв.
- [`07-agent-contracts.md`](07-agent-contracts.md) §2 — RACI владельцев этого слоя.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — naming, lifecycle.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §5 — исходный каркас этого слоя.
- [`templates/_TEMPLATE_PLAN.md`](templates/_TEMPLATE_PLAN.md) — шаблон plan-документа (Wave A3).
