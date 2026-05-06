# START_PROMPT — Fix Session: BUG-<NNN> [BUG-<NNN>]

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §6.4; closes G-8 (forward), G-9
> **Applies to:** `docs/notes/START_PROMPT_FIX_BUG_NNN_*_SESSION_<L>_YYYY-MM-DD.md`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Example:** [`docs/notes/START_PROMPT_FIX_BUG011_READ_CONTEXT_SESSION_H_2026-05-02.md`](../../notes/START_PROMPT_FIX_BUG011_READ_CONTEXT_SESSION_H_2026-05-02.md)

---

<!-- Usage: скопировать в docs/notes/START_PROMPT_FIX_BUG_<NNN>_SESSION_<L>_YYYY-MM-DD.md, заменить <PLACEHOLDER>, удалить комментарий -->

## Mission

Закрыть **BUG-<NNN>** (<КРАТКОЕ ОПИСАНИЕ БАГА — одно предложение>). Ожидаемый результат: <OBSERVABLE OUTCOME>.

---

## §0. Roadmap placement

Wave <N>, Sprint <X> — <ССЫЛКА НА ROADMAP>. Данный fix инициирован: <BUG_LOG / incident / observation>.

---

## §1. Pre-flight / Gate-1

Перед началом работы убедиться, что все проверки пройдены. При любом несоответствии — работа не начинается.

| Проверка | Ожидаемое значение | Команда |
|---|---|---|
| Commit SHA (prod) | `<EXPECTED_SHA>` | `git log --oneline -1` |
| Alembic head | `<EXPECTED_HEAD>` | `alembic heads` |
| PromQL | `<QUERY>` → `<EXPECTED_RANGE>` | Grafana / curl |
| Log grep | `<PATTERN>` → `<EXPECTED>` | `grep "<PATTERN>" <LOG_FILE>` |
| Tests baseline | `<X> passed, <Y> skipped` | `pytest <SELECTOR> -q` |

**Gate-1:** если хоть одна проверка не прошла → зафиксировать в `BUG-<NNN>` раздел Status, эскалировать.

---

## §2. Locked decisions

Следующие решения не обсуждаются в этой сессии:

- **D-1:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ>
- **D-2:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ>

---

## §3. Reproduction context

<ТРЕЙС, LOG-БЛОКИ, SNIPPETS — то, что агент не увидит только из кода>

```
<LOG_OUTPUT_OR_TRACE>
```

Что prompt-only НЕ видит: <ОПИСАНИЕ RUNTIME-КОНТЕКСТА>.

---

## §4. Implementation plan

1. **<ШАГ 1>**
   - Файл: `<tg_parser/module.py:LINE>`
   - Изменение: <описание>

2. **<ШАГ 2>**
   - Файл: `<tg_parser/module.py:LINE>`
   - Изменение: <описание>

3. **<ШАГ 3>**
   - Описание: <...>

---

## §5. Testing / Verification gates

**Local:**
- [ ] `pytest <TEST_FILE>::<TEST_NAME>` → passes
- [ ] Reproduction trace из §3 НЕ воспроизводится

**CI:**
- [ ] `ruff check` clean
- [ ] `pytest` full suite → `<N> passed`

**Prod (если применимо):**
- [ ] PromQL: `<QUERY>` → `<EXPECTED>`
- [ ] Log grep: `<PATTERN>` absent в течение `<DURATION>`

---

## §6. PR / commit plan

Branch: `fix/bug-<nnn>-<kebab-slug>-<YYYY-MM-DD>`

| # | Commit message | Scope |
|---|---|---|
| 1 | `fix(<scope>): <description> (closes BUG-<NNN>)` | <файлы> |
| 2 | `test(<scope>): add regression test for BUG-<NNN>` | <файлы> |
| 3 | `docs: update BUG_LOG BUG-<NNN> status → resolved` | BUG_LOG.md |

---

## §7. Risks

| ID | Риск | Mitigation |
|---|---|---|
| R-1 | <РИСК> | <МИТИГАЦИЯ> |
| R-2 | <РИСК> | <МИТИГАЦИЯ> |

---

## §8. Acceptance / DoD

- [ ] Reproduction trace из §3 не воспроизводится.
- [ ] Regression test добавлен и проходит.
- [ ] `ruff check` + `ruff format --check` clean.
- [ ] BUG-<NNN> в `BUG_LOG.md` переведён в `resolved` с commit SHA.
- [ ] CHANGELOG entry добавлена со ссылкой на BUG-<NNN>.
- [ ] Risks R-1..R-N закрыты или перенесены в BUG_LOG / FUTURE_FEATURES.
- [ ] Cross-references обновлены: <список>.

Полный шаблон DoD-блока — [`_TEMPLATE_ACCEPTANCE.md`](_TEMPLATE_ACCEPTANCE.md).

---

## §9. Stop-the-world

Работа немедленно останавливается и эскалируется если:

- <СТОП-УСЛОВИЕ 1 — например: данные в prod изменяются неожиданным образом>
- <СТОП-УСЛОВИЕ 2 — например: migration ломает существующие записи>

---

## Appendix A — File anchors

| Файл | Строки | Назначение |
|---|---|---|
| `<tg_parser/module.py>` | `<L1>–<L2>` | <описание> |
| `<tests/test_module.py>` | `<L1>–<L2>` | <описание> |

## Appendix B — Revision history

| Версия | Дата | Изменение |
|---|---|---|
| v1.0 | <YYYY-MM-DD> | Initial |
