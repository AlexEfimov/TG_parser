# Layer 7 — Agent Contracts

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §8
> **Owner:** Methodology Lead
> **Applies to:** все роли агентов, работающих в слоях 1–6
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Зафиксировать **кто и что** делает в каждом из слоёв 1–6. Layer 7 — поперечный: он определяет границы ответственности агентов (человеческих и AI), правила коммуникации между ними, ограничения автономии. Без явного RACI — agent drift неизбежен.

---

## §2. Roles

Пять базовых ролей (источник: [`docs/notes/agents-roles.md`](../notes/agents-roles.md)):

| Роль | Ответственность | Основные артефакты (R/W) |
|---|---|---|
| Product/BA | бизнес-цели, UC, метрики, стратегия | `product-overview.md`, `business-requirements.md`, `PRODUCT_STRATEGY_*` |
| Tech/Requirements | TR/NFR, технический стек | `technical-requirements.md`, `tech-stack.md` |
| Architecture | архитектура, ADR, контракты | `architecture.md`, `pipeline.md`, `adr/`, `contracts/` |
| Implementation | код, тесты | `tg_parser/**`, `tests/**` |
| QA / Ops | тестирование, quality, runbook'и | `tests/**`, `quality/`, `runbooks/`, `BUG_LOG.md` |

Дополнительная роль, специфичная для этого worktree:

| Роль | Ответственность |
|---|---|
| Methodology Lead | корпус `docs/methodology/`, шаблоны, lifecycle стандарта |

---

## §3. Optional artifacts

Дополнительные артефакты, создаваемые по реальной нагрузке (не обязательны для функционирования слоя):

- Swimlane-диаграммы поток решений между ролями — для сложных multi-role сценариев.
- Per-agent `AGENTS.md` — workspace-level файл ограничений для конкретного worktree (пример: [`AGENTS.md`](../../AGENTS.md) этого worktree).
- Extended RASCI (с `Support`-столбцом) — если базовая RACI недостаточно детальна.
- Onboarding checklist для новой роли — при добавлении роли в проект.

---

## §4. RACI matrix

| Артефакт / Действие | Product/BA | Tech | Arch | Impl | QA/Ops |
|---|---|---|---|---|---|
| Update `business-requirements.md` | **D**+A | C | C | I | I |
| Update `technical-requirements.md` | C | **D**+A | C | I | I |
| Create new ADR | I | C | **D**+A | C | I |
| Update `architecture.md` / contracts | I | C | **D**+A | C | C |
| Implement feature | I | I | C | **D**+A | C |
| Write tests / coverage | I | I | I | C | **D**+A |
| Open BUG_LOG entry | I | I | C | C | **D**+A |
| Quality INBOX entry | I | I | I | I | **D**+A |
| Runbook update | I | C | C | C | **D**+A |
| CHANGELOG entry | I | I | I | **D**+A | C |
| Update methodology corpus | I | I | C | I | I |

`D` = Decider, `A` = Approver, `C` = Consulted, `I` = Informed. `D+A` совмещён там, где роль и предлагает, и утверждает.

---

## §5. Cross-zone restrictions

Запреты пересечения зон (источник: [`docs/notes/agents-roles.md`](../notes/agents-roles.md), нормативно):

- Implementation-агент **не** редактирует BR/TR/tech-stack/ADR без явного запроса.
- Product-агент **не** трогает архитектуру и стек.
- Tech-агент **не** меняет код напрямую; архитектурные изменения — через ADR.
- QA/Ops-агент **не** добавляет новую бизнес-логику в код; работает только с тестами/fixtures/runbook'ами.
- Любой агент **не** делает `git commit / push` без явного запроса пользователя (нормативно: [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) §10).
- Methodology Lead **не** делает commit без явного `docs(methodology): …` запроса (AGENTS.md).

---

## §6. Universal agent rules

Сквозные правила для всех ролей (перенесено из [`AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) §10):

1. **Не галлюцинировать детали.** Любое утверждение «вероятно в `<file>:<line>`» — только при явном источнике (лог, трейс, тест). Иначе — `[agent note: suspected …]`.
2. **Уважать severity пользователя.** Не повышать severity наблюдения, поставленной пользователем; своё мнение — в `Заметки`.
3. **Не изобретать taxonomy-метки.** Если ни один лейбл не подходит — обновить `TAXONOMY.md` отдельной правкой, потом использовать новую метку.
4. **Не удалять.** Только move-only; audit-trail обязателен.
5. **Не коммитить без запроса.** Никогда.
6. **Cross-reference обязателен.** Любой созданный артефакт — со ссылками вверх/вниз/горизонтально.
7. **Plan-mode discipline.** В `plan-mode` — только research + план; никаких изменений файлов.

---

## §7. Minimum START_PROMPT requirements

Любой prompt для агента обязан содержать шесть минимальных пунктов (даже для tiny tasks):

1. **Mission** — одно-два предложения цели.
2. **Roadmap placement** — где это в roadmap (или явное «не привязан, hotfix»).
3. **Required reads** — список файлов в порядке чтения.
4. **Locked decisions** — что не обсуждается в этой сессии.
5. **Out of scope** — что явно НЕ делать.
6. **Acceptance** — как поймём, что задача закрыта.

Без этих шести пунктов — агент должен запросить уточнения, а не начинать работу.

---

## §8. Naming convention

Layer 7 не вводит своих naming-конвенций поверх [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md). Исключение: файлы артефактов ролей (`agents-roles.md`, `AGENT_PLAYBOOK.md`) — `UPPER_SNAKE_CASE.md` для tooling.

---

## §9. Cross-reference contract

- **Up:** — (Layer 7 — поперечный, не входит в иерархию Layer 1–6).
- **Down:** Layer 7 управляет поведением в слоях 1, 3, 5, 6 (см. диаграмму [`00-overview.md`](00-overview.md) §2).
- **Lateral:** [`docs/notes/agents-roles.md`](../notes/agents-roles.md) — исходный RACI; [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — операционный playbook.

---

## §10. Evolution rules

- **Trigger новой роли:** появление нового класса задач, не покрытого существующими ролями (например, роль Security-агента при введении RBAC).
- **Trigger нового ограничения:** реальное нарушение (agent drift), зафиксированное в INBOX или BUG_LOG.
- **Кто меняет:** Methodology Lead; изменения RACI — только после согласования пользователем.

---

## §11. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Implementation-агент создаёт ADR | ADR создаёт Architecture-агент; Implementation может предложить в комментарии к PR. |
| Один большой «delegate-all» prompt без разделения ролей | Разбить на 2–3 prompt'а с явными ролями; иначе агент путается, в каком слое работать. |
| Авто-коммит после успешных тестов | Никогда. Только явный запрос пользователя. |
| Агент добавляет emoji в ответы | Bilingual policy D-1 + G-9: emoji запрещены во всех артефактах корпуса методологии. |
| START_PROMPT без шести минимальных блоков | Возвращать «нужны уточнения» перед началом работы. |

---

## §12. Cross-references

**Up:** — (поперечный слой).

**Down:**
- [`01-product-business.md`](01-product-business.md), [`03-architecture.md`](03-architecture.md), [`05-process-unit.md`](05-process-unit.md), [`06-quality-and-ops.md`](06-quality-and-ops.md) — слои, где RACI применяется.

**Lateral:**
- [`00-overview.md`](00-overview.md) §2 — карта слоёв.
- [`docs/notes/agents-roles.md`](../notes/agents-roles.md) — базовые роли (источник, нормативно).
- [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — операционный playbook (нормативно).
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — universal naming и lifecycle.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §8 — исходный каркас этого слоя.
