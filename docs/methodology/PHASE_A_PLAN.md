# Phase A — Internal Formalization Plan

> **Status:** `Active` (Wave A1 закрыта 2026-05-03, see §3.1)
> **Version:** `v0.1`
> **Date:** 2026-05-03
> **Predecessor:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) (Phase 0, согласован)
> **Trigger:** пользовательский запрос «Запускай работу над Phase A» от 2026-05-03.
> **Scope:** методологический корпус `docs/methodology/` + точки входа `docs/README.md` + handoff для `ADR-0007` в main worktree.

---

## §0. Контекст

### §0.1. Где мы

- Phase 0 завершена: каркас стандарта зафиксирован в [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) (15 секций, 7 слоёв, 11 gap'ов в §12).
- Phase A — следующая по [§13.2 skeleton'а](STANDARD_SKELETON_v0.1.md#§132-phase-a--internal-formalization-следующая); её deliverable — **расщепление каркаса на per-layer документы + шаблоны + закрытие gap'ов**.
- Workstream isolation активна (§0.5 skeleton'а): worktree `methodology` (этот), branch `methodology`, не сливается в `main` до DoD Phase A.

### §0.2. Required reads (для агента, продолжающего работу)

1. [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) — каркас.
2. [`AGENTS.md`](../../AGENTS.md) — workspace-rules этого worktree.
3. [`docs/notes/agents-roles.md`](../notes/agents-roles.md) — базовые роли.
4. [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — операционный playbook.
5. Этот файл.

### §0.3. Cross-references

- **Up:** [`STANDARD_SKELETON_v0.1.md` §13.2](STANDARD_SKELETON_v0.1.md#§132-phase-a--internal-formalization-следующая) (DoD Phase A), [§14](STANDARD_SKELETON_v0.1.md#§14-open-questions-до-phase-a) (open questions).
- **Down:** будущие per-layer документы `docs/methodology/00-overview.md` … `10-evolution-and-roadmap.md`, шаблоны `docs/methodology/templates/`, `HANDOFF_TO_MAIN_ADR_0007.md`.
- **Lateral:** [`AGENTS.md`](../../AGENTS.md) (forbidden actions), [`AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) (lifecycle/anti-patterns источник).

---

## §1. Locked decisions (D-N)

Резолвлены open questions из [§14 skeleton'а](STANDARD_SKELETON_v0.1.md#§14-open-questions-до-phase-a) + развилки, выявленные на старте Phase A. Каждое D-N можно пересмотреть **до** старта Wave A2 — после старта пересмотр оформляется как новое D-N с указанием того, какое отменено.

| ID | Развилка | Принятое решение | Обоснование |
|---|---|---|---|
| **D-1** | Язык документов методологии (§14.1) | Bilingual: RU-проза + EN-заголовки структурных блоков (`Status`, `Acceptance`, `Risks`, `Pre-flight`). | Переиспользование §0.3 skeleton'а, grep-friendliness заголовков, accessibility прозы. |
| **D-2** | Включать ли в gap-list (§14.2) ADR-prescriptions | Нет. Gap-list остаётся observation-only. Закрытие gap'а реализуется новой методологической нормой (шаблон/правило) или явным переносом в `FUTURE_FEATURES.md` с обоснованием. | Сохраняем lifecycle §10.1 («не добавляем главу на всякий случай»). ADR-prescriptions = work для main worktree после Phase A. |
| **D-3** | Стратегия `ADR-0007-methodology-canonization` (DoD Phase A vs запрет ADR в этом worktree, [`AGENTS.md`](../../AGENTS.md)) | ADR создаётся в **main worktree** Architecture-агентом. Этот worktree готовит [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md) с контекстом, predecessor-ADR ссылками, формулировкой решения. После создания ADR в main — методология видит его через `git rebase main` и может ссылаться. | AGENTS.md прямой запрет. ADR-0007 — это решение «методология теперь нормативна», его утверждение принадлежит архитектурному уровню, а не методологическому worktree. |
| **D-4** | Branching strategy в Phase A (§14.5) | Out of scope Phase A. Переносится в `FUTURE_FEATURES.md` отдельной строкой `methodology-branching-strategy`. | Branching strategy — решение для всего проекта; обсуждение его в methodology worktree без main-context создаёт риск несовместимости. |
| **D-5** | Pointer на skeleton из `notes/README.md` и корневого `README.md` (§14.3) | В Phase A создаём `docs/README.md` (entry point, закрывает [§12.1.2 gap](STANDARD_SKELETON_v0.1.md#§121-структурные-gap'ы)). Корневой `README.md` НЕ трогаем. `docs/notes/README.md` НЕ трогаем (он `STALE` — отдельная задача архивирования вне scope, см. §6). | Минимальное вмешательство в существующие файлы (`docs/notes/` запрещён к правке по AGENTS.md, корневой README — out of methodology scope). |
| **D-6** | Retrofit historical docs vs forward-only (§14.4) | Forward-only. Старые ADR (`0001..0006`) сохраняют 5/7-секционный формат как было. Новый шаблон `_TEMPLATE_ADR_v2.md` применяется только к ADR начиная с `0007`. Аналогично — старые START_PROMPT не переименовываются. | Skeleton §13.4 уже out of scope; phase A не должна создавать миграционный долг. Retrofit — добровольный «по случаю» (§14.4 рекомендация). |
| **D-7** | Формат документов (Markdown / mdBook / MkDocs) | Markdown без статсайт-генератора. Cross-refs — относительные ссылки. | Никакой инфраструктурной нагрузки. mdBook/MkDocs можно навесить позже без изменения исходников. |

**Pending decisions** (намеренно НЕ резолвлены — выйдут на этапе Wave A5 ретроспективы):

- **P-1:** судьба `STANDARD_SKELETON_v0.1.md` после Phase A — `Superseded by docs/methodology/00-overview.md` или сохранить как «исторический документ-снимок Phase 0»?
- **P-2:** нужен ли в Phase A файл `docs/methodology/00-meta-this-corpus.md` (мета-описание самого корпуса) или `docs/methodology/README.md` достаточно?

---

## §2. Scope — какие gap'ы из §12 закрываются Phase A

Каждый gap из [§12 skeleton'а](STANDARD_SKELETON_v0.1.md#§12-gap-анализ-к-текущему-tg_parser) получает в Phase A одну из трёх диспозиций:

- **`close`** — закрывается методологически в этой фазе (новый шаблон/правило/файл).
- **`defer`** — переносится в `FUTURE_FEATURES.md` с обоснованием. Решает следующая фаза или отдельная сессия в main worktree.
- **`observe`** — остаётся observation-only, действий не требует.

| # | Gap из §12 | Disposition | Где закрывается / куда переносится |
|---|---|---|---|
| **G-1** | Два параллельных roadmap-семейства (DEVELOPMENT_ROADMAP* + ROADMAP_V3*) | `defer` | `FUTURE_FEATURES`: `methodology-canonical-roadmap-merge`. Влияет на main worktree (требует ADR + move старых roadmap'ов в archive) — вне scope этого worktree. |
| **G-2** | Отсутствует `docs/README.md` | **`close`** (Wave A4) | Создаём `docs/README.md` как entry point. |
| **G-3** | `docs/notes/README.md` помечен STALE, не заархивирован | `defer` | `FUTURE_FEATURES`: `archive-stale-notes-readme`. Архивирование `docs/notes/` — отдельная задача в main (запрет AGENTS.md). |
| **G-4** | `docs/notes/` смешивает категории (prompts, handoffs, BUG_LOG, strategy…) | `defer` | `FUTURE_FEATURES`: `notes-folder-restructure`. Реструктуризация с move-only (§9.5) — main worktree, после Phase A. |
| **G-5** | ADR-шаблон вырос с 5 до 7 секций без объявления версии | **`close`** (Wave A3) | Создаём `_TEMPLATE_ADR_v2.md` (7-секционный, формализован). Применяется только forward (D-6). |
| **G-6** | JSON Schema без `$id`-версионирования | `defer` | `FUTURE_FEATURES`: `contracts-schema-versioning`. Требует кода/миграций — main worktree. |
| **G-7** | DoD/Acceptance не вынесены в общий шаблон | **`close`** (Wave A3) | Создаём `_TEMPLATE_ACCEPTANCE.md` (или встраиваем в `_TEMPLATE_PLAN.md` / `_TEMPLATE_START_PROMPT_*` — решается в Wave A3). |
| **G-8** | Naming-дрейф у `START_PROMPT_*` (8+ форматов) | **`close`** (методологически: Wave A3 закрепляет 8 канонических подвидов из §6.3 skeleton'а в `_TEMPLATE_START_PROMPT_*`. Retrofit — `defer` per D-6). | Forward-only; миграция существующих файлов не выполняется. |
| **G-9** | Стилистика prompt'ов: emoji vs no-emoji | **`close`** (Wave A3) | В шаблонах фиксируем: emoji **запрещены** во всех методологических артефактах (продление §0.3 bilingual policy + явное правило в `_TEMPLATE_*` headers). Существующие файлы — forward-only (D-6). |
| **G-10** | `SESSION*_HANDOFF*` vs `SESSION*_COMPLETE*` без правила | **`close`** (Wave A3) | В `_TEMPLATE_HANDOFF.md` — единый канон + правило: `HANDOFF` для передачи следующей сессии, `COMPLETE` для финального закрытия волны/feature. |
| **G-11** | CHANGELOG `## [Unreleased]` разросся (session-style) | `observe` | Зафиксировать «session-style allowed» нормативно в Wave A2 (`07-quality-and-ops.md` §CHANGELOG-конвенция). Не меняет существующий CHANGELOG. |
| **G-12** | Не все ADR ссылаются на BR/TR в §Контекст (cross-ref aудит) | `defer` | `FUTURE_FEATURES`: `adr-cross-ref-audit`. Аудит существующих 6 ADR — main worktree. |
| **G-13** | Не все contracts ссылаются на ADR | `defer` | `FUTURE_FEATURES`: `contracts-adr-cross-ref-audit`. Аудит существующих 6 контрактов — main worktree. |

**Сводка:** `close` — 5 gap'ов (G-2, G-5, G-7, G-8/G-9/G-10 пакетом, G-11 нормативно). `defer` — 7 gap'ов (G-1, G-3, G-4, G-6, G-12, G-13 + branching из D-4). Phase A не пытается закрыть всё; приоритет — методологические нормы в `docs/methodology/`, а не реорганизация существующего корпуса.

> **Расхождение с DoD §13.2 skeleton'а:** изначальный DoD требовал «все ≥ 11 gap'ов либо закрыты, либо явно перенесены». Резолвлено: defer-в-FUTURE считается «явно перенесено» — DoD выполнен. Closure 7 deferred gap'ов — задача main worktree.

---

## §3. Архитектура Phase A — пять волн

```mermaid
graph TD
  A1[Wave A1<br/>Plan + locked decisions]
  A2[Wave A2<br/>Per-layer normalization<br/>00..10 файлов]
  A3[Wave A3<br/>Canonical templates<br/>_TEMPLATE_*]
  A4[Wave A4<br/>Entry points<br/>+ ADR-0007 handoff]
  A5[Wave A5<br/>DoD audit<br/>+ skeleton lifecycle]

  A1 --> A2 --> A3 --> A4 --> A5
```

### §3.1. Wave A1 — Plan & decisions (текущая)

**Deliverable:**
- Этот файл (`PHASE_A_PLAN.md`).

**Acceptance:**
- [x] Пользователь согласовал D-1..D-7 (2026-05-03).
- [x] Пользователь согласовал disposition table §2 (G-1..G-13) — вариант A: as proposed (2026-05-03).
- [x] Pending decisions P-1, P-2 явно оставлены на Wave A5.

**Out of scope wave:** любые правки файлов кроме этого.

**Suggested commit message** (после согласования):
```
docs(methodology): scope Phase A — plan + locked decisions D-1..D-7
```

### §3.2. Wave A2 — Per-layer normalization

**Deliverable:** расщепление skeleton'а на 11 per-layer документов в `docs/methodology/`:

| Файл | Источник в skeleton'е | Назначение |
|---|---|---|
| `00-overview.md` | §0 + §1 (карта 7 слоёв) | Entry-point для корпуса; философия §0.2; 7-слойная диаграмма. |
| `01-product-business.md` | §2 | Layer 1 нормативно. |
| `02-tech-foundation.md` | §3 | Layer 2 нормативно. |
| `03-architecture.md` | §4 | Layer 3 нормативно (включая ADR/contracts конвенции). |
| `04-roadmap-and-strategy.md` | §5 | Layer 4 нормативно. |
| `05-process-unit.md` | §6 | Layer 5 нормативно (START_PROMPT, HANDOFF). |
| `06-quality-and-ops.md` | §7 | Layer 6 нормативно. |
| `07-agent-contracts.md` | §8 | Layer 7 нормативно (RACI). |
| `08-cross-cutting-policies.md` | §9 | Naming, IDs, lifecycle, deletion, SSoT, bilingual. |
| `09-evolution-and-versioning.md` | §10 | Эволюция стандарта, версионирование, changelog корпуса. |
| `10-boundaries-and-roadmap.md` | §11 + §13 + §14 | Что НЕ входит, roadmap (Phase 0/A/B), open questions (если останутся). |

**Структура каждого per-layer файла:** strict 7 атрибутов из §1 skeleton'а (цель / обязательные артефакты / опциональные / naming / cross-refs / эволюция / anti-patterns) + краткий header (`Status: Active`, `Source: STANDARD_SKELETON_v0.1.md §N`, `Owner: <role>`).

**Acceptance:**
- [ ] 11 файлов созданы в `docs/methodology/`.
- [ ] Каждый файл имеет минимум 1 cross-ref вверх / вниз / lateral (по §9.3 skeleton'а).
- [ ] `STANDARD_SKELETON_v0.1.md` помечен `Status: Superseded by docs/methodology/00-overview.md` (P-1 → resolved здесь, default — Superseded; альтернатива «keep as snapshot» — обсуждается в Wave A5).
- [ ] Bilingual policy D-1 соблюдена.
- [ ] Никаких правок файлов вне `docs/methodology/`.

**Suggested commit message:**
```
docs(methodology): split skeleton into per-layer documents 00..10
```

### §3.3. Wave A3 — Canonical templates

**Deliverable:** папка `docs/methodology/templates/` с шаблонами:

| Шаблон | Источник | Закрывает gap |
|---|---|---|
| `_TEMPLATE_ADR_v2.md` | §4.3 skeleton'а (7 секций) | G-5 |
| `_TEMPLATE_PLAN.md` | §5.5 skeleton'а | (нормирует существующую практику `docs/plans/`) |
| `_TEMPLATE_START_PROMPT_FIX.md` | §6.4 skeleton'а + образец [BUG011](../notes/START_PROMPT_FIX_BUG011_READ_CONTEXT_SESSION_H_2026-05-02.md) | G-8 (forward), G-9 |
| `_TEMPLATE_START_PROMPT_FEATURE.md` | §6.4 skeleton'а + образец [SPRINT_F5C](../notes/START_PROMPT_SPRINT_F5C.md) | G-8 (forward), G-9 |
| `_TEMPLATE_START_PROMPT_PLANNING.md` | §6.3 + образец [PLANNING_F5C](../notes/START_PROMPT_PLANNING_F5C.md) | G-8 (forward) |
| `_TEMPLATE_HANDOFF.md` | §6.6 skeleton'а | G-10 |
| `_TEMPLATE_RUNBOOK.md` | §7.4 + образец [`F5C_DEPLOY_AND_WATCH.md`](../runbooks/F5C_DEPLOY_AND_WATCH.md) | (нормирует) |
| `_TEMPLATE_DOC_SESSION.md` | §6.3 (DOC_SESSION подвид) | G-8 (forward) |
| `_TEMPLATE_ACCEPTANCE.md` (или встроить в PLAN/PROMPT — решить в Wave A3) | §6.5 skeleton'а | G-7 |

**Каждый шаблон:**
- Header `Status: Active`, `Source: STANDARD_SKELETON_v0.1.md §N`, `Applies to: ...`, `Forbidden: emoji (G-9)`.
- Body: placeholder'ы в формате `<...>` или `{{ ... }}` (выбрать один — решить в начале Wave A3, не смешивать).
- Cap: ≤ 150 строк на шаблон. Если больше — split.
- Cross-ref на link existing examples из `docs/notes/`, `docs/plans/`, `docs/runbooks/`.

**Шаблоны, которые НЕ создаём в Phase A** (link на существующие):
- `_TEMPLATE_OBSERVATION.md` — link на [`docs/quality/_TEMPLATE_OBSERVATION.md`](../quality/_TEMPLATE_OBSERVATION.md).
- `_TEMPLATE_INCIDENT.md` — link на [`docs/quality/_TEMPLATE_INCIDENT.md`](../quality/_TEMPLATE_INCIDENT.md).

**Acceptance:**
- [ ] 8–9 шаблонов в `docs/methodology/templates/` (точное число — после решения по `_TEMPLATE_ACCEPTANCE`).
- [ ] Каждый шаблон проходит self-test: «можно ли по нему составить 1 реальный артефакт типа X за 15 минут».
- [ ] G-5, G-7, G-8 (forward), G-9, G-10 закрыты.

**Suggested commit message:**
```
docs(methodology): canonical templates — ADR v2 / plan / prompts / handoff / runbook
```

### §3.4. Wave A4 — Entry points + ADR-0007 handoff

**Deliverable:**

1. `docs/methodology/README.md` — навигация по корпусу методологии (`00-overview.md` … `10-boundaries-and-roadmap.md`, `templates/`, `PHASE_A_PLAN.md`, `STANDARD_SKELETON_v0.1.md`).
2. `docs/README.md` — entry point всего `docs/`. Закрывает **G-2**. Структура: «как читать этот каталог», ссылки на `methodology/`, `quality/`, `adr/`, `contracts/`, `runbooks/`, `plans/`, `notes/` с однострочным описанием каждого.
3. `docs/methodology/HANDOFF_TO_MAIN_ADR_0007.md` — handoff-документ для Architecture-агента в main worktree. Содержит:
   - Контекст: что произошло в methodology worktree, почему ADR нужен.
   - Предлагаемое название: `0007-methodology-canonization`.
   - Status: `Proposed` (Architecture-агент превращает в `Accepted` после ревью).
   - 7-секционная структура (по `_TEMPLATE_ADR_v2.md` из Wave A3, link).
   - Контекст-секция со ссылками на predecessors (BR/TR n/a, источник — пользовательский запрос + skeleton §13.2).
   - Альтернативы: A) канонизировать; B) держать как `Draft` permanently; C) частично (только slой §6 process-unit).
   - Последствия (positive / negative / unchanged).
   - Условия пересмотра.
   - Ссылки.

**Acceptance:**
- [ ] `docs/README.md` создан, открывается без сломанных ссылок.
- [ ] `docs/methodology/README.md` отражает структуру созданную в Wave A2/A3.
- [ ] `HANDOFF_TO_MAIN_ADR_0007.md` готов для consumption Architecture-агентом.
- [ ] G-2 закрыт.
- [ ] Никаких правок `docs/notes/README.md` (D-5).

**Suggested commit message:**
```
docs(methodology): entry points (docs/README + methodology/README) + ADR-0007 handoff
```

### §3.5. Wave A5 — DoD audit + skeleton lifecycle

**Deliverable:**

1. **Аудит §12 disposition table** (§2 этого плана):
   - Для каждого `defer` — соответствующая запись добавляется в `FUTURE_FEATURES.md` (это правка в `docs/notes/`, нужно явное согласование пользователя — см. **R-2** ниже).
   - Альтернатива (если правка `docs/notes/FUTURE_FEATURES.md` не разрешена): создаётся `docs/methodology/PHASE_A_DEFERRED.md` со списком, и handoff'ом в main для последующего merge в FUTURE_FEATURES.
   - Resolve P-1 (судьба skeleton'а) и P-2 (нужен ли мета-файл).
2. **Lifecycle bump skeleton'а:**
   - При резолве P-1 = `Superseded`: `STANDARD_SKELETON_v0.1.md` получает в шапке `Status: Superseded by docs/methodology/00-overview.md (Phase A complete YYYY-MM-DD)`. Файл остаётся на месте (move-only deletion §9.5).
   - При P-1 = `keep as snapshot`: статус меняется на `Status: Snapshot of Phase 0 — see docs/methodology/00-overview.md for current corpus`.
3. **Phase A retrospective entry** в `docs/methodology/09-evolution-and-versioning.md` §changelog корпуса:
   - `v0.2 (Phase A complete) — split into per-layer + 8+ templates + entry points + ADR-0007 handoff`.
4. (Опционально, P-2 = yes) `docs/methodology/00-meta.md` — мета-описание корпуса (как читать, как редактировать).

**Acceptance:**
- [ ] Все 11 gap'ов из §12 имеют resolved disposition (close-в-Phase-A документально подтверждён или defer-запись существует).
- [ ] Phase A retrospective записана.
- [ ] P-1, P-2 резолвлены.
- [ ] Skeleton lifecycle обновлён.
- [ ] `HANDOFF_TO_MAIN_ADR_0007.md` явно ссылается на финальный список deliverables Phase A.

**Suggested commit message:**
```
docs(methodology): close Phase A — gap audit + skeleton supersedes + v0.2 changelog
```

---

## §4. Порядок работы

1. **Wave-by-wave**, последовательно. После каждой wave — пользовательское согласование («ок» / правки) перед следующей.
2. **Pre-flight каждой wave:**
   - `git status` clean.
   - Предыдущая wave merged / no pending diffs.
   - TodoWrite обновлён (текущая wave → `in_progress`).
3. **Cap по размеру коммитов:** один wave = один коммит (по предложенным `Suggested commit message`). Если wave получается > ~500 LOC diff — split на под-коммиты внутри wave.
4. **Commit policy:** **никаких автоматических коммитов**. Каждый — по явному запросу пользователя (см. AGENTS.md `Forbidden: git commit без явного запроса пользователя`).
5. **Bilingual + no-emoji** по D-1 + G-9.

---

## §5. DoD Phase A

- [ ] Wave A1: `PHASE_A_PLAN.md` согласован пользователем.
- [ ] Wave A2: 11 per-layer документов созданы; skeleton помечен Superseded или Snapshot.
- [ ] Wave A3: 8–9 шаблонов в `docs/methodology/templates/`.
- [ ] Wave A4: `docs/README.md` + `docs/methodology/README.md` + `HANDOFF_TO_MAIN_ADR_0007.md` созданы.
- [ ] Wave A5: все 11 gap'ов §12 имеют resolved disposition.
- [ ] D-1..D-7 не пересмотрены без явного D-N+1.
- [ ] Все файлы методологии — markdown, без emoji, bilingual согласно D-1.
- [ ] Никаких правок вне `docs/methodology/` и (по согласованию в Wave A5) `docs/notes/FUTURE_FEATURES.md`.
- [ ] Никаких ADR не создано в этом worktree (D-3 соблюдён).

---

## §6. Out of scope

| Что | Куда уходит |
|---|---|
| Создание `ADR-0007-methodology-canonization` | Main worktree, после consumption `HANDOFF_TO_MAIN_ADR_0007.md`. |
| Реорганизация `docs/notes/` (G-3, G-4) | `FUTURE_FEATURES`: `notes-folder-restructure`, `archive-stale-notes-readme`. |
| Merge двух roadmap-семейств (G-1) | `FUTURE_FEATURES`: `methodology-canonical-roadmap-merge`. Main worktree. |
| `$id`-версионирование контрактов (G-6) | `FUTURE_FEATURES`: `contracts-schema-versioning`. Требует кода. |
| Cross-ref аудит ADR/contracts (G-12, G-13) | `FUTURE_FEATURES`: `adr-cross-ref-audit`, `contracts-adr-cross-ref-audit`. |
| Retrofit старых ADR `0001..0006` под `_TEMPLATE_ADR_v2` | D-6 forward-only. |
| Retrofit старых `START_PROMPT_*` под новые шаблоны | D-6 forward-only. |
| Branching strategy | D-4 + `FUTURE_FEATURES`: `methodology-branching-strategy`. |
| Phase B (project-agnostic starter-kit) | После Phase A + опыт ≥ 1 другого проекта (§13.3 skeleton'а). |
| Изменения в `tg_parser/`, `tests/`, `CHANGELOG.md`, `BUG_LOG.md`, `docs/adr/`, `docs/contracts/` | AGENTS.md прямой запрет. |
| Изменения корневого `README.md` | D-5. |

---

## §7. Риски

| ID | Риск | Mitigation |
|---|---|---|
| **R-1** | Phase A раздувается за счёт «попутно почистим X». | Жёсткий cap по waves §3.1–§3.5. Любой новый scope — `defer` в §6 / `FUTURE_FEATURES`. |
| **R-2** | Wave A5 требует правки `docs/notes/FUTURE_FEATURES.md`, который под ограничением `docs/notes/` запрещён к правке (AGENTS.md). | **Resolved 2026-05-03 (user choice):** в Wave A5 создаём `docs/methodology/PHASE_A_DEFERRED.md` со списком deferred gap'ов; merge в `FUTURE_FEATURES.md` оформляется handoff'ом для main worktree (см. §3.5 Wave A5 deliverable 1, альтернативная ветка). |
| **R-3** | Per-layer документы дублируют skeleton (нарушение SSoT §9.6). | Skeleton помечается `Superseded` или `Snapshot` (P-1). Дублирование теряет статус «активного источника». |
| **R-4** | Шаблоны становятся бюрократическими. | Cap ≤ 150 LOC/template. Self-test: «реальный артефакт за 15 минут». См. Wave A3 acceptance. |
| **R-5** | `HANDOFF_TO_MAIN_ADR_0007.md` забывается / не consumed. | Tracked в DoD §5 + `FUTURE_FEATURES` запись `methodology-adr-0007-canonization-pending`. |
| **R-6** | `git rebase main` создаёт конфликты по новым methodology-файлам. | Methodology файлы создаются строго в `docs/methodology/` — этой папки на main нет (per AGENTS.md «`docs/methodology/` отсутствует на main»). Конфликтов по содержимому быть не должно; ожидаемые конфликты — только `.cursorignore` + `AGENTS.md` (per AGENTS.md, разрешать `--ours`). |
| **R-7** | Bilingual D-1 непоследовательно применяется (RU в EN-заголовке или vice versa). | Self-check на каждый файл при создании; в Wave A5 — финальный grep-аудит (`grep -E '^#+ [А-Я]' docs/methodology/*.md` должен быть пустым). |
| **R-8** | `_TEMPLATE_ADR_v2` рождает новый дрейф (как 0005 vs 0006). | Шаблон явно фиксирует 7 секций как нормативные; G-5 disposition закрывает разногласие. Architecture-агент в main применяет начиная с ADR-0007. |
| **R-9** | Пользователь меняет D-N в середине Wave A2/A3. | Правка D-N до старта следующей wave — допустима. После старта — оформляется новым D-(N+1) с явной отменой; затронутые файлы переписываются. |

---

## §8. Pre-flight (для агента, начинающего Wave A2)

- [ ] Wave A1 acceptance: пользовательское «ок» на D-1..D-7 + §2 disposition table.
- [ ] `git status` на ветке `methodology` clean.
- [ ] Read of [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §1–§11 в кэше.
- [ ] TodoWrite: `wave-a1` → `completed`, `wave-a2` → `in_progress`.

---

## §9. Связанные документы

- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) — каркас, источник §-ссылок.
- [`AGENTS.md`](../../AGENTS.md) — workspace-rules, forbidden actions.
- [`docs/notes/agents-roles.md`](../notes/agents-roles.md) — RACI базовых ролей (источник Layer 7).
- [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — операционный playbook (нормативно для Layer 6).

---

## §10. Resolution log Wave A1 (2026-05-03)

| # | Вопрос | Resolution |
|---|---|---|
| 1 | D-1..D-7 | Accepted as proposed. |
| 2 | §2 disposition table (G-1..G-13) | Accepted as proposed (вариант A): 5 `close` (G-2, G-5, G-7, G-8/G-9/G-10 пакетом, G-11), 7 `defer` (G-1, G-3, G-4, G-6, G-12, G-13, branching из D-4), `observe` нормирован в Wave A2. |
| 3 | Pacing | Wave-by-wave с явным согласованием перед каждой wave. |
| 4 | R-2 mitigation | `docs/methodology/PHASE_A_DEFERRED.md` + handoff в main worktree (правка `FUTURE_FEATURES.md` остаётся за пределами этого worktree). |

**Status файла:** `Draft` → `Active`.

**Next:** Wave A2 (расщепление skeleton'а на 11 per-layer документов). Внутренний pacing Wave A2: первый файл `00-overview.md` создаётся как образец стиля; остальные 10 — после явного подтверждения стиля пользователем (защита от массовой переделки, см. R-9).
