# templates/ — Canonical Templates

> **Status:** `Active`
> **Source:** [`PHASE_A_PLAN.md`](../PHASE_A_PLAN.md) §3.3 (Wave A3)
> **Owner:** Methodology Lead
> **Forbidden:** emoji

Канонические шаблоны для артефактов проекта TG_parser. Применяются **forward-only** начиная с Phase A (D-6).

---

## Templates index

| Шаблон | Назначение | Closes gap |
|---|---|---|
| [`_TEMPLATE_ADR_v2.md`](_TEMPLATE_ADR_v2.md) | ADR-0007 и далее (7 секций) | G-5 |
| [`_TEMPLATE_PLAN.md`](_TEMPLATE_PLAN.md) | Plan-документы в `docs/plans/` | — |
| [`_TEMPLATE_START_PROMPT_FIX.md`](_TEMPLATE_START_PROMPT_FIX.md) | Fix/bug-closure сессии | G-8, G-9 |
| [`_TEMPLATE_START_PROMPT_FEATURE.md`](_TEMPLATE_START_PROMPT_FEATURE.md) | Sprint/feature сессии | G-8, G-9 |
| [`_TEMPLATE_START_PROMPT_PLANNING.md`](_TEMPLATE_START_PROMPT_PLANNING.md) | Design-only planning сессии | G-8 |
| [`_TEMPLATE_DOC_SESSION.md`](_TEMPLATE_DOC_SESSION.md) | Documentation-only сессии | G-8 |
| [`_TEMPLATE_HANDOFF.md`](_TEMPLATE_HANDOFF.md) | HANDOFF и COMPLETE документы | G-10 |
| [`_TEMPLATE_RUNBOOK.md`](_TEMPLATE_RUNBOOK.md) | Runbook'и в `docs/runbooks/` | — |
| [`_TEMPLATE_ACCEPTANCE.md`](_TEMPLATE_ACCEPTANCE.md) | Блок Acceptance/DoD (переиспользуемый) | G-7 |

## Templates NOT in this folder (links to existing)

- `_TEMPLATE_OBSERVATION.md` → [`docs/quality/_TEMPLATE_OBSERVATION.md`](../../quality/_TEMPLATE_OBSERVATION.md)
- `_TEMPLATE_INCIDENT.md` → [`docs/quality/_TEMPLATE_INCIDENT.md`](../../quality/_TEMPLATE_INCIDENT.md)

## Subtypes covered by reuse (no separate template)

Подвиды START_PROMPT из [`05-process-unit.md`](../05-process-unit.md) §4, для которых отдельный шаблон не создан — используется один из существующих как база:

| Подвид | Naming | Reuse template | Обоснование |
|---|---|---|---|
| Hotfix | `HOTFIX_BUG_NNN_<MITIGATION_TYPE>.md` | [`_TEMPLATE_START_PROMPT_FIX.md`](_TEMPLATE_START_PROMPT_FIX.md) | Hotfix — это вариант fix-сессии с акцентом на §9 Stop-the-world. Структура идентична. |
| Review | `REVIEW_<TOPIC>.md` | [`_TEMPLATE_START_PROMPT_FEATURE.md`](_TEMPLATE_START_PROMPT_FEATURE.md) | Review-сессия по структуре — feature-сессия с deliverable = `REVIEW_<DATE>_<TOPIC>.md`. Используем FEATURE, заменяя §4 Implementation plan на «Audit checklist». |
| Followup | `FOLLOWUP_<TOPIC>.md` | [`_TEMPLATE_START_PROMPT_FEATURE.md`](_TEMPLATE_START_PROMPT_FEATURE.md) | Followup закрывает хвосты предыдущей сессии; структурно — feature-сессия с явной ссылкой на предшественника в §0. |

Если эта стратегия reuse приведёт к дрейфу — создаём отдельные `_TEMPLATE_START_PROMPT_REVIEW.md` / `_TEMPLATE_START_PROMPT_FOLLOWUP.md` (триггер: `09-evolution-and-versioning.md` §2 «конкретный сбой текущей версии»).

---

## Conventions

- **Placeholder format** (consistent с D-1 bilingual policy):
  - **Structural placeholders** — `<UPPER_SNAKE>` или well-known patterns: `<NNNN>`, `<YYYY-MM-DD>`, `<BR-N>`, `<TR-N>`, `<TOPIC>`, `<TRACK>`, `<EXPECTED_SHA>`.
  - **Content placeholders** — `<RU-проза с описанием того, что вписать>`, например `<КРАТКАЯ СУТЬ РЕШЕНИЯ>`. Это инструкции автору, не идентификаторы.
  - Оба формата в angle brackets `<...>` для grep-friendliness.
- **Cap:** ≤ 150 строк на шаблон. Если больше — split на два файла.
- **Forbidden:** emoji во всех шаблонах и артефактах, созданных по ним.
- **Applies to:** только новые артефакты (forward-only, D-6). Существующие файлы не переименовываются.
