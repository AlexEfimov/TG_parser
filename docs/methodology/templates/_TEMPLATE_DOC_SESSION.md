# START_PROMPT — Doc Session <NN>: <TOPIC>

> **Status:** `Active`
> **Source:** [`STANDARD_SKELETON_v0.1.md`](../STANDARD_SKELETON_v0.1.md) §6.3; closes G-8 (forward)
> **Applies to:** `docs/notes/START_PROMPT_DOC_SESSION_<NN>_<TOPIC>.md`
> **Placeholder format:** `<NAME>` — заменить перед использованием
> **Forbidden:** emoji
> **Created:** 2026-05-06 (Phase A Wave A3)
> **Example:** [`docs/notes/START_PROMPT_DOC_SESSION_01_USER_DOCS.md`](../../notes/START_PROMPT_DOC_SESSION_01_USER_DOCS.md)

---

<!--
  USAGE:
  1. Скопировать в docs/notes/START_PROMPT_DOC_SESSION_<NN>_<TOPIC>.md
  2. Заменить все <PLACEHOLDER>
  3. Удалить этот комментарий
  ВАЖНО: Doc session — documentation-only. Никаких изменений в tg_parser/** без явного запроса.
-->

## Mission

Создать / обновить документацию для **<TOPIC>**: <КРАТКОЕ ОПИСАНИЕ>. Deliverable — <список конкретных файлов>.

**Scope:** документация only. Никаких правок в `tg_parser/**` или `tests/**`.

---

## §0. Roadmap placement

Wave <N> / внеплановая документация — <ССЫЛКА НА ROADMAP или «internal doc debt»>.

---

## §1. Locked decisions

- **D-1:** <ЗАФИКСИРОВАННОЕ РЕШЕНИЕ — например: язык документации = bilingual>
- **D-2:** <...>

---

## §2. Required reads

Прочитать перед началом:

1. `<ФАЙЛ 1>` — <зачем>
2. `<ФАЙЛ 2>` — <зачем>

---

## §3. Deliverables

| # | Файл | Действие | Описание |
|---|---|---|---|
| 1 | `<docs/PATH/file.md>` | create / update | <описание> |
| 2 | `<docs/PATH/file.md>` | create / update | <описание> |

---

## §4. Documentation standards

- Bilingual: RU-проза, EN-заголовки (D-1 [`PHASE_A_PLAN.md`](../PHASE_A_PLAN.md)).
- Emoji запрещены.
- Cross-references обязательны (Up/Down/Lateral для каждого нового файла).
- Status в шапке: `Draft` → `Active` по завершении сессии.

---

## §5. Out of scope

- Изменения в `tg_parser/**`, `tests/**`.
- Создание ADR (только Architecture-агент).
- <ДОПОЛНИТЕЛЬНЫЙ ЗАПРЕТ>

---

## §6. Acceptance / DoD

- [ ] Все файлы из §3 созданы/обновлены.
- [ ] Каждый новый файл: Status в шапке, cross-references заполнены.
- [ ] Bilingual policy соблюдена: проверить EN-заголовки `grep "^## [А-ЯЁ]"` → пусто.
- [ ] Emoji отсутствуют: `grep -P "[\x{1F300}-\x{1F9FF}]"` → пусто.
- [ ] Broken links: все относительные ссылки ведут на существующие файлы.
- [ ] Cross-references обновлены в связанных документах.

---

## Appendix A — Context

| Файл | Зачем |
|---|---|
| `<ФАЙЛ>` | <обоснование> |
