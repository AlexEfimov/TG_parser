# Runbook — BUG-108 (b): потолок контекста Phase 2 discover (R17)

**Создан:** 2026-12-04 (сессия R17). **Статус: ЧЕРНОВИК** — деплой только по GO владельца. PR — [#466](https://github.com/AlexEfimov/TG_parser/pull/466), образ — заполнить при деплое.

**Что деплоим:**

- Phase 2 discover кладёт в промпт только **свои** темы канала. Темы других каналов уходят в промпт, только если `CROSS_CHANNEL_TOPICIZATION=true` **и** новая настройка `DISCOVER_CROSS_CHANNEL_CONTEXT=true` (по умолчанию `false`);
- Phase 3 (кросс-канальная линковка) не меняется: и inline, и отложенный путь планировщика зависят только от `CROSS_CHANNEL_TOPICIZATION`;
- из системного промпта discover (YAML и fallback в коде) убрана строка «не создавать тему, существующую в другом канале»; `prompts/incremental_discover.yaml` — `metadata.version` 1.1.0; карточки discover пишут `metadata.prompt_name = incremental_discover_v2`;
- новая строка лога один раз на прогон: `Phase 2 discover context: channel=… cross_channel_context=on|off cross_channel_topics=N`; строка `Phase 2 discover call: …` прежняя, при (A) в ней `cross_channel_topics=0`;
- compose: в `environment:` сервиса `tg_parser` зеркалированы `CROSS_CHANNEL_TOPICIZATION=${…:-true}` и `DISCOVER_CROSS_CHANNEL_CONTEXT=${…:-false}` (урок BUG-092). Значения по умолчанию в compose совпадают с `Settings`; `.env` хоста не читается и не меняется — эффективное значение проверяется после пересоздания по окружению контейнера (§2, строка «Окружение»).

Замер и решения владельца — [BUG-108](../notes/BUG_LOG.md), строка «R17: замер и решения (b)».

**Не docs-only:** меняется код topicization в `tg_parser` (в `scheduler_service.py` — только комментарий, поведение планировщика прежнее), промпт в `prompts/` (смонтирован в контейнеры `:ro`) и compose. Миграции нет, данные не трогаются.

---

## 0. Прогноз (из замера 2026-12-02)

Коэффициент — 2,625 символа на токен (`(prompt_chars + системный) / input_tokens` по пяти вызовам после R19). Вклад одного документа ≈ 1 000 символов.

| Канал | input-токенов на вызов до R17 | после R17 (A) |
|---|---|---|
| `mediamedics` (≈ 262 своих) | 240–241 тыс. | ~75 тыс. |
| `profendocrinologist` | 240–241 тыс. | ~31 тыс. |
| `AgeManagment` | 240–241 тыс. | ~15 тыс. |
| типичный канал (~50 своих) | 240–241 тыс. | ~7 тыс. |
| `physics_of_business` | 240–241 тыс. | ~3 тыс. |

Новый канал добавляет к каждому вызову 0 символов (до R17 — +35 тыс. на канал среднего размера).

## 1. Перед деплоем (чтение)

| Проверка | Команда / ожидание | Факт |
|---|---|---|
| Прод и `main` | `ssh prod 'cd /home/user/TG_parser && git log --oneline -1'`; рабочее дерево — `git --no-optional-locks status --short` | |
| Образы | `docker inspect --format "{{.Name}} {{.Image}} {{.State.StartedAt}}" tg_parser tg_parser_mcp tg_parser_bot` — ожидается `5f8397b6f0fb` | |
| Фаза тика | `docker logs --since 2h tg_parser 2>&1 \| grep -F "Incremental pipeline completed"` | |
| База для сравнения | `docker logs --since 72h tg_parser 2>&1 \| grep -E "Phase 2 discover call\|Phase 2 batch"` — последние вызовы до деплоя | |

**Точка отката (запись на хосте — по GO, можно в одном GO с деплоем):**

```bash
ssh prod 'docker tag tg_parser:latest tg_parser:pre-r17-<дата> && docker images tg_parser:pre-r17-<дата> --format "{{.ID}}"'
# ожидается 5f8397b6f0fb — один тег на три сервиса
```

Записать и HEAD хоста до `pull` — он нужен откату промпта (§4).

## 2. Деплой (по GO)

Процедура — [`PRODUCTION_DEPLOYMENT.md`](../../PRODUCTION_DEPLOYMENT.md): пересоздание, не `restart` (BUG-078); `--force-recreate` (BUG-090); бот — под `--profile bot`; `--no-deps`, Postgres не трогать. Пересоздание стирает логи контейнеров и сдвигает фазу тика — дождаться конца текущего тика (`grep -F "Incremental pipeline completed"`).

**`pull` — непосредственно перед build и пересозданием.** `prompts/` смонтирован с хоста: после `pull` старый процесс увидел бы новый YAML при первой загрузке промпта, а кэш `PromptLoader` живёт весь процесс. Окно между `pull` и пересозданием держать коротким и вне тика.

```bash
ssh prod 'cd /home/user/TG_parser && git pull --ff-only'
ssh prod 'cd /home/user/TG_parser && docker compose build tg_parser'
ssh prod 'cd /home/user/TG_parser && docker compose --profile bot up -d --no-deps --force-recreate tg_parser mcp tg_bot'
```

| Шаг | Факт |
|---|---|
| `git pull` | |
| Образ `tg_parser:latest` | |
| Пересоздание, время | |
| Новая фаза тика | |
| Окружение | `docker exec tg_parser env \| grep -E "^(CROSS_CHANNEL_TOPICIZATION\|DISCOVER_CROSS_CHANNEL_CONTEXT)="` — `true` / `false`. Compose подставляет значения `${VAR:-default}` из `.env` хоста, поэтому эта строка — проверка эффективного значения без чтения `.env`; иное значение — стоп и вопрос владельцу |

## 3. Проверка (чтение)

| Проверка | Ожидание | Факт |
|---|---|---|
| Контейнеры | три healthy, образ новый у всех | |
| Первый тик | `failed=0` | |
| Первый вызов discover после деплоя | строка `Phase 2 discover context: … cross_channel_context=off cross_channel_topics=0`; в `Phase 2 discover call` — `cross_channel_topics=0`, `prompt_chars` и `input_tokens` (из `Phase 2 batch`) в пределах прогноза §0 для этого канала; исход без ошибок парсинга | |
| Prometheus | прирост `tg_parser_llm_tokens_total{stage="topicization_discover"}` за вызов совпадает с `input_tokens` из лога | |
| Phase 3 | в тике с discover: связи созданы (`Cross-channel links after topic embed …`) или их ноль по делу; ошибок `_run_cross_channel_linking` нет | |

Если за несколько часов вызова discover не было — записать, что проверка отложена, и закрыть её первым вызовом (по Z1 — в среднем 1,2 вызова в сутки). `trigger_topicization` — write-инструмент, только по отдельному GO.

**Отложенно, через 1–2 недели (чтение, SQL по шаблону `CLAUDE.md`):** число карточек нового промпта и маркеров unassignable (BUG-075) за окно — против установившейся базы v1 (≈ 65 % assigned, ≈ 20 % unassignable, ≈ 15 % new). Заметный рост доли new — сигнал дублей чужих тем; решение — владельцу. Карточки v2 — готовой командой (`metadata_json` — `Text`: нужен `::jsonb`, пустую строку отсекает `NULLIF`; каждая одинарная кавычка SQL записана как `'\''`):

```bash
ssh prod 'docker exec -e PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=120s" tg_parser_postgres psql -X -e -v ON_ERROR_STOP=1 -U tg_parser_user -d tg_parser -c "SELECT count(*) AS v2_cards FROM topic_cards WHERE NULLIF(metadata_json, '\'''\'')::jsonb->>'\''prompt_name'\'' = '\''incremental_discover_v2'\''"'
```

`-e` должен напечатать `SELECT count(*) AS v2_cards FROM topic_cards WHERE NULLIF(metadata_json, '')::jsonb->>'prompt_name' = 'incremental_discover_v2'` — так команда прошла на локальном Postgres 2026-12-04 (те же два слоя shell, `ssh prod` заменён на `bash -c`).

## 4. Откат (по GO)

Полный откат — образ **и** промпт: `prompts/` смонтирован с хоста, старый образ с новым YAML работал бы без запрещающей строки. По порядку:

```bash
# 1. промпт — версия из HEAD хоста до деплоя (§1)
ssh prod 'git -C /home/user/TG_parser checkout <HEAD хоста из §1> -- prompts/incremental_discover.yaml'
# 2. образ
ssh prod 'docker tag tg_parser:pre-r17-<дата> tg_parser:latest'
# 3. пересоздать три сервиса — кэш PromptLoader живёт весь процесс
ssh prod 'cd /home/user/TG_parser && docker compose --profile bot up -d --no-deps --force-recreate tg_parser mcp tg_bot'
```

Новые строки compose старому образу безвредны: `extra="ignore"`, значения совпадают с прежними значениями по умолчанию. **Перед следующим деплоем** вернуть файл: `git -C /home/user/TG_parser checkout HEAD -- prompts/incremental_discover.yaml`, иначе `git pull --ff-only` упадёт на грязном дереве.

Частичный рычаг — `DISCOVER_CROSS_CHANNEL_CONTEXT=true` в `.env` (правка `.env` — по GO) и пересоздание `tg_parser`. Он возвращает чужие темы в промпт, но не запрещающую строку системного промпта: поведение до R17 один в один он не вернёт.
