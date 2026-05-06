# Acceptance / DoD — <SESSION_OR_FEATURE>

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §6.5; closes G-7
> **Applies to:** блок `## Acceptance / DoD` внутри любого START_PROMPT или plan-документа
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)

---

<!--
  USAGE:
  Этот файл — standalone шаблон блока Acceptance/DoD.
  Встраивать как секцию ## Acceptance / DoD в START_PROMPT или Plan.
  Для Plan: используй сокращённый вариант (без fix-специфики).
  Для Fix-session: включай все пункты.
  Удалить неприменимые строки; добавить специфичные критерии первыми.
-->

---

## Acceptance / DoD

### Session-specific criteria

- [ ] <СПЕЦИФИЧНЫЙ КРИТЕРИЙ 1 — observable: test name / log grep / PromQL / commit SHA>
- [ ] <СПЕЦИФИЧНЫЙ КРИТЕРИЙ 2>
- [ ] <СПЕЦИФИЧНЫЙ КРИТЕРИЙ 3>

### Universal criteria

- [ ] Все TR/BR из §0 или §1 prompt'а observable как пройденные.
- [ ] Все Risks (R-1..R-N) либо закрыты, либо явно перенесены в BUG_LOG / FUTURE_FEATURES с записью.
- [ ] Tests: `pytest <SELECTOR>` → `<N> passed, <M> skipped` (delta: +<K> новых тестов).
- [ ] Lint: `ruff check` clean.
- [ ] Format: `ruff format --check` clean.
- [ ] Documentation deltas: <список изменённых файлов>.
- [ ] CHANGELOG entry: `## [Unreleased]` обновлён (см. [`CHANGELOG.md`](../../../CHANGELOG.md)).
- [ ] Cross-references обновлены: <список документов, которые ссылаются на эту работу>.

### Conditional criteria (включать по применимости)

- [ ] (Для fix-sessions) Reproduction trace из §3 Reproduction context не воспроизводится после фикса.
- [ ] (Для fix-sessions) BUG-<NNN> в `BUG_LOG.md` переведён в `resolved` с commit SHA.
- [ ] (Для deploy-touching sessions) Runbook создан / обновлён.
- [ ] (Для deploy-touching sessions) Post-watch report запланирован.
- [ ] (При создании ADR) ADR `Accepted`, ссылки в `architecture.md` обновлены.
- [ ] (При изменении contracts) Breaking change отмечен в CHANGELOG; ADR с миграцией создан.

---

## Verification evidence

*(Заполнить при закрытии сессии)*

| Критерий | Доказательство |
|---|---|
| Tests | `pytest ... → X passed` |
| Lint | `ruff check → 0 errors` |
| <КРИТЕРИЙ> | <ССЫЛКА / ВЫВОД КОМАНДЫ> |
