# Methodology Corpus — Overview (Layer Map)

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §0.2, §1
> **Owner:** Methodology Lead (см. [`07-agent-contracts.md`](07-agent-contracts.md))
> **Applies to:** все артефакты `docs/methodology/`
> **Forbidden:** emoji в любых файлах корпуса (нормирует [§12 G-9 skeleton'а](STANDARD_SKELETON_v0.1.md#§123-process-gap'ы); полный текст — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji).
> **Created:** 2026-05-03 (Phase A Wave A2)

---

## §1. Цель корпуса методологии

Корпус `docs/methodology/` фиксирует **как мы пишем документацию и принимаем решения** в проекте TG_parser. Это нормативный набор правил, шаблонов и cross-ссылок для:

- (a) людей и AI-агентов, работающих с документацией проекта;
- (b) инструментов автоматизации (lint, CI-checks, agent prompts), которые проверяют соответствие нормам;
- (c) Phase B starter-kit'а — как источник для отчуждаемой версии стандарта.

**Не входит** в корпус: code style, CI pipeline, branching strategy, security policy, runtime деплой-операции, лицензия — см. [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md).

---

## §2. Карта семи слоёв

Стандарт делит проектную документацию и процесс на **7 слоёв**. Чтение сверху вниз — поток требований и артефактов: бизнес → стек → архитектура → дорожная карта → конкретная единица работы → её операционная судьба. Слой 7 (Agent contracts) — поперечный: он определяет, кто и как пишет в каждый из слоёв.

```mermaid
graph TD
  L1[Layer 1: Product and Business]
  L2[Layer 2: Tech foundation]
  L3[Layer 3: Architecture]
  L4[Layer 4: Roadmap and Strategy]
  L5[Layer 5: Process unit]
  L6[Layer 6: Quality and Ops]
  L7[Layer 7: Agent contracts]

  L1 --> L2
  L2 --> L3
  L3 --> L4
  L4 --> L5
  L5 --> L6
  L3 -.contracts feed.-> L5
  L6 -.feedback loop.-> L4
  L7 -.governs.-> L1
  L7 -.governs.-> L3
  L7 -.governs.-> L5
  L7 -.governs.-> L6
```

| # | Слой | Per-layer документ | Якорь в TG_parser |
|---|---|---|---|
| 1 | Product & Business | [`01-product-business.md`](01-product-business.md) | `docs/product-overview.md`, `docs/business-requirements.md` |
| 2 | Tech foundation | [`02-tech-foundation.md`](02-tech-foundation.md) | `docs/tech-stack.md`, `docs/technical-requirements.md` |
| 3 | Architecture | [`03-architecture.md`](03-architecture.md) | `docs/architecture.md`, `docs/pipeline.md`, `docs/adr/`, `docs/contracts/` |
| 4 | Roadmap & Strategy | [`04-roadmap-and-strategy.md`](04-roadmap-and-strategy.md) | `docs/notes/ROADMAP_*`, `docs/notes/FUTURE_FEATURES.md`, `docs/plans/` |
| 5 | Process unit | [`05-process-unit.md`](05-process-unit.md) | `docs/notes/START_PROMPT_*`, `SESSION*_HANDOFF*` |
| 6 | Quality & Ops | [`06-quality-and-ops.md`](06-quality-and-ops.md) | `docs/quality/`, `docs/runbooks/`, `docs/notes/BUG_LOG.md`, `CHANGELOG.md` |
| 7 | Agent contracts | [`07-agent-contracts.md`](07-agent-contracts.md) | `docs/notes/agents-roles.md`, `docs/quality/AGENT_PLAYBOOK.md` |

---

## §3. Единая структура per-layer документов

Каждый файл `01-…` … `07-…` описывает свой слой по фиксированной 7-атрибутной структуре. Это нормативно: per-layer документ без одного из атрибутов — defect.

