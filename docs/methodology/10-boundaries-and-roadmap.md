# Boundaries and Roadmap

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §11, §13, §14
> **Owner:** Methodology Lead
> **Applies to:** корпус `docs/methodology/` — определяет его границы и собственный roadmap
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Назначение

Зафиксировать, что стандарт явно **не покрывает**, и описать roadmap самого стандарта: Phase 0 (завершена), Phase A (текущая), Phase B (будущая). Этот файл — граница корпуса методологии.

---

## §2. Out of scope — что стандарт НЕ определяет

Стандарт описывает методологию работы с документацией и процессом. Он явно **не определяет**:

| Не входит | Где живёт |
|---|---|
| Code style, formatter rules | `pyproject.toml` (`ruff`), `pre-commit` hooks |
| CI pipeline configuration | `.github/workflows/`, `Dockerfile`, `docker-compose.yml` |
| Security policy (secret rotation, RBAC, audit) | TBD; не покрывается этим стандартом |
| Лицензия, contribution policy | `LICENSE`, (будущий) `CONTRIBUTING.md` |
| Runtime деплой-операции (kubectl, ssh, systemctl) | `docs/runbooks/` (это Layer 6) |
| Branching strategy (git-flow / trunk / GitHub flow) | Deferred: `FUTURE_FEATURES` → `methodology-branching-strategy` (D-4 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md)) |
| Backup / DR конкретика | `docs/runbooks/` + отдельный backup-runbook |
| Реорганизация `docs/notes/` (G-3, G-4) | `FUTURE_FEATURES` → `notes-folder-restructure`, `archive-stale-notes-readme` |
| Merge двух roadmap-семейств (G-1) | `FUTURE_FEATURES` → `methodology-canonical-roadmap-merge` |
| `$id`-версионирование контрактов (G-6) | `FUTURE_FEATURES` → `contracts-schema-versioning` |
| Cross-ref аудит ADR/contracts (G-12, G-13) | `FUTURE_FEATURES` → `adr-cross-ref-audit`, `contracts-adr-cross-ref-audit` |
| Retrofit старых ADR `0001..0006` под новый шаблон | Forward-only (D-6 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md)) |
| Создание ADR в methodology worktree | AGENTS.md forbidden; ADR-0007 — через handoff в main worktree (D-3) |

---

## §3. Standard roadmap

### Phase 0 — Skeleton (completed 2026-05-03)

**Deliverable:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md).

**Scope:** 15 секций, 7 слоёв, cross-cutting policies, gap-list (≥11 gap'ов), 3-фазовая roadmap.

**Out of scope Phase 0:** templates, новый `docs/README.md`, ADR-шаблон v2, переименования, закрытие split'ов.

**Status:** `Closed`. Skeleton получит статус `Superseded by 00-overview.md` или `Snapshot of Phase 0` — решается в Wave A5 (P-1).

---

### Phase A — Internal formalization (текущая, 2026-05-03…)

**Deliverable:** полный методологический корпус в `docs/methodology/`.

**Волны:**

| Волна | Содержание | Статус |
|---|---|---|
| A1 | `PHASE_A_PLAN.md` + locked decisions D-1..D-7 + disposition G-1..G-13 | Closed 2026-05-03 |
| A2 | 11 per-layer документов `00-overview.md` … `10-boundaries-and-roadmap.md` | In progress |
| A3 | 8–9 канонических шаблонов в `docs/methodology/templates/` | Pending |
| A4 | `docs/README.md` + `docs/methodology/README.md` + `HANDOFF_TO_MAIN_ADR_0007.md` | Pending |
| A5 | DoD audit + gap disposition + skeleton lifecycle + Phase A retrospective | Pending |

**DoD Phase A** (из [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §5):
- [ ] 11 per-layer документов созданы.
- [ ] 8–9 шаблонов в `templates/`.
- [ ] `docs/README.md` + `docs/methodology/README.md` созданы.
- [ ] Все 11 gap'ов из §12 skeleton'а имеют resolved disposition.
- [ ] Skeleton lifecycle обновлён (P-1 резолвирован).
- [ ] ADR-0007 handoff готов для main worktree.

---

### Phase B — Portable starter-kit (future)

**Deliverable:** отдельный репозиторий (или GitHub template repo) `PROJECT_METHOD-starter-kit`.

**Scope:**
- Skeleton `docs/methodology/` без TG_parser-specific ссылок.
- `_TEMPLATE_*` в обобщённом виде (placeholder'ы вместо конкретных feature-имён).
- `examples/` — пример заполнения шаблонов на абстрактном проекте.
- `README.md` — как запустить новый проект на этом стандарте за < 1 час.

**Trigger старта:** Phase A закрыта + опыт применения на ≥ 1 другом проекте (чтобы не выпиливать tg_parser-специфику гипотетически).

**DoD Phase B:** новый проект может склонировать template и за один день получить рабочий `docs/`-каркас.

---

## §4. Deferred items (Phase A → FUTURE_FEATURES)

Список gap'ов и решений, явно deferred из Phase A (будет перенесён в `docs/notes/FUTURE_FEATURES.md` в Wave A5 через handoff):

| Item | Gap/Decision | Описание |
|---|---|---|
| `methodology-canonical-roadmap-merge` | G-1 | Слияние DEVELOPMENT_ROADMAP* и ROADMAP_V3* в один канонический roadmap |
| `archive-stale-notes-readme` | G-3 | Архивирование `docs/notes/README.md` (помечен STALE) |
| `notes-folder-restructure` | G-4 | Реструктуризация `docs/notes/` по категориям |
| `contracts-schema-versioning` | G-6 | `$id`-версионирование JSON Schema контрактов |
| `adr-cross-ref-audit` | G-12 | Аудит cross-ref в ADR 0001..0006 |
| `contracts-adr-cross-ref-audit` | G-13 | Аудит cross-ref в contracts |
| `methodology-branching-strategy` | D-4 | Фиксация branching strategy как ADR |
| `methodology-adr-0007-canonization-pending` | D-3 | Отслеживание создания ADR-0007 в main worktree |

---

## §5. Open questions (resolved in Wave A5)

Pending questions, намеренно отложенные до Wave A5 ретроспективы:

| ID | Вопрос |
|---|---|
| P-1 | Судьба `STANDARD_SKELETON_v0.1.md` — `Superseded by 00-overview.md` или `Snapshot of Phase 0`? |
| P-2 | Нужен ли `docs/methodology/00-meta.md` или `README.md` достаточно? |

---

## §6. Cross-references

**Up:** — (этот файл описывает границы и roadmap самого корпуса).

**Down:** — (этот файл не управляет другими слоями; только документирует границы).

**Lateral:**
- [`00-overview.md`](00-overview.md) §7 — lifecycle корпуса.
- [`09-evolution-and-versioning.md`](09-evolution-and-versioning.md) §3 — версионирование.
- [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2, §3, §5, §6 — детали Phase A, gap dispositions, DoD, out of scope.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — cross-cutting policies.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §11, §13, §14 — исходный каркас этого файла.
