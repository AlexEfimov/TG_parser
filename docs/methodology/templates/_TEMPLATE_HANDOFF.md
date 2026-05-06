# <SESSION_OR_FEATURE> — HANDOFF | COMPLETE

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §6.6; closes G-10
> **Applies to:** `docs/notes/SESSION*_HANDOFF*.md` и `SESSION*_COMPLETE*.md`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Examples:** [`SESSION19_PHASE3C_COMPLETE.md`](../../notes/SESSION19_PHASE3C_COMPLETE.md), [`F4_SESSION3_HANDOFF.md`](../../notes/F4_SESSION3_HANDOFF.md)

---

<!--
  USAGE:
  1. HANDOFF: передача следующей сессии (незакрытый scope, открытые хвосты).
     Имя: SESSION<N>_<TOPIC>_HANDOFF_<YYYY-MM-DD>.md
  2. COMPLETE: финальное закрытие волны или feature (scope закрыт).
     Имя: SESSION<N>_<TOPIC>_COMPLETE_<YYYY-MM-DD>.md  или  <FEATURE>_COMPLETE_<YYYY-MM-DD>.md
  3. Удалить этот комментарий.
-->

## Done

<ЧТО СДЕЛАНО — по фазам или коммитам>

| Фаза / Коммит | Описание | Метрики |
|---|---|---|
| <PHASE_OR_COMMIT_1> | <описание> | <LOC / tests / coverage> |
| <PHASE_OR_COMMIT_2> | <описание> | <LOC / tests / coverage> |

**Итого:** <N> коммитов, <M> файлов изменено, тесты: <X passed>.

---

## Open issues

<ЧТО ОСТАЛОСЬ НЕЗАКРЫТЫМ — кандидаты в BUG_LOG или FUTURE_FEATURES>

| # | Описание | Куда | Приоритет |
|---|---|---|---|
| 1 | <ISSUE> | BUG_LOG / FUTURE_FEATURES | <high/med/low> |
| 2 | <ISSUE> | <куда> | <приоритет> |

*(Для COMPLETE: должен быть пустым или содержать только «known acceptable»)*

---

## Next steps

<ЧТО ДОЛЖНА ДЕЛАТЬ СЛЕДУЮЩАЯ СЕССИЯ>

1. <ШАГ 1 — с ссылкой на файл/задачу>
2. <ШАГ 2>
3. <ШАГ 3>

Рекомендуемый START_PROMPT для следующей сессии: <тип> — `START_PROMPT_<SUBTYPE>_<TOPIC>.md`

*(Для COMPLETE: раздел пуст или содержит «передаётся в Wave N»)*

---

## Acceptance

- [x] <ЗАКРЫТЫЙ КРИТЕРИЙ 1 — с observable proof>
- [x] <ЗАКРЫТЫЙ КРИТЕРИЙ 2>
- [ ] <НЕЗАКРЫТЫЙ КРИТЕРИЙ — только для HANDOFF; для COMPLETE все [x]>

Из START_PROMPT: [`START_PROMPT_<SUBTYPE>_<TOPIC>.md`](../../notes/START_PROMPT_<SUBTYPE>_<TOPIC>.md) §Acceptance.

---

## Cross-refs

- CHANGELOG: [`CHANGELOG.md`](../../../CHANGELOG.md) — `## [Unreleased]` запись от <YYYY-MM-DD>
- BUG_LOG: [`BUG_LOG.md`](../../notes/BUG_LOG.md) — BUG-<NNN> → <new_status> (если применимо)
- ADR: [`adr/<NNNN>-<slug>.md`](../../adr/<NNNN>-<slug>.md) (если принято архитектурное решение)
- Runbook: <ссылка> (если деплой затрагивался)
- START_PROMPT: [`docs/notes/START_PROMPT_<SUBTYPE>_<TOPIC>.md`](../../notes/START_PROMPT_<SUBTYPE>_<TOPIC>.md)
