# START_PROMPT — Planning: <TOPIC>

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §6.3; closes G-8 (forward)
> **Applies to:** `docs/notes/START_PROMPT_PLANNING_<TOPIC>.md`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Example:** [`docs/notes/START_PROMPT_PLANNING_F5C.md`](../../notes/START_PROMPT_PLANNING_F5C.md)

---

<!--
  USAGE:
  1. Скопировать в docs/notes/START_PROMPT_PLANNING_<TOPIC>.md
  2. Заменить все <PLACEHOLDER>
  3. Удалить этот комментарий
  ВАЖНО: Planning-сессия — design-only. Никакого кода и коммитов.
  Deliverable — plan-документ, согласованный с пользователем.
-->

## Mission

Спроектировать решение для **<TOPIC>**: <КРАТКОЕ ОПИСАНИЕ ЗАДАЧИ>. Deliverable — согласованный [`docs/plans/<TOPIC>_PLAN.md`](../../plans/<TOPIC>_PLAN.md).

**Scope:** design-only. Никакого кода, никаких коммитов.

---

## §0. Roadmap placement

Wave <N>, Sprint <TRACK><N> — <ССЫЛКА НА ROADMAP>. Planning-сессия предшествует implementation-сессии.

---

## §1. Locked decisions

Следующие решения уже приняты (не обсуждать):

- **D-1:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ>
- **D-2:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ>

---

## §2. Required reads

1. [`docs/business-requirements.md`](../../business-requirements.md) §BR-<N> — <обоснование>
2. [`docs/technical-requirements.md`](../../technical-requirements.md) §TR-<N> — <обоснование>
3. [`docs/adr/<NNNN>-<slug>.md`](../../adr/<NNNN>-<slug>.md) — <обоснование>
4. <ДОПОЛНИТЕЛЬНЫЙ ФАЙЛ>

---

## §3. Open design questions

Вопросы, требующие явного ответа до написания кода:

| ID | Вопрос | Варианты | По умолчанию |
|---|---|---|---|
| Q-1 | <ВОПРОС> | A / B / C | A |
| Q-2 | <ВОПРОС> | A / B | — |

---

## §4. Architecture / design scope

<ЧТО НУЖНО СПРОЕКТИРОВАТЬ: DB-схема / domain-модели / API / prompt-структура / ...>

Элементы для проработки:
- [ ] <АСПЕКТ 1>
- [ ] <АСПЕКТ 2>
- [ ] <АСПЕКТ 3>

---

## §5. Out of scope (planning)

- <ЧТО НЕ ВХОДИТ В ЭТУ PLANNING-СЕССИЮ>
- Implementation, тесты, деплой.

---

## §6. Risks (design-level)

| ID | Риск на уровне дизайна | Митигация |
|---|---|---|
| R-1 | <РИСК> | <МИТИГАЦИЯ> |

---

## §7. Hard DoD for planning

- [ ] Plan-документ [`docs/plans/<TOPIC>_PLAN.md`](../../plans/<TOPIC>_PLAN.md) создан.
- [ ] Все Q-N из §3 резолвированы явно (не «по умолчанию»).
- [ ] Plan содержит Acceptance / DoD блок.
- [ ] Plan согласован пользователем.
- [ ] Roadmap-узел обновлён (статус «planned»).
- [ ] `FUTURE_FEATURES.md` обновлён если scope изменился.

---

## Appendix A — Context files

| Файл | Зачем читать |
|---|---|
| `<docs/architecture.md>` | <обоснование> |
| `<tg_parser/module.py>` | <обоснование> |
