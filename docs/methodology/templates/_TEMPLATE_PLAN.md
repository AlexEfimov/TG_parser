# <FEATURE_OR_TOPIC> Plan

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §5.5
> **Applies to:** plan-документы в `docs/plans/`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Example:** [`docs/plans/F6_SCHEDULED_DIGESTS_PLAN.md`](../../plans/F6_SCHEDULED_DIGESTS_PLAN.md)

---

<!--
  USAGE:
  1. Скопировать в docs/plans/<FEATURE>_<PHASE>_PLAN.md
  2. Заменить все <PLACEHOLDER> реальными значениями
  3. Удалить этот комментарий
-->

## Context

**Roadmap node:** <Wave N, Sprint X — ссылка на roadmap>
**BR:** <BR-N — ссылка>
**TR:** <TR-N — ссылка> (если применимо)
**Related ADR:** <ADR-NNNN — ссылка> (если применимо)

<КОНТЕКСТ: зачем этот план, какую задачу закрывает, от чего зависит>

---

## Architecture / Design

<ОПИСАНИЕ ДИЗАЙНА: DB-схема / domain-модели / service-слои / prompt-структура / scheduling / инструменты>

Ключевые компоненты:
- `<MODULE_OR_FILE>` — <роль>
- `<MODULE_OR_FILE>` — <роль>

---

## Commit 1 — <НАЗВАНИЕ>

### Steps

1. <ШАГ 1>
2. <ШАГ 2>
3. <ШАГ 3>

### Suggested commit message

```
<type>(<scope>): <description>
```

---

## Commit 2 — <НАЗВАНИЕ>

### Steps

1. <ШАГ 1>
2. <ШАГ 2>

### Suggested commit message

```
<type>(<scope>): <description>
```

---

## Order of work

1. <ПОРЯДОК ВЫПОЛНЕНИЯ — если важен и неочевиден из структуры коммитов>

---

## Acceptance / DoD

- [ ] <КРИТЕРИЙ 1 — observable: test name / log grep / PromQL>
- [ ] <КРИТЕРИЙ 2>
- [ ] Tests: <список файлов / delta по числу тестов>
- [ ] Lint clean: `ruff check` + `ruff format --check`
- [ ] Documentation deltas: <список файлов>
- [ ] CHANGELOG entry: <ссылка или «добавить»>
- [ ] Cross-references updated: <список документов>

Полный шаблон DoD-блока — [`_TEMPLATE_ACCEPTANCE.md`](_TEMPLATE_ACCEPTANCE.md).

---

## Out of scope

- <ЧТО НЕ ВХОДИТ В SCOPE 1>
- <ЧТО НЕ ВХОДИТ В SCOPE 2>

---

## Risks and mitigation

| ID | Риск | Mitigation |
|---|---|---|
| R-1 | <РИСК> | <МИТИГАЦИЯ> |
| R-2 | <РИСК> | <МИТИГАЦИЯ> |

---

## Related documents

- Roadmap: <ссылка>
- ADR: <ADR-NNNN — ссылка> (если применимо)
- START_PROMPT: <ссылка> (если уже создан)
- Runbook: <ссылка> (если деплой затрагивается)