| # | Атрибут | Что внутри |
|---|---|---|
| 1 | **Цель** | Зачем существует слой; какой вопрос он отвечает. |
| 2 | **Обязательные артефакты** | Без чего слой не существует. Таблица «артефакт / назначение / якорь в TG_parser». |
| 3 | **Опциональные артефакты** | Что добавляется по реальной нагрузке; примеры. |
| 4 | **Naming convention** | Конкретные правила имён файлов / IDs (`BR-N`, `ADR-NNNN`, etc.). |
| 5 | **Cross-reference контракт** | Что обязательно ссылается вверх (источник требований) / вниз (реализация) / горизонтально (связанные артефакты). |
| 6 | **Правила эволюции** | Кто меняет, по какому триггеру, что НЕ меняет. |
| 7 | **Anti-patterns** | Что делать НЕ надо + что делать вместо. Таблица «anti-pattern / fix». |

---

## §4. Базовые принципы

(Источник: [`STANDARD_SKELETON_v0.1.md` §0.2](STANDARD_SKELETON_v0.1.md#§02-базовые-принципы-наследование-от-существующих-артефактов). Все семь — нормативны для всего корпуса.)

1. **Низкий friction > идеальная классификация.** Лучше зафиксировать с приблизительной меткой, чем тормозить серией уточняющих вопросов. Origin: [`AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) §0–§1.
2. **Living standard.** Документ растёт по реальной нагрузке. Новая глава добавляется только после конкретного сбоя текущей версии (детали — [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) §когда добавлять главу).
3. **Документация как первоклассный артефакт.** Любая важная архитектурная сущность имеет: (a) контракт (схема/ADR), (b) реализацию, (c) тест, (d) запись в roadmap/CHANGELOG. Если хоть один пункт отсутствует — сущность не считается «существующей». Origin: [`adr/0006`](../adr/0006-karpathy-like-living-kb-principles.md) §2.
4. **Single source of truth.** Каждое требование/решение/инвариант живёт ровно в одном файле. Остальные ссылаются. Дублирование — defect (см. [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §SSoT).
5. **Move-only deletion.** Удаление навсегда невозможно: артефакт переезжает в `archive/` или в раздел `Triaged` с pointer'ом. Audit-trail обязателен. Origin: [`AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) §7.
6. **Observable verification.** Любое заявление «это работает / это закрыто» сопровождается воспроизводимым доказательством: PromQL-запрос, log-grep, commit SHA, тест-имя.
7. **Cross-references — обязательны.** Документ без ссылок на источник требований / реализацию / связанные артефакты — defect. Изолированный документ умирает (см. историю STALE-флагов в [`docs/notes/README.md`](../notes/README.md)).

---

## §5. Bilingual policy и наименование (минимум)

Полный текст — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md). Здесь — необходимое для понимания корпуса:

- **Заголовки секций и identifiers:** English — для grep-friendliness (`Status`, `Acceptance`, `Risks`, `Pre-flight`, `BR-N`, `TR-N`, `ADR-NNNN`).
- **Проза:** Russian — для accessibility текущей команды.
- **Timestamps:** ISO-8601 в UTC.
- **Файловые имена:**
  - `kebab-case.md` — top-level (`architecture.md`, `pipeline.md`).
  - `UPPER_SNAKE_CASE.md` — tooling/playbook (`BUG_LOG.md`, `AGENT_PLAYBOOK.md`).
  - `_TEMPLATE_*.md` — шаблоны (underscore-prefix для сортировки).
  - `NN-kebab-name.md` — per-layer файлы корпуса методологии.
- **Emoji:** **запрещены** во всех файлах корпуса методологии и во всех новых артефактах, создаваемых по шаблонам корпуса. Нормирует [§12 G-9 skeleton'а](STANDARD_SKELETON_v0.1.md#§123-process-gap'ы).

---

## §6. Как читать корпус

Рекомендованный порядок для нового читателя:

1. **Этот файл (`00-overview.md`)** — карта.
2. [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — общие правила (naming, IDs, cross-refs, lifecycle, deletion, SSoT, bilingual).
3. [`07-agent-contracts.md`](07-agent-contracts.md) — RACI для агентов: кто что трогает.
4. **Per-layer файлы по интересующему слою.** Например, для написания нового sprint prompt — читать [`05-process-unit.md`](05-process-unit.md) + [`templates/_TEMPLATE_START_PROMPT_FEATURE.md`](templates/_TEMPLATE_START_PROMPT_FEATURE.md).
5. [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) — как стандарт меняется.
6. [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md) — что НЕ покрывается + roadmap самого стандарта.

Корпус **не предполагается** к чтению целиком за один присест. Per-layer файлы — справочник по конкретному вопросу.

---

## §7. Lifecycle и эволюция

Каждый файл корпуса имеет в шапке `Status` (детали — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §lifecycle):

```
Draft  ──►  Active  ──►  Stale  ──►  Archived
                              │
                              └─ опционально: Superseded by <new>
```

- `Draft` — в работе, может ломаться.
- `Active` — нормативно, обзёрвабли утверждения.
- `Stale` — содержание устарело, документ ещё не заархивирован (в шапке — баннер «STALE — see <new>»).
- `Archived` — перемещён в `archive/` с pointer-баннером на актуальный.
- `Superseded by <new>` — следующий документ (например, ADR-NNNN, новая версия шаблона).

Изменения корпуса фиксируются в [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) §changelog корпуса. Bump версии корпуса (`v0.1` → `v0.2` → … → `v1.0`) — при существенном переструктурировании. Phase 0 → Phase A соответствует переходу `v0.1` → `v0.2`.

---

## §8. Cross-references

**Up:** —  (это вершина корпуса).

**Down:**
- Per-layer: [`01-product-business.md`](01-product-business.md), [`02-tech-foundation.md`](02-tech-foundation.md), [`03-architecture.md`](03-architecture.md), [`04-roadmap-and-strategy.md`](04-roadmap-and-strategy.md), [`05-process-unit.md`](05-process-unit.md), [`06-quality-and-ops.md`](06-quality-and-ops.md), [`07-agent-contracts.md`](07-agent-contracts.md).
- Cross-cutting: [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md).
- Meta: [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md), [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md).
- Templates: [`templates/`](templates/).
- Phase A artefacts: [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md), `PHASE_A_DEFERRED.md` (создаётся в Wave A5), `HANDOFF_TO_MAIN_ADR_0007.md` (создаётся в Wave A4).
- Predecessor: [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) (Status `Active` до завершения Phase A; в Wave A5 → `Superseded by 00-overview.md` либо `Snapshot`, см. [`PHASE_A_PLAN.md` §1 P-1](PHASE_A_PLAN.md#§1-locked-decisions-d-n)).

**Lateral:**
- [`AGENTS.md`](../../AGENTS.md) — workspace-rules этого worktree (forbidden actions, branch policy, sync с main).
- [`docs/notes/agents-roles.md`](../notes/agents-roles.md) — RACI базовых ролей (источник Layer 7).
- [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — операционный playbook (источник Layer 6).

---

## §9. Anti-patterns на уровне корпуса

| Anti-pattern | Что делать вместо |
|---|---|
| Per-layer документ без одного из 7 атрибутов §3 | Дописать недостающий атрибут до пометки `Status: Active`. |
| Дублирование одного утверждения в нескольких per-layer файлах | SSoT (§4 принцип 4): утверждение живёт в одном файле, остальные ссылаются. |
| Emoji в файле корпуса | Удалить. См. §5 + [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji. |
| RU-заголовок (`## Статус` вместо `## Status`) | Заменить на EN-вариант. См. §5 bilingual. |
| Документ без `Status` в шапке | Добавить `Status: Draft` минимум; повышать по мере готовности. |
| Documentation drift: правка кода / контракта без cross-ref в per-layer документ | См. [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §observable verification — каждое заявление «работает» сопровождается обзёрвабли. |
