# Layer 5 — Process Unit

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §6
> **Owner:** все роли (пишут свои START_PROMPT'ы); шаблон — Methodology Lead
> **Applies to:** `docs/notes/START_PROMPT_*`, `SESSION*_HANDOFF*`, `SESSION*_COMPLETE*`
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Описать **единицу работы** — атомарную итерацию, в которой принимаются изменения. Каждая единица — контракт между исполнителем (человеком или AI-агентом) и проектом: на входе — prompt, на выходе — код / документы / CHANGELOG-запись.

Триплет процесса:

```
START_PROMPT_*.md   →   код / тесты / документы   →   COMPLETE / HANDOFF / CHANGELOG
     (input)                  (execution)                       (output)
```

Каждое звено обязательно. Сессия без `START_PROMPT_*` не учитывается как процессная единица (исключение: hotfix < 30 минут с прямой ссылкой на `BUG-NNN`).

---

## §2. Required artifacts

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| `START_PROMPT_*.md` | Контракт на вход: mission, roadmap placement, plan | [`docs/notes/START_PROMPT_*`](../notes/) |
| `SESSION*_HANDOFF*` или `SESSION*_COMPLETE*` | Контракт на выход: что сделано, что осталось | [`docs/notes/`](../notes/) |

---

## §3. Optional artifacts

- Plan-документ (`docs/plans/`) — для крупных sprint'ов, дополняет START_PROMPT.
- Appendix-файлы, прикреплённые к START_PROMPT (трейсы, log-блоки, code-снипеты).

---

## §4. START_PROMPT subtypes

Нормативная классификация восьми подвидов (закрывает G-8 из [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2; применяется **forward-only** — D-6):

| Подвид | Naming pattern | Назначение | Пример |
|---|---|---|---|
| Feature session | `SESSION_N[_TOPIC].md` | Плановая фичевая сессия с порядковым номером | [`START_PROMPT_SESSION23_LOGGING_GPT5.md`](../notes/START_PROMPT_SESSION23_LOGGING_GPT5.md) |
| Fix session | `FIX_BUG_NNN[_BUG_NNN…]_SESSION_<L>_YYYY-MM-DD.md` | Закрытие бага с привязкой к BUG_LOG | [`START_PROMPT_FIX_BUG011_READ_CONTEXT_SESSION_H_2026-05-02.md`](../notes/START_PROMPT_FIX_BUG011_READ_CONTEXT_SESSION_H_2026-05-02.md) |
| Sprint | `SPRINT_<TRACK><N>_<TOPIC>.md` | Sprint в рамках roadmap-волны | [`START_PROMPT_SPRINT_F5C.md`](../notes/START_PROMPT_SPRINT_F5C.md) |
| Planning | `PLANNING_<TOPIC>.md` | Design-only, без кода | [`START_PROMPT_PLANNING_F5C.md`](../notes/START_PROMPT_PLANNING_F5C.md) |
| Hotfix | `HOTFIX_BUG_NNN_<MITIGATION_TYPE>.md` | Экстренное mitigation | [`START_PROMPT_HOTFIX_BUG002_MITIGATIONS_2026-04-27.md`](../notes/START_PROMPT_HOTFIX_BUG002_MITIGATIONS_2026-04-27.md) |
| Doc session | `DOC_SESSION_NN_<TOPIC>.md` | Documentation-only | [`START_PROMPT_DOC_SESSION_01_USER_DOCS.md`](../notes/START_PROMPT_DOC_SESSION_01_USER_DOCS.md) |
| Review | `REVIEW_<TOPIC>.md` | Аудит/ретроспектива | [`START_PROMPT_REVIEW_MERGE.md`](../notes/START_PROMPT_REVIEW_MERGE.md) |
| Followup | `FOLLOWUP_<TOPIC>.md` | Хвосты предыдущей сессии | [`START_PROMPT_FOLLOWUP_OPEN_GH_ISSUES_2026-04-27.md`](../notes/START_PROMPT_FOLLOWUP_OPEN_GH_ISSUES_2026-04-27.md) |

Полный шаблон каждого подвида — [`templates/`](templates/) (создаётся в Wave A3).

---

## §5. Required blocks inside START_PROMPT

Унаследованы из зрелых fix-prompt'ов ([BUG011](../notes/START_PROMPT_FIX_BUG011_READ_CONTEXT_SESSION_H_2026-05-02.md), [BUG009](../notes/START_PROMPT_FIX_BUG009_EXECUTE_TOOL_GUARD_SESSION_G_2026-05-01.md)):

1. **Mission** — цель в одно-два предложения.
2. **§0 Roadmap placement** — где этот prompt стоит в roadmap (ссылка).
3. **Pre-flight / Gate-1** — observable verification: PromQL, log grep, commit SHA.
4. **Locked decisions** — список `D-N` решений, не обсуждаемых в этой сессии.
5. **Reproduction context** (для fix-prompt'ов) — трейс, log-блоки.
6. **Implementation plan** — нумерованные шаги с file-якорями.
7. **Testing / Verification gates** — local → CI → prod, с критериями.
8. **PR / commit plan** — branch name, ожидаемая структура коммитов.
9. **Risks** — `R-1..R-N` с mitigation.
10. **Acceptance criteria** — bullet-list, каждый пункт — observable.
11. **Stop-the-world** (для fix-prompt'ов) — условия немедленной остановки.
12. **Appendices** — file-line ranges, внешние ссылки.

Не все блоки обязательны для всех подвидов. `PLANNING_*` — нет блоков 7/8; добавлены `Open design questions` и `Hard DoD for planning`. `DOC_SESSION_*` — нет блоков 5/9.

---

## §6. Acceptance / DoD block (переиспользуемый)

Нормативный минимум для блока `Acceptance` в любом START_PROMPT (закрывает G-7):

```
## Acceptance / DoD

- [ ] Все TR/BR из §1 prompt'а observable как пройденные (со ссылками).
- [ ] Все Risks (R-1..R-N) либо закрыты, либо явно перенесены в BUG_LOG / FUTURE_FEATURES.
- [ ] Tests: <list test files / count delta>.
- [ ] Lint/format clean: `ruff check` + `ruff format --check`.
- [ ] Documentation deltas: <list>.
- [ ] CHANGELOG entry: <link>.
- [ ] BUG_LOG update (if applicable): <BUG-NNN status transition>.
- [ ] Cross-references updated: <list of docs that link to this work>.
- [ ] (Для fix-sessions) Reproduction trace из §5 не воспроизводится после фикса.
- [ ] (Для deploy-touching sessions) Runbook и post-watch report подготовлены.
```

Полный шаблон — [`templates/_TEMPLATE_ACCEPTANCE.md`](templates/_TEMPLATE_ACCEPTANCE.md) (создаётся в Wave A3).

---

## §7. HANDOFF / COMPLETE structure

Правило именования (закрывает G-10): `HANDOFF` — для передачи следующей сессии; `COMPLETE` — для финального закрытия волны или feature.

Нормативная структура (источник: [`SESSION19_PHASE3C_COMPLETE.md`](../notes/SESSION19_PHASE3C_COMPLETE.md), [`F4_SESSION3_HANDOFF.md`](../notes/F4_SESSION3_HANDOFF.md)):

```
## Done           (по фазам, с метриками: LOC / tests / coverage)
## Open issues    (что осталось — кандидаты в BUG_LOG / FUTURE_FEATURES)
## Next steps     (что должна делать следующая сессия)
## Acceptance     (чек-лист из §6)
## Cross-refs     (ссылки на CHANGELOG, BUG_LOG, ADR, runbook)
```

Полный шаблон — [`templates/_TEMPLATE_HANDOFF.md`](templates/_TEMPLATE_HANDOFF.md) (создаётся в Wave A3).

---

## §8. Naming convention

- Все `START_PROMPT_*.md` — в `docs/notes/`.
- Паттерны по подвидам — см. §4 (forward-only с ADR-0007-эпохи).
- Старые prompt'ы не переименовываются (D-6 [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §1).

---

## §9. Cross-reference contract

- **Up:** START_PROMPT обязан ссылаться на узел в roadmap (Layer 4).
- **Down:** HANDOFF/COMPLETE обязан ссылаться на CHANGELOG-entry и (при наличии) обновлённый BUG_LOG (Layer 6).
- **Lateral:** START_PROMPT ↔ plan-документ (если есть) ↔ ADR (если решения принимаются в сессии) ↔ runbook (если затрагивается деплой).

---

## §10. Evolution rules

- **Trigger новой структурной секции:** реальный сбой текущей структуры (как Pre-flight/Gate-1 появился после BUG009/BUG011).
- **Кто меняет:** все роли пишут свои START_PROMPT'ы; шаблон обновляется только на ретроспективе с явным согласованием.

---

## §11. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| START_PROMPT без §0 roadmap placement | Добавить ссылку на roadmap-узел. Иначе сессия — orphan. |
| Acceptance без observable proof | Каждый bullet — с наблюдаемым артефактом (test name, commit SHA, log grep). |
| Две разноприродные задачи в одном prompt'е (fix + feature) | Разделить на 2 prompt'а. Иначе HANDOFF не строится. |
| HANDOFF без обновления BUG_LOG для затронутых багов | Workflow включает `BUG_LOG.md` update в DoD. |
| `COMPLETE` вместо `HANDOFF` при незакрытом scope | `COMPLETE` — только при полном закрытии. Незакрытые хвосты — `HANDOFF`. |

---

## §12. Cross-references

**Up:**
- [`04-roadmap-and-strategy.md`](04-roadmap-and-strategy.md) — roadmap-узлы, на которые ссылаются prompt'ы.

**Down:**
- [`06-quality-and-ops.md`](06-quality-and-ops.md) — CHANGELOG и BUG_LOG, на которые ссылаются HANDOFF/COMPLETE.

**Lateral:**
- [`00-overview.md`](00-overview.md) §2 — карта слоёв.
- [`03-architecture.md`](03-architecture.md) — ADR, создаваемые в ходе сессий.
- [`07-agent-contracts.md`](07-agent-contracts.md) §2 — RACI ролей.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — naming, lifecycle.
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §6 — исходный каркас этого слоя.
- [`templates/`](templates/) — шаблоны подвидов (Wave A3).
