# Layer 1 — Product and Business

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §2
> **Owner:** Product/BA (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2)
> **Applies to:** артефакты `docs/` уровня продукта и бизнес-требований
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Зафиксировать «зачем»: целевую аудиторию, проблемы, которые проект решает, бизнес-цели и метрики успеха. Этот слой — единственный источник истины при ответе на вопрос «нужно ли это вообще делать».

Слой 1 — вершина семислойной модели (см. [`00-overview.md`](00-overview.md) §2): он не ссылается вверх, но задаёт контекст для всех остальных слоёв.

---

## §2. Required artifacts

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| `product-overview.md` | Продуктовое описание: для кого, что решает, ценность | [`docs/product-overview.md`](../product-overview.md) |
| `business-requirements.md` | BR-N, UC-N, ограничения, метрики успеха | [`docs/business-requirements.md`](../business-requirements.md) |

Слой 1 существует, только если оба файла присутствуют и имеют `Status: Active`. Отсутствие любого из них — defect.

---

## §3. Optional artifacts

- `PRODUCT_STRATEGY_<TOPIC>_<YYYY-MM-DD>.md` — стратегические манифесты на специфические аудитории/направления (пример: [`docs/notes/PRODUCT_STRATEGY_AUDIENCE_DRIVEN_2026-05-02.md`](../notes/PRODUCT_STRATEGY_AUDIENCE_DRIVEN_2026-05-02.md)).
- `MONETIZATION_*.md`, `BUSINESS_MODEL_*.md` — отдельные обоснования экономики (пример: [`docs/notes/MONETIZATION_MECHANISMS_2026-05-02.md`](../notes/MONETIZATION_MECHANISMS_2026-05-02.md)).

Опциональные артефакты создаются по реальной нагрузке; их отсутствие — не defect.

---

## §4. Naming convention

- Обязательные top-level документы: `kebab-case.md` (`product-overview.md`, `business-requirements.md`).
- Стратегические манифесты: `UPPER_SNAKE_CASE_TOPIC_YYYY-MM-DD.md` — дата обязательна, без неё невозможно отличить актуальный от устаревшего.
- ID-форматы:
  - `BR-N` — business requirement (монотонный счётчик).
  - `UC-N` — use case.
  - `KPI-N` — метрика успеха.

Полные правила naming — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §naming.

---

## §5. Cross-reference contract

- **Up:** слой 1 — вершина; ссылок вверх нет.
- **Down:** `technical-requirements.md` (Layer 2) ссылается на конкретные `BR-N` через поле `Source: BR-X` в каждом TR.
- **Lateral:** `product-overview.md` ↔ `business-requirements.md` ↔ `PRODUCT_STRATEGY_*` — ссылки допустимы и рекомендуются.

Документ без хотя бы одной down-ссылки — signal к проверке traceability в Layer 2.

---

## §6. Evolution rules

- **Trigger обновления:** изменение целевой аудитории, появление новой метрики или UC, ревизия стратегического направления.
- **Кто меняет:** Product/BA-агент (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2, RACI).
- **Не делает Product/BA-агент:** не трогает архитектуру и стек — для этого есть Layer 2/3.
- **Cascading:** при изменении BR — обязательно проверить impact на TR в Layer 2, и при необходимости — инициировать новый ADR в Layer 3.
- **Добавление главы:** только после конкретного сбоя (принцип §4.2 [`00-overview.md`](00-overview.md) «living standard»).

---

## §7. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Технические детали в `product-overview.md` («используем PostgreSQL, asyncpg…») | Переместить в `tech-stack.md` (Layer 2); в product-документе оставить ссылку «технический стек — см. `docs/tech-stack.md`». |
| Стратегический манифест прямо в `business-requirements.md` | Вынести в `PRODUCT_STRATEGY_<TOPIC>_<DATE>.md`; в BR оставить ссылку. |
| BR без явного UC или метрики | Каждый BR сопровождается минимум одним `UC-N` или `KPI-N`. |
| Обновление BR без cascading-проверки TR/архитектуры | Workflow: BR-change → TR-impact-check → «нужен ли новый ADR?» → обновление Layer 4 (roadmap). |
| Strategy-документ без даты в имени | Дата обязательна: без неё нельзя отличить актуальный от устаревшего (G-9 style: forward-only). |

---

## §8. Cross-references

**Up:** — (вершина корпуса слоёв).

**Down:**
- [`02-tech-foundation.md`](02-tech-foundation.md) — TR ссылаются на BR из этого слоя.
- [`04-roadmap-and-strategy.md`](04-roadmap-and-strategy.md) — roadmap-элементы обязаны ссылаться на BR.

**Lateral:**
- [`00-overview.md`](00-overview.md) §2 — карта слоёв (источник этого файла).
- [`07-agent-contracts.md`](07-agent-contracts.md) §2 — RACI роли Product/BA.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — naming, IDs, lifecycle.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §2 — исходный каркас этого слоя.
