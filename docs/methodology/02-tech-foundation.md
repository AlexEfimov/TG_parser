# Layer 2 — Tech Foundation

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §3
> **Owner:** Tech/Requirements (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2)
> **Applies to:** артефакты `docs/` уровня технического стека и требований
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Перевести «зачем» из Layer 1 в «как технически» — на уровне зафиксированных решений по стеку (язык, базы данных, frameworks, LLM-провайдеры) и нефункциональных требований (производительность, надёжность, observability). Этот слой отвечает на вопрос «какими инструментами и с какими ограничениями мы это делаем».

Каждое техническое требование здесь трассируется вверх — к конкретному `BR-N` из Layer 1 (см. [`01-product-business.md`](01-product-business.md)).

---

## §2. Required artifacts

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| `tech-stack.md` | Зафиксированный стек, версии, обоснования выбора | [`docs/tech-stack.md`](../tech-stack.md) |
| `technical-requirements.md` | TR-N, NFR-N, traceability к BR | [`docs/technical-requirements.md`](../technical-requirements.md) |

Оба файла обязательны. TR без traceability — defect (либо явно помечается как `NFR (no business origin)`).

---

## §3. Optional artifacts

- `ENV_VARIABLES_GUIDE.md` — справочник переменных окружения (пример: [`ENV_VARIABLES_GUIDE.md`](../../ENV_VARIABLES_GUIDE.md)).
- `LLM_SETUP_GUIDE.md`, `MULTI_CHANNEL_GUIDE.md` — операционные guides для специфических подсистем.
- `technical-debt-roadmap.md` — отдельный реестр техдолга (если `TD-N`-записей накопилось достаточно, чтобы оправдать отдельный файл).

---

## §4. Naming convention

- Обязательные документы: `kebab-case.md` (`tech-stack.md`, `technical-requirements.md`).
- ID-форматы:
  - `TR-N` — technical requirement (монотонный счётчик).
  - `NFR-N` — non-functional requirement.
  - `TD-N` — tech debt (двузначный счётчик: `TD-01`, `TD-02`).
- Каждый `TR-N` обязан содержать поле `Source: BR-X` (или явную пометку `NFR — no business origin`).

Полные правила naming — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §naming.

---

## §5. Cross-reference contract

- **Up:** каждый `TR-N` ссылается на ≥1 `BR-N` из [`01-product-business.md`](01-product-business.md) (или явно помечен как `NFR`).
- **Down:** Layer 3 (ADR, `architecture.md`) ссылается на конкретные `TR-N` при обосновании архитектурных решений.
- **Lateral:** `tech-stack.md` ↔ `technical-requirements.md` (стек реализует TR); `ENV_VARIABLES_GUIDE.md` ↔ конкретные `TR-N` с операционными требованиями.

---

## §6. Evolution rules

- **Trigger:** новый `TR/NFR` из изменённого `BR`; решение сменить технологию (рождает ADR в Layer 3).
- **Кто меняет:** Tech/Requirements-агент (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2).
- **Архитектурные изменения:** только через ADR в Layer 3, со ссылками в обе стороны (`TR-N` → `ADR-NNNN` и обратно).
- **Не делает Tech-агент:** не меняет код напрямую и не создаёт ADR без Architecture-агента.
- **Cascading:** при смене стека — обязательно проверить, не ломается ли трассируемость `TR → BR` и не появляются ли новые `ADR-trigger`-сценарии.

---

## §7. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| `TR-N` без поля `Source: BR-X` | Либо добавить ссылку на BR, либо явно пометить `NFR (no business origin)`. |
| Смена технологии «по месту» в `tech-stack.md` без ADR | Создать `ADR-NNNN` с альтернативами, последствиями и traceability к `TR-N`. |
| Дублирование текста TR в коде или в другом документе | TR живёт **только** в `technical-requirements.md`; код ссылается по `TR-N` в комментарии, не копирует текст. |
| `tech-stack.md` без версий зависимостей | Каждая технология — с явной версией или диапазоном; «последняя» как версия — не допускается. |
| Техдолг фиксируется только в коде-комментарии без `TD-N` | Любой осознанный техдолг → запись `TD-N` в `technical-requirements.md` или в `technical-debt-roadmap.md`. |

---

## §8. Cross-references

**Up:**
- [`01-product-business.md`](01-product-business.md) — источник `BR-N` для трассируемости.

**Down:**
- [`03-architecture.md`](03-architecture.md) — ADR и `architecture.md` ссылаются на `TR-N`.

**Lateral:**
- [`00-overview.md`](00-overview.md) §2 — карта слоёв.
- [`07-agent-contracts.md`](07-agent-contracts.md) §2 — RACI роли Tech/Requirements.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — naming, IDs, lifecycle.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §3 — исходный каркас этого слоя.
