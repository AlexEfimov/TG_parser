# Evolution and Versioning

> **Status:** `Active`
> **Version:** `v0.2` (Phase A complete 2026-05-06)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §10
> **Owner:** Methodology Lead
> **Applies to:** корпус `docs/methodology/` целиком
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Назначение

Описать, как сам стандарт меняется: когда добавлять новые правила, как версионировать корпус, кто принимает решения об изменениях и как они фиксируются. Этот файл — SSoT для meta-вопроса «как редактировать `docs/methodology/`».

---

## §2. When to add a chapter or rule

(Зеркалит §11 [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md))

Новая глава или правило добавляется только при выполнении одного из условий:

1. **Конкретный сбой текущей версии** стандарта — не гипотетический, а реальный задокументированный случай.
2. **Новая категория артефактов**, которой раньше не было (например, появление API contracts потребовало §4 Layer 3).
3. **Reconciling двух противоречащих практик** — как DEVELOPMENT_ROADMAP vs ROADMAP_V3 split (gap G-1).

**Не добавляем главу** «на всякий случай», «потому что красиво» или «потому что так принято в IEEE». Низкий friction > идеальная классификация.

---

## §3. Corpus versioning

| Версия | Смысл |
|---|---|
| `v0.1` | Phase 0 — `STANDARD_SKELETON_v0.1.md` (Draft, до Phase A). |
| `v0.2` | Phase A — расщепление на per-layer docs + шаблоны + закрытие выбранных gap'ов. |
| `v0.N` | Итерации Phase A/B: добавление шаблонов, нормализация. |
| `v1.0` | Стандарт фиксируется как `Active`; Phase A завершена, DoD выполнен. |
| `v2.0+` | После Phase B (project-agnostic экстракция) или существенного rework. |

Bump версии происходит при **существенном переструктурировании** корпуса. Мелкие правки (typo, cross-ref) — не повод для bump'а.

---

## §4. Who changes the corpus

- **Methodology Lead** — единственная роль, имеющая право вносить изменения в `docs/methodology/`.
- Другие роли **не трогают** корпус методологии без явного запроса пользователя (AGENTS.md forbidden actions).
- **Commit policy:** `docs(methodology): …` или `chore(methodology): …` — только по явному запросу пользователя.

---

## §5. Change process

1. Выявление потребности (сбой / новый артефакт / противоречие).
2. Обсуждение с пользователем: оформление как `D-N` locked decision (если выбор не очевиден) или как `defer` в `FUTURE_FEATURES`.
3. Изменение одного или нескольких файлов корпуса.
4. Обновление этого файла (§6 changelog корпуса).
5. Commit по явному запросу пользователя с сообщением `docs(methodology): …`.

---

## §6. Corpus changelog

(Внутренний changelog корпуса методологии. Не путать с проектным [`CHANGELOG.md`](../../CHANGELOG.md).)

| Версия | Дата | Изменение |
|---|---|---|
| v0.1 | 2026-05-03 | Initial skeleton. 7 слоёв, cross-cutting policies, gap-list, 3-фазовая roadmap. [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md). |
| v0.2-draft | 2026-05-03 | Phase A start. Wave A1: `PHASE_A_PLAN.md` + decisions D-1..D-7 + disposition G-1..G-13. |
| v0.2-draft | 2026-05-06 | Wave A2: расщепление skeleton на 11 per-layer документов (`00-overview.md` … `10-boundaries-and-roadmap.md`). |
| v0.2-draft | 2026-05-06 | Wave A3: 9 канонических шаблонов в [`templates/`](templates/) (ADR v2, plan, 4× START_PROMPT, HANDOFF, runbook, acceptance). Закрывает G-5, G-7, G-8 (forward), G-9, G-10. |
| v0.2-draft | 2026-05-06 | Wave A4: entry points ([`docs/README.md`](../README.md) + [`README.md`](README.md)) + [`HANDOFF_TO_MAIN_ADR_0007.md`](HANDOFF_TO_MAIN_ADR_0007.md). Закрывает G-2. |
| **v0.2** | **2026-05-06** | **Phase A complete (Wave A5):** P-1 = Snapshot (skeleton сохранён как Phase 0 snapshot), P-2 = NO ([`README.md`](README.md) расширен мета-секциями вместо отдельного `00-meta.md`). [`PHASE_A_DEFERRED.md`](PHASE_A_DEFERRED.md) фиксирует 7 deferred gap'ов + 1 tracking ADR-0007 для consumption main worktree. Skeleton lifecycle bumped: `Draft` → `Snapshot of Phase 0`. |

---

## §7. Pending decisions log (P-N)

| ID | Вопрос | Статус |
|---|---|---|
| P-1 | Судьба `STANDARD_SKELETON_v0.1.md` после Phase A — `Superseded by 00-overview.md` или `Snapshot of Phase 0`? | **Resolved 2026-05-06 (Wave A5):** `Snapshot of Phase 0`. Skeleton содержит уникальные данные §0.4, §0.5, §15, не вошедшие в `00-overview.md`; remains readable as historical document. |
| P-2 | Нужен ли `docs/methodology/00-meta.md` (мета-описание корпуса) или `README.md` достаточно? | **Resolved 2026-05-06 (Wave A5):** NO. [`README.md`](README.md) расширен мета-секциями (§1 Что это, §2 Philosophy, §6 Versioning and lifecycle, §9 How to reference, §10 Status of corpus) — отдельный `00-meta.md` создаст дублирование. |

---

## §8. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Добавление правила «на всякий случай» | Требуется конкретный кейс сбоя. §2. |
| Bump версии за typo-fix | Bump только при структурном изменении. §3. |
| Изменение корпуса без записи в §6 changelog | Каждое изменение — строка в changelog. |
| Правка `docs/methodology/` не-Methodology Lead'ом без согласования | AGENTS.md forbidden actions. |

---

## §9. Cross-references

**Up:** — (мета-уровень корпуса).

**Down:** все файлы корпуса ссылаются сюда для changelog-записей при изменениях.

**Lateral:**
- [`00-overview.md`](00-overview.md) §7 — lifecycle summary.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §lifecycle — lifecycle policy документов.
- [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §3 — волны Phase A, источник v0.2-draft записей.
- [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) §11 — принцип «living standard».
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §10 — исходный каркас этого файла.
