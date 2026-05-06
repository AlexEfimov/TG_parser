# Handoff to Main Worktree — ADR-0007 Methodology Canonization

> **Status:** `Active` (handoff document; not the ADR itself)
> **Source:** [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §3.4 Wave A4, decision D-3
> **Owner of this file:** Methodology Lead (TG_parser-methodology worktree)
> **Target reader:** Architecture-агент в main worktree (`/Users/alexanderefimov/TG_parser`)
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A4)

---

## §1. Purpose of this handoff

Этот worktree (`TG_parser-methodology`, branch `methodology`) разработал методологический корпус `docs/methodology/` в Phase 0 и Phase A. По AGENTS.md этого worktree **создание ADR запрещено**: ADR — архитектурный артефакт, его утверждение принадлежит main worktree (D-3 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1).

**Этот файл — техническое задание Architecture-агенту** в main worktree на создание `ADR-0007-methodology-canonization`. Файл содержит весь контекст, нужный для написания и утверждения ADR без обращения к methodology worktree.

---

## §2. Context — что произошло в methodology worktree

### §2.1. Хронология

| Дата | Событие |
|---|---|
| 2026-05-03 | Phase 0: создан [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) (15 секций, 7 слоёв, 11+ gap'ов) |
| 2026-05-03 | Phase A Wave A1: согласован [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) с D-1..D-7 и G-1..G-13 disposition |
| 2026-05-06 | Wave A2: skeleton расщеплён на 11 per-layer документов (`00-overview.md` … `10-boundaries-and-roadmap.md`) |
| 2026-05-06 | Wave A3: создано 9 канонических шаблонов в [`templates/`](templates/) |
| 2026-05-06 | Wave A4: создан этот handoff + [`docs/README.md`](../README.md) + [`README.md`](README.md) |
| 2026-05-06 | Wave A5 close: [`PHASE_A_DEFERRED.md`](PHASE_A_DEFERRED.md), skeleton lifecycle bump (P-1 = Snapshot), README expanded (P-2 = NO), retrospective entry. Phase A complete, corpus `v0.2` |

### §2.1.bis. Финальный список Phase A deliverables

(для cross-ref из ADR-0007 References)

| Категория | Файлы |
|---|---|
| Plan | [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) |
| Per-layer corpus | `00-overview.md` … `10-boundaries-and-roadmap.md` (11 файлов) |
| Templates | [`templates/`](templates/) (`_TEMPLATE_ADR_v2.md`, `_TEMPLATE_PLAN.md`, 4× `_TEMPLATE_START_PROMPT_*.md`, `_TEMPLATE_HANDOFF.md`, `_TEMPLATE_RUNBOOK.md`, `_TEMPLATE_ACCEPTANCE.md` + `templates/README.md`) |
| Entry points | [`README.md`](README.md), [`../README.md`](../README.md) |
| Handoffs | [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md), [`PHASE_A_DEFERRED.md`](PHASE_A_DEFERRED.md) |
| Snapshot | [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) (`Snapshot of Phase 0`) |
| Closed gaps | G-2, G-5, G-7, G-8 (forward), G-9 (forward), G-10 (6 of 13) |
| Deferred gaps | G-1, G-3, G-4, G-6, G-12, G-13 + D-4 (см. PHASE_A_DEFERRED) |
| Decisions made | D-1 bilingual, D-2 gap-list observation-only, D-3 ADR-0007 in main, D-4 branching deferred, D-5 docs/README created, D-6 forward-only, D-7 markdown only |
| Decisions resolved Wave A5 | P-1 = Snapshot, P-2 = NO |

### §2.2. Что есть на момент handoff'а

В `docs/methodology/` (на ветке `methodology`):

```
docs/methodology/
├── 00-overview.md
├── 01-product-business.md
├── 02-tech-foundation.md
├── 03-architecture.md
├── 04-roadmap-and-strategy.md
├── 05-process-unit.md
├── 06-quality-and-ops.md
├── 07-agent-contracts.md
├── 08-cross-cutting-policies.md
├── 09-evolution-and-versioning.md
├── 10-boundaries-and-roadmap.md
├── README.md
├── STANDARD_SKELETON_v0.1.md         (Status: Snapshot of Phase 0; P-1 resolved Wave A5)
├── PHASE_A_PLAN.md
├── HANDOFF_TO_MAIN_ADR_0007.md       (этот файл)
├── PHASE_A_DEFERRED.md               (DEF-1..DEF-8; Wave A5 deliverable)
└── templates/
    ├── README.md
    ├── _TEMPLATE_ADR_v2.md
    ├── _TEMPLATE_PLAN.md
    ├── _TEMPLATE_START_PROMPT_FIX.md
    ├── _TEMPLATE_START_PROMPT_FEATURE.md
    ├── _TEMPLATE_START_PROMPT_PLANNING.md
    ├── _TEMPLATE_DOC_SESSION.md
    ├── _TEMPLATE_HANDOFF.md
    ├── _TEMPLATE_RUNBOOK.md
    └── _TEMPLATE_ACCEPTANCE.md
```

Также в этой волне создан `docs/README.md` — entry point всего `docs/`, закрывает gap G-2 (D-5 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1).

### §2.3. Зачем нужен ADR-0007

До этого момента методология **существует**, но не **легитимна** на уровне architecture decisions:

- В `docs/adr/0001..0006` нет архитектурного решения «методология в `docs/methodology/` — нормативна для всех ролей».
- Без такого ADR `docs/methodology/` остаётся «инициативой одного worktree», что создаёт риск dilution: roles могут игнорировать корпус, ссылаясь на отсутствие легитимного решения.
- В частности, без ADR непонятно: forward-only D-6 (старые ADR/prompts не переписываются) — это локальное решение Phase A или architectural commitment проекта в целом.

ADR-0007 фиксирует: **методология в `docs/methodology/` нормативна; шаблоны применяются ко всем новым артефактам; legacy-документы — forward-only**.

---

## §3. Proposed ADR — drafted content for Architecture agent

Используй [`templates/_TEMPLATE_ADR_v2.md`](templates/_TEMPLATE_ADR_v2.md) как шаблон. Ниже — заполнение по секциям; финальный текст пишет и утверждает Architecture-агент в main worktree.

### Filename

`docs/adr/0007-methodology-canonization.md`

### Status

`Proposed` → ревью Architecture-агента → `Accepted (<YYYY-MM-DD>)`.

### Context (ready to copy)

> Phase 0 (2026-05-03) и Phase A (2026-05-03 … <дата завершения>) разработали методологический корпус в `docs/methodology/`: 11 per-layer документов, 9 шаблонов, cross-cutting policies. Корпус расширяет и нормирует существующую де-факто практику документирования проекта TG_parser. До этого ADR корпус существует на ветке `methodology` без архитектурного утверждения; форма его обязательности для других ролей (Implementation, QA/Ops) формально не определена.
>
> Триггер ADR — закрытие Phase A: deliverable Phase A считается консумированным только после явного архитектурного решения о статусе корпуса.

Источники:
- BR: n/a (методология — мета-уровень над BR).
- TR: n/a.
- Predecessor ADR: [`adr/0006-karpathy-like-living-kb-principles.md`](../adr/0006-karpathy-like-living-kb-principles.md) — близкий по духу мета-ADR.
- Roadmap node: [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §3 (5 волн Phase A).

### Decision (ready to copy — финализировать с учётом Q-3 в §5)

> Принимаем методологический корпус `docs/methodology/` (версия `v0.2` по умолчанию; см. Q-3 в §5) как **нормативный источник** для всего проекта TG_parser. Все артефакты, создаваемые после `Accepted`-даты этого ADR, обязаны соответствовать корпусу: per-layer ограничениям (RACI из [`07-agent-contracts.md`](07-agent-contracts.md)), naming-конвенциям ([`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §naming), шаблонам из [`docs/methodology/templates/`](templates/). Существующие артефакты не переписываются — D-6 forward-only.

### Alternatives (ready to copy)

**A. Канонизировать (выбранный).** Полный корпус становится нормативным; шаблоны применяются ко всем новым артефактам.

- Pros: устраняется dilution; явная легитимация работы Phase A; снимается риск agent drift между ролями.
- Cons: rigidity — изменения корпуса требуют согласованного процесса; начальная нагрузка на роли при первом применении шаблонов.

**B. Держать как `Draft`/observation permanently.** Корпус — рекомендация, не норма.

- Pros: zero rigidity.
- Cons: смысл Phase A теряется; gap'ы G-5..G-10, формально закрытые шаблонами, остаются открытыми де-факто.

**C. Частичная канонизация.** Канонизировать только Layer 5 (process-unit) и Layer 7 (agent contracts); остальные слои — рекомендация.

- Pros: фокус на самой сильной части корпуса (RACI + START_PROMPT).
- Cons: half-measure; gap G-5 (ADR template) не закрывается, что нарушает self-consistency корпуса.

### Consequences (ready to copy)

**Positive:**
- Корпус `docs/methodology/` становится точкой обращения при любом вопросе «как пишем документацию».
- Шаблоны автоматически закрывают G-5, G-7, G-8 (forward), G-9, G-10.
- Architecture-агент в main worktree получает легитимное основание ссылаться на `08-cross-cutting-policies.md` при ревью PR.
- Phase B (project-agnostic starter-kit) получает версионированную базу `v0.2` для экстракции.

**Negative / accepted debt:**
- Forward-only (D-6): legacy-артефакты `0001..0006` ADR и старые `START_PROMPT_*` остаются в прежнем формате — рассогласованность стилей сохраняется.
- Gap'ы G-1, G-3, G-4, G-6, G-12, G-13 не закрыты этим ADR — переносятся в `FUTURE_FEATURES.md` как deferred items (полный список с handoff-инструкциями — [`PHASE_A_DEFERRED.md`](PHASE_A_DEFERRED.md) DEF-1..DEF-7).
- Branching strategy (D-4) — out of scope: фиксируется отдельным будущим ADR.

**Unchanged:**
- `docs/adr/0001..0006` остаются в текущем формате (5- или 7-секционные).
- `docs/notes/` структура — не реорганизуется (G-4 deferred).
- Code style, CI, security policy — не покрываются методологией ([`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md) §2).

### Review conditions (ready to copy)

Триггеры для пересмотра ADR-0007 новым ADR:

- Phase B (portable starter-kit) — экстракция методологии в отдельный repo; может потребовать `Superseded by ADR-NNNN` с пересмотром granularity.
- ≥ 3 нарушения forward-only обнаружены в новых артефактах за один квартал — сигнал, что D-6 непрактичен.
- Появление новой роли, не покрытой [`07-agent-contracts.md`](07-agent-contracts.md) §2.
- Существенный rework корпуса (`v1.0` → `v2.0` per [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) §3).

### References (ready to copy)

- BR: n/a.
- TR: n/a.
- Predecessor: [`adr/0006-karpathy-like-living-kb-principles.md`](../adr/0006-karpathy-like-living-kb-principles.md).
- Methodology corpus: [`docs/methodology/00-overview.md`](00-overview.md) (entry point).
- Phase A artifacts: [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md), [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md), [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md) (этот файл).
- Templates: [`docs/methodology/templates/README.md`](templates/README.md).
- Workspace: [`AGENTS.md`](../../AGENTS.md) (forbidden actions для methodology worktree).

---

## §4. Architecture agent — action checklist

После consumption этого handoff'а Architecture-агент в main worktree:

- [ ] Switches to `main` branch в `/Users/alexanderefimov/TG_parser`.
- [ ] Делает `git pull` чтобы убедиться, что main свежий.
- [ ] Создаёт `docs/adr/0007-methodology-canonization.md` — копия [`templates/_TEMPLATE_ADR_v2.md`](templates/_TEMPLATE_ADR_v2.md), заполненная по §3 этого handoff'а.
- [ ] Status → `Proposed`; ревью с пользователем; Status → `Accepted (<дата>)`.
- [ ] Коммит: `docs(adr): add ADR-0007 methodology canonization`.
- [ ] Обновляет [`CHANGELOG.md`](../../CHANGELOG.md) `## [Unreleased]` записью со ссылкой на ADR-0007.
- [ ] Обновляет [`docs/architecture.md`](../architecture.md) cross-reference на `ADR-0007` (если применимо).
- [ ] После merge methodology → main, проверяет что [`docs/methodology/00-overview.md`](00-overview.md) ссылается на ADR-0007 (cross-ref backward).
- [ ] Заменяет в `docs/methodology/HANDOFF_TO_MAIN_ADR_0007.md` (этот файл) `Status: Active` → `Status: Consumed (<дата>)` с pointer'ом на созданный ADR.

---

## §5. Open questions для Architecture agent

Решения, которые этот handoff намеренно **не принимает** (оставляет Architecture-агенту):

- **Q-1.** Включать ли `templates/` под нормирование ADR-0007 явно или это implicit (через ссылку на `08-cross-cutting-policies.md`)? Рекомендация: explicit перечисление в Decision-секции для grep-friendliness.
- **Q-2.** Связать ли ADR-0007 с конкретным `BR-N` или явно пометить «no business origin» (мета-ADR, как 0006)? Рекомендация: no business origin + явный comment в Context.
- **Q-3.** Версия корпуса в Decision: `v0.2` (итог Phase A) или `v1.0` (символ канонизации)? Рекомендация: `v0.2` — bump до `v1.0` через отдельный milestone после Phase B.

---

## §6. Cross-references

**Up:** [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §3.4, D-3.

**Down:** будущий `docs/adr/0007-methodology-canonization.md` (создаётся в main worktree).

**Lateral:**
- [`README.md`](README.md) §4 — Phase A artifacts.
- [`10-boundaries-and-roadmap.md`](10-boundaries-and-roadmap.md) §3 Phase A.
- [`templates/_TEMPLATE_ADR_v2.md`](templates/_TEMPLATE_ADR_v2.md) — шаблон для нового ADR.
- [`../../AGENTS.md`](../../AGENTS.md) — forbidden actions methodology worktree (запрет на ADR-creation).
