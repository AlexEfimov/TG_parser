# AGENTS.md — methodology workspace

**Scope:** этот worktree существует исключительно для разработки методологического стандарта проекта. Все артефакты работы создаются и редактируются только в `docs/methodology/`.

**Все остальные файлы (`tg_parser/`, `tests/`, `docs/` кроме `docs/methodology/`, `CHANGELOG.md`, runbooks, ADR, contracts) — read-only источник** для ссылок и анализа. Не редактировать без явного запроса пользователя.

**Branch:** `methodology`. Не делать commit на `main` отсюда. Параллельный worktree `main` — `/Users/alexanderefimov/TG_parser`.

**Working assumption:** методология не сливается в `main` до DoD Phase A. Финальное решение по merge strategy откладывается (см. D-1 в плане Phase 0.5).

**Commit conventions:** `docs(methodology): …`, `chore(methodology): …`. Это упростит будущий merge / cherry-pick.

**Required reads at session start:**
- `docs/methodology/STANDARD_SKELETON_v0.1.md` — текущая версия каркаса.
- `docs/notes/agents-roles.md` — базовые роли (нормативно).
- `docs/quality/AGENT_PLAYBOOK.md` — операционный playbook (нормативно).

**Forbidden actions:**
- Любые правки `tg_parser/**`, `tests/**`, `docs/adr/**`, `docs/contracts/**`, `docs/architecture.md`, `docs/pipeline.md`, `CHANGELOG.md`, `BUG_LOG.md`.
- Создание новых ADR из этого workspace (это работа Architecture-агента в main worktree).
- `git commit` без явного запроса пользователя.
- Merge / push на `main`.

**Sync с main:** периодически `git rebase main` из этого worktree, чтобы методология видела свежий проект. Конфликты `.cursorignore` / `AGENTS.md` — ожидаемы, разрешать `--ours` (брать methodology-версию).

**Cursor IDE quirk:** `.cursorignore` защищён от Write tool — для модификации использовать shell heredoc (`cat > .cursorignore << 'EOF' ... EOF`) через `Shell` с `required_permissions: ["all"]`. См. §0.5 skeleton.

**Living document:** этот файл растёт по реальной нужде. Каждое observed нарушение workflow → +строка сюда (принцип §10.1 v0.1 skeleton).
