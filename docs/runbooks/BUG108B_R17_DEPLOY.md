# Runbook — BUG-108 (b): потолок контекста Phase 2 discover (R17)

**Создан:** 2026-12-04 (сессия R17). **Статус: ВЫПОЛНЕНО** по GO владельца; проверка первых вызовов discover пройдена 2026-12-06 (§3), BUG-108 закрыт. Деплой — 2026-12-04 19:39Z, merge `1a63e40` ([PR #466](https://github.com/AlexEfimov/TG_parser/pull/466)), образ `6edc8c699caf` на трёх сервисах. Тики после деплоя проходят с `failed=0`, Phase 3 создаёт связи, отката не было. Первые два вызова discover — `AgeManagment` (2026-12-05 23:40Z) и `Lab4health` (2026-12-06 03:39Z): без чужих тем, 14 810 и 24 987 input-токенов против ~240 тыс. до R17.

**Что деплоили:**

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
| Прод и `main` | `ssh prod 'cd /home/user/TG_parser && git log --oneline -1'`; рабочее дерево — `git --no-optional-locks status --short` | `492d83b` (деплой R19); `git pull --ff-only` прошёл, после него дерево чистое (проверено 2026-12-05) |
| Образы | `docker inspect --format "{{.Name}} {{.Image}} {{.State.StartedAt}}" tg_parser tg_parser_mcp tg_parser_bot` — ожидается `5f8397b6f0fb` | `5f8397b6f0fb` у всех трёх, старт 2026-11-29 21:13:22–23Z, healthy, перезапусков 0 |
| Фаза тика | `docker logs --since 2h tg_parser 2>&1 \| grep -F "Incremental pipeline completed"` | ≈ :14 — 18:14:38Z, 19:14:35Z, оба `succeeded=18, failed=0` |
| База для сравнения | `docker logs --since 72h tg_parser 2>&1 \| grep -E "Phase 2 discover call\|Phase 2 batch"` — последние вызовы до деплоя | последний — `mediamedics`, 2026-12-04 14:14Z: `docs=1 own_topics=262 cross_channel_topics=1204 prompt_chars=634268`, `input_tokens=243378 output_tokens=94`, исход — 1 assigned. В окне есть и вызовы `own_topics=175 / 82` с `cross_channel_topics` 1 290 / 1 382: при любом канале промпт ~630 тыс. символов |

**Точка отката (запись на хосте — по GO, можно в одном GO с деплоем):**

```bash
# запись (по GO)
ssh prod 'docker tag tg_parser:latest tg_parser:pre-r17-<дата>'
# чтение — отдельным вызовом (CLAUDE.md: чтение и запись не смешивать); ожидается 5f8397b6f0fb — один тег на три сервиса
ssh prod 'docker images tg_parser:pre-r17-<дата> --format "{{.ID}}"'
```

Записать и HEAD хоста до `pull` — он нужен откату промпта (§4).

Факт: тег `tg_parser:pre-r17-2026-12-04` → `5f8397b6f0fb`; HEAD хоста до `pull` — `492d83b`. Тег оставлен на хосте до следующего деплоя.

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
| `git pull` | `492d83b..1a63e40`, fast-forward |
| Образ `tg_parser:latest` | `6edc8c699caf` (build ≈ 19:38Z) |
| Пересоздание, время | 2026-12-04 19:39:04–05Z, после тика 19:14Z |
| Новая фаза тика | ≈ :40 (первый тик 20:40:19Z) |
| Окружение | `docker exec tg_parser env \| grep -E "^(CROSS_CHANNEL_TOPICIZATION\|DISCOVER_CROSS_CHANNEL_CONTEXT)="` — `true` / `false`. Compose подставляет значения `${VAR:-default}` из `.env` хоста, поэтому эта строка — проверка эффективного значения без чтения `.env`; иное значение — стоп и вопрос владельцу. **Факт:** `CROSS_CHANNEL_TOPICIZATION=true`, `DISCOVER_CROSS_CHANNEL_CONTEXT=false` |

## 3. Проверка (чтение)

| Проверка | Ожидание | Факт |
|---|---|---|
| Контейнеры | три healthy, образ новый у всех | `6edc8c699caf` у всех трёх, healthy, перезапусков 0; ошибок в логах после старта нет |
| Первый тик | `failed=0` | 20:40:19Z — `succeeded=18, failed=0`, 60,40 с. Следующие 15 тиков (до 11:40Z 2026-12-05) — тоже `failed=0`, 55–92 с |
| Первый вызов discover после деплоя | строка `Phase 2 discover context: … cross_channel_context=off cross_channel_topics=0`; в `Phase 2 discover call` — `cross_channel_topics=0`, `prompt_chars` и `input_tokens` (из `Phase 2 batch`) в пределах прогноза §0 для этого канала; исход без ошибок парсинга | ✅ **2026-12-06.** До 2026-12-05 ≈ 12:00Z (16 тиков) вызовов не было. Первые два: `AgeManagment` 2026-12-05 23:40:08Z — `cross_channel_context=off cross_channel_topics=0`, `own_topics=90 prompt_chars=37260`, `input_tokens=14810 output_tokens=48` (прогноз ~15 тыс.), исход — 1 unassignable; `Lab4health` 2026-12-06 03:39:39Z — `off` / `0`, `own_topics=176 prompt_chars=61080`, `input_tokens=24987 output_tokens=94` (канала нет в §0; по коэффициенту 2,625 — ~24,1 тыс.), исход — 1 assigned. Ошибок парсинга и `LLM call failed` нет; новых тем ни один вызов не создал |
| Prometheus | прирост `tg_parser_llm_tokens_total{stage="topicization_discover"}` за вызов совпадает с `input_tokens` из лога | ✅ На `api` — 39 797 prompt / 142 completion (2026-12-06 19:06Z): ровно 14 810 + 24 987 и 48 + 94. На `mcp` и `bot` — 0. По каждому вызову (запросы `query` с `time`, сняты 2026-12-08): 2026-12-05 23:30Z — 0 / 0, 2026-12-06 01:00Z — 14 810 / 48 (прирост за `AgeManagment`), 19:06Z — 39 797 / 142 (прирост за `Lab4health` — 24 987 / 94); других вызовов discover в окне не было |
| Phase 3 | в тике с discover: связи созданы (`Cross-channel links after topic embed …`) или их ноль по делу; ошибок `_run_cross_channel_linking` нет | ✅ Тики с discover — 23:40:22Z и 03:40:21Z, оба `succeeded=18, failed=0`, ошибок `Topic embedding failed` и линковки нет. У `AgeManagment` — `Incremental topicization …: phase1=0, phase2_assign=0` (23:40:10Z): тронутых тем нет, строки `Phase 3:` в тике нет — Phase 3 не запускалась по делу. У `Lab4health` — `phase2_assign=1`, документ назначен в существующую тему; Phase 3 запустилась: `Phase 3: no cross-channel links above threshold 0.32` (03:39:45Z) — ноль связей по делу. Запуск Phase 3 виден по строкам `Phase 3: no cross-channel links above threshold …` / `Phase 3: created …` из `_run_cross_channel_linking`; строка планировщика `Cross-channel links after topic embed …` пишется только при ненулевом числе. Отложенный путь планировщика при ручке `false` работает: `Cross-channel links after topic embed` — 2026-12-05: `Lab4health` 86 (03:40Z), `genotek` 4 и `mediamedics` 25 (04:40Z), `foodf4thought` 23 (08:40Z), `profendocrinologist` 4 и `tgnikitin` 10 (11:40Z), `mediamedics` 7 (14:40Z); 2026-12-06: `profendocrinologist` 5 (08:40Z); тики `failed=0`, ошибок `_run_cross_channel_linking` нет |

Если за несколько часов вызова discover не было — записать, что проверка отложена, и закрыть её первым вызовом (по Z1 — в среднем 1,2 вызова в сутки). `trigger_topicization` — write-инструмент, только по отдельному GO.

**Условие закрытия BUG-108 (2026-12-05).** Первый вызов discover после деплоя проходит три строки таблицы выше: оба лога с `off` / `0`, `prompt_chars` и `input_tokens` в пределах §0 для своего канала, исход без ошибок парсинга, прирост Prometheus равен `input_tokens`, в том же тике Phase 3 без ошибок. Факты вызова дописываются сюда, BUG-108 закрывается тем же docs-коммитом. Если вызов не укладывается в прогноз — к владельцу, откат по §4.

**Выполнено 2026-12-06:** первый вызов (`AgeManagment`) прошёл условие целиком, включая прогноз §0 и прирост Prometheus за вызов (сверен 2026-12-08 по истории счётчика); второй (`Lab4health`) — всё, кроме сравнения с §0: прогноза для канала там нет, а оценка ~24,1 тыс. посчитана из фактического `prompt_chars` и проверяет только коэффициент символов на токен. BUG-108 — `resolved`.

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
