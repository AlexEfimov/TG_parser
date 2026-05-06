# <FEATURE_OR_EVENT> — Runbook

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §7.4
> **Applies to:** `docs/runbooks/*.md`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Example:** [`docs/runbooks/F5C_DEPLOY_AND_WATCH.md`](../../runbooks/F5C_DEPLOY_AND_WATCH.md)

---

<!--
  USAGE:
  1. Скопировать в docs/runbooks/<FEATURE_OR_EVENT>_RUNBOOK.md
     или в тематический формат: <F5C>_DEPLOY_AND_WATCH.md
  2. Заменить все <PLACEHOLDER>
  3. Удалить этот комментарий
-->

## Overview

**Event:** <ОПИСАНИЕ СОБЫТИЯ: деплой / миграция / инцидент-response / ...>
**Trigger:** <КОГДА ИСПОЛЬЗОВАТЬ ЭТОТ RUNBOOK>
**Owner:** <РОЛЬ>
**Related ADR:** <ADR-NNNN> (если применимо)
**Related plan:** [`docs/plans/<FEATURE>_PLAN.md`](../../plans/<FEATURE>_PLAN.md) (если применимо)

---

## Pre-flight checklist

Выполнить перед началом. Gate: при любом fail — не продолжать.

- [ ] Commit SHA на prod: `<EXPECTED_SHA>` — `git log --oneline -1`
- [ ] Alembic head: `<EXPECTED_HEAD>` — `alembic heads`
- [ ] Env var: `<VAR>=<VALUE>` — `echo $<VAR>`
- [ ] Tests green: `pytest -q` → `<X> passed`
- [ ] <ДОПОЛНИТЕЛЬНАЯ ПРОВЕРКА>

---

## Procedure

### Step 1 — <НАЗВАНИЕ>

```bash
<КОМАНДА 1>
```

Expected output: `<ОЖИДАЕМЫЙ ВЫВОД>`

Verification: `<КОМАНДА ПРОВЕРКИ>` → `<ОЖИДАЕМЫЙ РЕЗУЛЬТАТ>`

---

### Step 2 — <НАЗВАНИЕ>

```bash
<КОМАНДА 2>
```

Expected: <...>

---

### Step 3 — <НАЗВАНИЕ>

<Описание шага если нет bash-команды>

---

## Post-deploy verification (24h watch)

Выполнять каждые <N> часов в течение <M> часов после деплоя:

| Метрика | PromQL / команда | Ожидаемый диапазон |
|---|---|---|
| <МЕТРИКА 1> | `<PROMQL_QUERY>` | `<RANGE>` |
| <МЕТРИКА 2> | `<LOG_GREP>` | `<EXPECTED>` |

Post-watch report: [`docs/runbooks/post_watch_reports/<feature>_<window>_post_watch_report.md`](../../runbooks/post_watch_reports/)

---

## Rollback procedure

Триггер отката: <УСЛОВИЕ ОТКАТА>.

```bash
# Step 1: откат деплоя
<КОМАНДА ОТКАТА>

# Step 2: откат миграции (если применимо)
<КОМАНДА ОТКАТА МИГРАЦИИ>

# Step 3: верификация отката
<КОМАНДА ВЕРИФИКАЦИИ>
```

Expected after rollback: `<ОЖИДАЕМОЕ СОСТОЯНИЕ>`

---

## Post-watch report template

По истечении 24h watch создать файл `docs/runbooks/post_watch_reports/<feature>_<window>_post_watch_report.md`:

```markdown
# Post-watch report — <FEATURE> <WINDOW>

Date: <YYYY-MM-DD>
Verdict: OK | DEGRADED | ROLLED_BACK

## Metrics
<заполнить из таблицы выше>

## Observations
<наблюдения за период>

## Decision
<продолжаем / откатываемся / нужен ADR>
```

---

## Contacts / escalation

| Ситуация | Кто | Канал |
|---|---|---|
| Prod degradation | <ROLE> | <CHANNEL> |
| Rollback decision | <ROLE> | <CHANNEL> |
