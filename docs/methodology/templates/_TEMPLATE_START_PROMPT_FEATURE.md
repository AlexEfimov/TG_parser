# START_PROMPT — Sprint/Feature: <TRACK><N> <TOPIC>

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §6.3–6.4; closes G-8 (forward), G-9
> **Applies to:** `docs/notes/START_PROMPT_SPRINT_<TRACK><N>_<TOPIC>.md` и `START_PROMPT_SESSION_N[_TOPIC].md`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Example:** [`docs/notes/START_PROMPT_SPRINT_F5C.md`](../../notes/START_PROMPT_SPRINT_F5C.md)

---

<!--
  USAGE:
  1. Скопировать в docs/notes/START_PROMPT_SPRINT_<TRACK><N>_<TOPIC>.md
     или docs/notes/START_PROMPT_SESSION_<N>[_<TOPIC>].md
  2. Заменить все <PLACEHOLDER> реальными значениями
  3. Удалить этот комментарий и неприменимые блоки
-->

## Mission

<ЦЕЛЬ СЕССИИ — одно-два предложения. Что создаётся, какую задачу закрывает.>

---

## §0. Roadmap placement

Wave <N>, Sprint <TRACK><N> — <ССЫЛКА НА ROADMAP>.

Plan-документ: [`docs/plans/<FEATURE>_PLAN.md`](../../plans/<FEATURE>_PLAN.md) (если существует).

---

## §1. Pre-flight / Gate-1

| Проверка | Ожидаемое значение | Команда |
|---|---|---|
| Branch | `<EXPECTED_BRANCH>` | `git branch --show-current` |
| Commit SHA (base) | `<EXPECTED_SHA>` | `git log --oneline -1` |
| Tests baseline | `<X> passed` | `pytest -q` |
| Env vars | `<VAR>=<VALUE>` | `echo $<VAR>` |

**Gate-1:** при несоответствии → не начинать, сообщить пользователю.

---

## §2. Locked decisions

Следующие решения не обсуждаются в этой сессии:

- **D-1:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ>
- **D-2:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ>

---

## §3. Required reads

Прочитать перед началом:

1. [`docs/plans/<FEATURE>_PLAN.md`](../../plans/<FEATURE>_PLAN.md) — план реализации.
2. [`docs/adr/<NNNN>-<slug>.md`](../../adr/<NNNN>-<slug>.md) — релевантный ADR.
3. `<tg_parser/module.py>` — точка реализации.

---

## §4. Implementation plan

1. **<ШАГ 1: описание>**
   - Файл: `<tg_parser/module.py>`
   - <детали>

2. **<ШАГ 2: описание>**
   - Файл: `<tg_parser/module.py>`
   - <детали>

3. **<ШАГ 3: тесты>**
   - `tests/<test_file.py>`
   - <критерии>

4. **<ШАГ 4: документация>**
   - CHANGELOG, BUG_LOG (если применимо), cross-refs.

---

## §5. Testing / Verification gates

**Local:**
- [ ] `pytest <TEST_FILE>` → `<N> passed`
- [ ] `ruff check` clean

**CI:**
- [ ] Полный `pytest` suite → no regressions

**Functional:**
- [ ] <OBSERVABLE VERIFICATION — PromQL / log grep / manual check>

---

## §6. PR / commit plan

Branch: `<type>/<track><n>-<kebab-slug>[-<YYYY-MM-DD>]`

| # | Commit message | Scope |
|---|---|---|
| 1 | `feat(<scope>): <description>` | <файлы> |
| 2 | `test(<scope>): <description>` | <файлы> |
| 3 | `docs: CHANGELOG + cross-refs` | CHANGELOG.md, ... |

---

## §7. Risks

| ID | Риск | Mitigation |
|---|---|---|
| R-1 | <РИСК> | <МИТИГАЦИЯ> |
| R-2 | <РИСК> | <МИТИГАЦИЯ> |

---

## §8. Acceptance / DoD

- [ ] Все TR/BR из §0 observable как пройденные.
- [ ] Все Risks R-1..R-N закрыты или перенесены.
- [ ] Tests: <test files / count delta>.
- [ ] `ruff check` + `ruff format --check` clean.
- [ ] CHANGELOG entry добавлена.
- [ ] Cross-references обновлены: <список>.
- [ ] (При деплое) Runbook и post-watch report подготовлены.

Полный шаблон DoD-блока — [`_TEMPLATE_ACCEPTANCE.md`](_TEMPLATE_ACCEPTANCE.md).

---

## Appendix A — File anchors

| Файл | Строки | Назначение |
|---|---|---|
| `<tg_parser/module.py>` | `<L1>–<L2>` | <описание> |
