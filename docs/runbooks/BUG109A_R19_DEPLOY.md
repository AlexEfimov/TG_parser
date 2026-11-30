# Runbook — BUG-109 (a): элементы темы порциями (R19)

**Создан:** 2026-11-28 (сессия R19). **Статус: ВЫПОЛНЕНО** по GO владельца. Деплой — 2026-11-29 21:13Z, merge `492d83b` ([PR #463](https://github.com/AlexEfimov/TG_parser/pull/463)), образ `5f8397b6f0fb` на трёх сервисах. Проверка через прод-MCP пройдена, отката не было. BUG-109 (a) закрыт.

**Что деплоили:**

- MCP `get_topic_details` отдаёт элементы бандла порциями: `offset` / `limit`, по умолчанию 25, граница 50 (больше — урезается); новые поля `items_count`, `has_more`, `offset`, `limit`, `pagination_pending`. Порядок — ключ TR-63 (якоря, score по убыванию, `source_ref`);
- ресурс `tgparser://topics/{topic_id}` — первая порция с признаком продолжения;
- HTTP `GET /api/v1/topics/{id}/bundle` — порции (`limit` больше 50 → 422), бандл без карточки — 404 для всех;
- бот перестал сериализовать элементы ради `items_count`; ответ бота не меняется;
- три пути записи бандла сортируют общим ключом `bundle_item_sort_key` (поведение не меняется).

Подробности и решения — [BUG-109](../notes/BUG_LOG.md), строка «R19: замер и решения (a)».

**Не docs-only:** изменился код всех трёх процессов (`tg_parser`, `mcp`, `tg_bot`). Миграции **не было**, `.env` и compose **не менялись**, данные бандлов не трогались.

---

## 0. Решения владельца и замер (2026-11-28)

| № | Решение |
|---|---|
| 1 | Порция по умолчанию **25**, граница **50**, константы в коде (`TOPIC_ITEMS_DEFAULT_LIMIT` / `TOPIC_ITEMS_MAX_LIMIT`, `tg_parser/utils/pagination.py`) |
| 2 | Аргументы `offset` / `limit`; `get_topic_details` — вне `_PAGINATED_READ_TOOLS`, с комментарием-исключением и тестом |
| 3 | Ресурс — первая порция, `items_count`, `has_more`, `pagination_pending` на инструмент |
| 4 | `/bundle` без карточки → 404 для всех; на проде таких бандлов 0 |
| 5 | REST выше границы → 422, MCP урезает до границы |

**Замер** (FastMCP `call_tool`, длина текстового блока в символах; порог Claude Code — 50 000):

| Сценарий | `main`: 25 / 50 / 100 / 200 элементов (до R19) | Новый код: без аргументов | Новый код: `limit=50` |
|---|---|---|---|
| Форма `14072` | — | 19 753 | 28 426 |
| Худший случай (максимумы прода) | 28 905 / 38 953 / 59 048 / 99 238 | 29 240 | 39 288 |

## 1. Перед деплоем (чтение)

| Проверка | Команда / ожидание | Факт |
|---|---|---|
| Прод и `main` | `ssh prod 'cd /home/user/TG_parser && git log --oneline -1'` | `26dd811` (merge PR #459, R16); рабочее дерево на хосте чистое |
| Образы | `docker inspect --format "{{.Name}} {{.Image}} {{.State.StartedAt}}" tg_parser tg_parser_mcp tg_parser_bot` — ожидается `d90debb1ebb9` | `d90debb1ebb9` у всех трёх, healthy, `StartedAt` 2026-11-26 06:31:48Z |
| Фаза тика | `docker logs --since 2h tg_parser 2>&1 \| grep -F "Incremental pipeline completed"` | старт ≈ :32:45, конец 19:33:59Z и 20:33:43Z, `failed=0`; окно до 21:32Z |

**Точка отката (запись на хосте — по GO):**

```bash
ssh prod 'docker tag tg_parser:latest tg_parser:pre-r19-<дата> && docker images tg_parser:pre-r19-<дата> --format "{{.ID}}"'
# ожидается d90debb1ebb9 — один тег на три сервиса
```

Факт: тег `tg_parser:pre-r19-2026-11-29` → `d90debb1ebb9` (2026-11-29 ≈21:06Z). Тег оставлен на хосте до следующего деплоя.

## 2. Деплой (по GO)

Процедура — [`PRODUCTION_DEPLOYMENT.md`](../../PRODUCTION_DEPLOYMENT.md): пересоздание, не `restart` (BUG-078); `--force-recreate` (BUG-090); бот — под `--profile bot`; `--no-deps`, Postgres не трогать. Пересоздание стирает логи контейнеров и сдвигает фазу тика на «старт плюс интервал» — дождаться конца текущего тика (`grep -F "Incremental pipeline completed"`).

```bash
ssh prod 'cd /home/user/TG_parser && git pull --ff-only'
ssh prod 'cd /home/user/TG_parser && docker compose build tg_parser'
ssh prod 'cd /home/user/TG_parser && docker compose --profile bot up -d --no-deps --force-recreate tg_parser mcp tg_bot'
```

| Шаг | Факт |
|---|---|
| `git pull` | `26dd811..492d83b`, fast-forward; из кода — только изменения R19, остальное — документы |
| Образ `tg_parser:latest` | `5f8397b6f0fb` (сборка ≈21:08Z) |
| Пересоздание, время | 21:13:22–21:13:24Z, после конца тика 20:33:43Z; `tg_parser`, `tg_parser_mcp`, `tg_parser_bot` — `5f8397b6f0fb`, healthy |
| Новая фаза тика | ≈ :14 (первый тик закончился 22:14:37Z) |

## 3. Проверка (чтение)

| Проверка | Ожидание | Факт |
|---|---|---|
| Контейнеры | три healthy, образ новый у всех | три healthy на `5f8397b6f0fb`, `RestartCount=0` (снято 2026-11-30 ≈06:20Z); в логах трёх контейнеров за 15 мин после старта нет `error` / `traceback` / `exception` |
| Первый тик | `failed=0` | 22:14:37Z: `succeeded=18, failed=0, degraded=0`, 59.42 s. Следующие 8 тиков до 06:15Z — тоже `failed=0`, 57–88 s |
| Прод-MCP `get_topic_details("topic:tg:mediamedics:post:14072")` | ответ принят клиентом; `items_count` полный (1 067 или текущее); в `items` 25, первыми якоря | ответ принят клиентом; `items_count=1070`, в `items` 25: три якоря (0.95 / 0.9 / 0.88), затем supporting по score по убыванию, при равном score — по `source_ref`; `has_more=true`, `pagination_pending.args = {topic_id, workspace_id: null, offset: 25, limit: 25}` |
| Следующая порция по `pagination_pending.args` | не пересекается с первой | `offset=25` → следующие 25: первая порция кончилась на 0.85 `…:12822`, вторая начинается с 0.85 `…:1827` — продолжение порядка `source_ref`; подсказка → `offset=50` |
| Маленькая тема (`items_count` < 25 по прод-`list_topics`) | все элементы, `has_more=false`, без `pagination_pending` | `topic:tg:tgnikitin:post:2712` (7 элементов): все 7, якорь первым, `has_more=false`, `pagination_pending=null` |
| HTTP `/bundle` | на проде не проверяется (API-ключ из `.env` не читаем); покрыт тестами | — |

**Наблюдение — кэш схемы у клиента.** Claude Code держал в кэше старую схему `get_topic_details` без `offset` / `limit`, но вызов с ними прошёл. Клиенту, который проверяет аргументы по кэшированной схеме (например, коннектор ChatGPT), нужно обновить список инструментов — см. `CHANGELOG.md`.

**Размер полного ответа.** По замеру полный ответ (текст плюс `structuredContent`) в худшем случае — 57 034 символа по умолчанию, больше порога 50 000. Ответ по `14072` клиент принял целиком: он пришёл в контекст агента, а не путём к файлу. Точная длина этого ответа не замерялась, а `14072` легче худшего случая (форма `14072` — 19 753 символа текстового блока против 29 240). Поэтому вопрос, укладывается ли в порог полный ответ худшего случая, этой проверкой не закрыт.

## 4. Откат (по GO)

Не сошлось — три сервиса разом на тег §1:

```bash
ssh prod 'docker tag tg_parser:pre-r19-<дата> tg_parser:latest'
ssh prod 'cd /home/user/TG_parser && docker compose --profile bot up -d --no-deps --force-recreate tg_parser mcp tg_bot'
```

Факт: не понадобился.
