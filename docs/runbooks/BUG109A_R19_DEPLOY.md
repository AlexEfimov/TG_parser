# Runbook — BUG-109 (a): элементы темы порциями (R19)

**Создан:** 2026-11-28 (сессия R19). **Статус: ЧЕРНОВИК** — деплой не выполнялся; колонки «Факт» заполняются по ходу деплоя, только по GO владельца.

**Что деплоим:**

- MCP `get_topic_details` отдаёт элементы бандла порциями: `offset` / `limit`, по умолчанию 25, граница 50 (больше — урезается); новые поля `items_count`, `has_more`, `offset`, `limit`, `pagination_pending`. Порядок — ключ TR-63 (якоря, score по убыванию, `source_ref`);
- ресурс `tgparser://topics/{topic_id}` — первая порция с признаком продолжения;
- HTTP `GET /api/v1/topics/{id}/bundle` — порции (`limit` больше 50 → 422), бандл без карточки — 404 для всех;
- бот перестал сериализовать элементы ради `items_count`; ответ бота не меняется;
- три пути записи бандла сортируют общим ключом `bundle_item_sort_key` (поведение не меняется).

Подробности и решения — [BUG-109](../notes/BUG_LOG.md), строка «R19: замер и решения (a)».

**Не docs-only:** меняется код всех трёх процессов (`tg_parser`, `mcp`, `tg_bot`). Миграции **нет**, `.env` **не меняется**, compose не меняется, данные бандлов не трогаются.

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
| Прод и `main` | `ssh prod 'cd /home/user/TG_parser && git log --oneline -1'` | |
| Образы | `docker inspect --format "{{.Name}} {{.Image}} {{.State.StartedAt}}" tg_parser tg_parser_mcp tg_parser_bot` — ожидается `d90debb1ebb9` | |
| Фаза тика | `docker logs --since 2h tg_parser 2>&1 \| grep -F "Incremental pipeline completed"` | |

**Точка отката (запись на хосте — по GO):**

```bash
ssh prod 'docker tag tg_parser:latest tg_parser:pre-r19-<дата> && docker images tg_parser:pre-r19-<дата> --format "{{.ID}}"'
# ожидается d90debb1ebb9 — один тег на три сервиса
```

Факт: —

## 2. Деплой (по GO)

Процедура — [`PRODUCTION_DEPLOYMENT.md`](../../PRODUCTION_DEPLOYMENT.md): пересоздание, не `restart` (BUG-078); `--force-recreate` (BUG-090); бот — под `--profile bot`; `--no-deps`, Postgres не трогать. Пересоздание стирает логи контейнеров и сдвигает фазу тика на «старт плюс интервал» — дождаться конца текущего тика (`grep -F "Incremental pipeline completed"`).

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

## 3. Проверка (чтение)

| Проверка | Ожидание | Факт |
|---|---|---|
| Контейнеры | три healthy, образ новый у всех | |
| Первый тик | `failed=0` | |
| Прод-MCP `get_topic_details("topic:tg:mediamedics:post:14072")` | ответ принят клиентом; `items_count` полный (1 067 или текущее); в `items` 25, первыми якоря | |
| Следующая порция по `pagination_pending.args` | не пересекается с первой | |
| Маленькая тема (`items_count` < 25 по прод-`list_topics`) | все элементы, `has_more=false`, без `pagination_pending` | |
| HTTP `/bundle` | на проде не проверяется (API-ключ из `.env` не читаем); покрыт тестами | — |

## 4. Откат (по GO)

Не сошлось — три сервиса разом на тег §1:

```bash
ssh prod 'docker tag tg_parser:pre-r19-<дата> tg_parser:latest'
ssh prod 'cd /home/user/TG_parser && docker compose --profile bot up -d --no-deps --force-recreate tg_parser mcp tg_bot'
```

Факт: —
