# Layer 6 — Quality and Ops

> **Status:** `Active`
> **Version:** `v0.2-draft` (Phase A in progress)
> **Source:** [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §7
> **Owner:** QA / Ops (см. [`07-agent-contracts.md`](07-agent-contracts.md) §2)
> **Applies to:** `docs/quality/`, `docs/runbooks/`, `docs/notes/BUG_LOG.md`, `CHANGELOG.md`
> **Forbidden:** emoji (политика [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §emoji)
> **Created:** 2026-05-06 (Phase A Wave A2)

---

## §1. Цель

Зафиксировать «что произошло после deploy» и «что не так с продуктом». Этот слой — feedback-loop в Layer 4 (Roadmap): инциденты и наблюдения становятся источником новых sprint'ов. Операционная сторона слоя обеспечивает предсказуемость деплоев через runbook'и и post-watch reports.

---

## §2. Required artifacts — Quality

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| `INBOX.md` | Низкое-friction capture новых наблюдений | [`docs/quality/INBOX.md`](../quality/INBOX.md) |
| `TRIAGED.md` | Журнал решений по INBOX-entries | [`docs/quality/TRIAGED.md`](../quality/TRIAGED.md) |
| `TAXONOMY.md` | Фиксированный словарь `component / type / severity` | [`docs/quality/TAXONOMY.md`](../quality/TAXONOMY.md) |
| `_TEMPLATE_OBSERVATION.md` | Шаблон наблюдения | [`docs/quality/_TEMPLATE_OBSERVATION.md`](../quality/_TEMPLATE_OBSERVATION.md) |
| `_TEMPLATE_INCIDENT.md` | Шаблон инцидента | [`docs/quality/_TEMPLATE_INCIDENT.md`](../quality/_TEMPLATE_INCIDENT.md) |
| `incidents/YYYY-MM-DD_<slug>.md` | Полный RCA для крупных инцидентов | [`docs/quality/incidents/`](../quality/incidents/) |
| `BUG_LOG.md` | Журнал багов с lifecycle `open → in-progress → resolved` | [`docs/notes/BUG_LOG.md`](../notes/BUG_LOG.md) |

Полный операционный playbook для работы с quality-артефактами: [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — нормативно, не дублируется здесь.

---

## §3. Required artifacts — Ops

| Артефакт | Назначение | Якорь в TG_parser |
|---|---|---|
| Runbook на крупное событие | Pre-deploy → procedural → 24h watch → rollback → post-watch | [`docs/runbooks/F5C_DEPLOY_AND_WATCH.md`](../runbooks/F5C_DEPLOY_AND_WATCH.md) |
| Migration runbook | Безопасная схема накатки/отката | [`docs/runbooks/SAFE_MIGRATION_ON_DEV.md`](../runbooks/SAFE_MIGRATION_ON_DEV.md) |
| Post-watch report | Verdict для каждого 24h-окна после деплоя | [`docs/runbooks/post_watch_reports/`](../runbooks/post_watch_reports/) |

---

## §4. Optional artifacts

- `CHANGELOG.md` — нормативный файл (Keep-a-Changelog + SemVer); формально принадлежит всему проекту, но фиксируется в этом слое как операционный артефакт.
- `ANTHROPIC_BILLING_RECOVERY.md`, `DEV_RESURRECTION.md` — специализированные runbook'и под конкретные сценарии.

---

## §5. Quality lifecycle

```
INBOX (newest-first, 5 полей)
  ├─ небольшое наблюдение → остаётся в INBOX
  └─ крупное: timeline / RCA / evidence
       └─ incident-файл (incidents/YYYY-MM-DD_<slug>.md)
            + one-liner-pointer в INBOX

batch-triage:
  INBOX-entry → TRIAGED.md (disposition: triaged / wontfix / duplicate / fixed)
            → INBOX-entry перемещается в section "Triaged" (move-only, не удаляется)
            → если cluster ≥ 2 наблюдений → Sprint-prompt + узел в roadmap
```

Полный lifecycle — [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md).

---

## §6. BUG_LOG convention

- ID: `BUG-NNN`, монотонный трёхзначный счётчик.
- Состояния: `open → in-progress → resolved | wontfix`.
- Обязательные поля при создании: `Severity`, `Status`, `Component`, `Discovered`, `Symptoms`, `Root cause (verified)`, `Why CI didn't catch`, `Proposed fix`, `Workaround`, `Artifacts`, `Linked`.
- Move-on-resolve: запись перемещается из `## Active bugs` в `## Resolved bugs` с указанием commit SHA / PR.

---

## §7. CHANGELOG convention

- Формат: **Keep a Changelog** + **SemVer**.
- Текущий стиль: `## [Unreleased]` содержит session-style блоки `Context / Changes / Verification / Deploy gate / Out of scope`. Этот стиль зафиксирован как **allowed** (G-11 из [`PHASE_A_PLAN.md`](PHASE_A_PLAN.md) §2).
- Релиз: `## [x.y.z] — YYYY-MM-DD` ниже блока unreleased.
- Каждая запись об изменении ссылается на `BUG-NNN` / `TR-N` / `ADR-NNNN` / PR.

---

## §8. Pre-flight / Gate-1 pattern

Обязателен для fix-prompt'ов и deploy-runbook'ов:

```
Pre-flight
  - Commit SHA на проде: <expected>
  - Alembic head: <expected>
  - PromQL: <query> → <expected range>
  - Log grep: <pattern> → <expected>
  - Tests baseline: pytest <selector> → <X passed, Y skipped>

Gate-1
  - Если хоть одна проверка не прошла → работа не начинается;
    фиксируется в Status и эскалируется.
```

---

## §9. Naming convention

- Incident-файл: `incidents/YYYY-MM-DD_<kebab-slug>.md` (slug ≤ 5 слов, lowercase).
- Runbook: `RUNBOOK_<TOPIC>.md` или тематический префикс (`F5C_DEPLOY_AND_WATCH.md`, `ANTHROPIC_BILLING_RECOVERY.md`).
- Post-watch report: `<feature>_<window>_post_watch_report.md`.

Полные правила naming — [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) §naming.

---

## §10. Cross-reference contract

- **Up:** incident → ADR (если требует архитектурной правки) → roadmap-узел (если рождает sprint).
- **Down:** START_PROMPT → incident-файл или BUG-NNN как обоснование scope.
- **Lateral:** BUG_LOG ↔ INBOX/incident; INBOX ↔ TRIAGED; runbook ↔ post-watch report ↔ CHANGELOG.

---

## §11. Evolution rules

- **Trigger:** реальный инцидент, сбой деплоя, накопленный кластер INBOX-наблюдений.
- **Кто меняет:** QA/Ops-агент для quality; все роли могут создать INBOX-entry.
- **TAXONOMY.md не меняется произвольно:** новая метка — только через явное согласование и отдельный commit.

---

## §12. Anti-patterns

| Anti-pattern | Что делать вместо |
|---|---|
| Удаление INBOX-entry на triage | Move-only в section `## Triaged` (принцип §4.5 [`00-overview.md`](00-overview.md)). |
| RCA-incident на наблюдение в 3 строки | Достаточно INBOX-entry; апгрейд до incident-файла позже дешевле, чем форс-полный RCA. |
| Баг в коде без записи в BUG_LOG | Любой обнаруженный баг → BUG_LOG; fix-prompt должен ссылаться на `BUG-NNN`. |
| Изменение severity, установленной пользователем | Своё мнение агента — в поле `Заметки` (см. [`AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) §3.3). |
| Deploy без runbook или post-watch | Runbook обязателен для всего, что меняет схему или долгосрочное поведение в проде. |
| CHANGELOG-запись без `BUG-NNN` / `TR-N` / `ADR` | Каждая запись — со ссылкой на источник изменения. |

---

## §13. Cross-references

**Up:**
- [`05-process-unit.md`](05-process-unit.md) — HANDOFF/COMPLETE ссылаются на CHANGELOG и BUG_LOG.

**Down:** — (Layer 6 — нижний уровень иерархии; downstream артефактов нет).

**Lateral:**
- [`04-roadmap-and-strategy.md`](04-roadmap-and-strategy.md) — feedback loop: инциденты и observations генерируют новые roadmap-узлы (L6 -.feedback loop.-> L4 в диаграмме [`00-overview.md`](00-overview.md) §2).
- [`00-overview.md`](00-overview.md) §2 — карта слоёв.
- [`03-architecture.md`](03-architecture.md) — инциденты могут инициировать новые ADR.
- [`07-agent-contracts.md`](07-agent-contracts.md) §2 — RACI QA/Ops.
- [`08-cross-cutting-policies.md`](08-cross-cutting-policies.md) — naming, deletion, lifecycle.
- [`docs/quality/AGENT_PLAYBOOK.md`](../quality/AGENT_PLAYBOOK.md) — полный операционный playbook (нормативно).
- [`STANDARD_SKELETON_v0.1.md`](STANDARD_SKELETON_v0.1.md) §7 — исходный каркас этого слоя.
