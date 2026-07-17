# PROMPT_LOG — Лабораторная работа №11

**Студент:** Сергейчева Анастасия Сергеевна
**Группа:** 221331
**Вариант:** 4 — Контейнеризация мультиязычных приложений

Задания выбраны по таблице индивидуальных вариантов (строка 4): Средн.1 =
задание 4 (сравнение размеров образов), Средн.2 = задание 6 (сеть между
контейнерами), Средн.3 = задание 8 (healthcheck). Повышенная сложность не
выполнялась.

Окружение: Windows 11 + Docker Desktop (Docker 29.3.1, compose v5.1.1),
Go 1.26.1, Rust 1.94.0, Python 3.14.0.

---

## Подготовка — три сервиса и Dockerfile'ы

Для заданий 4/6/8 нужна база: три контейнеризуемых сервиса. Спроектировала их
намеренно минимальными (только `/health` и `/info`), чтобы фокус был на Docker,
а не на прикладной логике.

### Промпт

```
Напиши три крошечных HTTP-сервиса для лабы по контейнеризации:
- go-service: net/http, GET /health и /info, порт из PORT, graceful shutdown,
  плюс флаг -healthcheck (self-probe: GET localhost/health, exit 0/1).
- rust-service: tiny_http, чистая функция route(method,path)->(status,body)
  для юнит-тестов, флаг --healthcheck (raw TcpStream, без HTTP-клиента).
- python-service: FastAPI, /health, /info и /aggregate (зовёт go и rust).
Многоэтапные Dockerfile: Go → scratch (CGO_ENABLED=0), Rust → debian-slim,
Python → python:3.12-slim. Всё non-root.
```

**Ответ ИИ:** сгенерировал три сервиса, юнит-тесты (Go httptest, Rust `route()`,
Python TestClient) и три Dockerfile.

**Что исправила:**

1. **Self-probe вместо curl.** Сразу заложила healthcheck как флаг бинаря
   (`-healthcheck` / `--healthcheck`), а не через curl — потому что в scratch и
   slim образах curl нет, а ставить его ради healthcheck раздуло бы образ.
   Rust-проба сделана на голом `TcpStream` (сырой `GET /health HTTP/1.0`), чтобы
   не тянуть HTTP-клиент в зависимости.
2. **Non-root в scratch.** Поставила числовой `USER 10001:10001` — числовой UID
   работает даже без `/etc/passwd`, которого в scratch нет.
3. **Директиву HEALTHCHECK убрала из Dockerfile'ов на этом шаге** — чтобы задание
   8 было атомарным (healthcheck добавляется отдельно в compose). Возможность
   self-probe в коде осталась, но без директивы она бездействует.

Юнит-тесты: go-service — `ok`, rust-service — 4/4, python-service — 3/3.

---

## Задание 4 — сборка образов и сравнение размеров

### Промпт

```
Напиши scripts/compare_sizes.py: собирает три образа (docker build с тегами
lab11/go-service и т.д.), читает размер через docker image inspect --format
{{.Size}}, печатает отсортированную таблицу в МБ и вывод про минимальный/
максимальный и отношение. Если демон недоступен — понятное сообщение и код 2.
```

**Ответ ИИ:** сгенерировал скрипт с `docker_available()`, `build()`,
`image_size_bytes()` и печатью таблицы.

**Что исправила:** первый прогон упал с `UnicodeEncodeError` — в итоговой строке
стоял символ `×` (`\xd7`), а консоль Windows в кодировке cp1251 его не кодирует.
Заменила `×` на ASCII-`x`. Мелочь, но скрипт падал на последней строке уже после
сборки образов. Урок: вывод скриптов держать в ASCII, если они гоняются в разных
консолях.

### Аудит задания 4

Прогон реальный, образы собраны:

| образ | база | размер |
|---|---|---:|
| lab11/go-service | scratch | **2.8 MB** |
| lab11/rust-service | debian-slim | 28.5 MB |
| lab11/python-service | python:3.12-slim | 48.8 MB |

Отношение крайних — ~17×. Многоэтапная сборка: Go статический
(`CGO_ENABLED=0`, `-ldflags="-s -w"`, `ARG TARGETARCH` для multi-arch) →
`scratch`; Rust с кэш-слоем зависимостей + `strip/opt-z/lto` → `debian-slim`;
Python с кэшированием `pip` слоя. Ошибки в скрипте обрабатываются (сборка/inspect
→ `RuntimeError`), нет `bare except`. Баг с кодировкой исправлен до коммита.

---

## Задание 6 — сеть между контейнерами

### Промпт

```
Напиши docker-compose.yml: три сервиса на общей bridge-сети lab11net.
python-service получает GO_URL=http://go-service:8080 и
RUST_URL=http://rust-service:8081 (обращение по именам сервисов), порт 8000
наружу. /aggregate опрашивает /health у обоих и сообщает reachable. Напиши
docker-gated интеграционный тест: поднять compose, дёрнуть /aggregate, убедиться
что оба апстрима достижимы; скипнуть, если Docker недоступен.
```

**Ответ ИИ:** сгенерировал compose с сетью `lab11net`, `/aggregate` в `app.py` и
фикстуру `compose_stack` (поднимает стек, ждёт готовности, гасит в teardown).

**Что исправила:** `/aggregate` читает `GO_URL`/`RUST_URL` через функцию
`_upstreams()` на каждый вызов, а не при импорте — чтобы тесты и compose могли
переопределять адреса. Ошибки апстрима ловятся точечно (`httpx.HTTPError`):
сервис не падает, а помечает upstream как `reachable: false`.

### Аудит задания 6

Проверено вживую: `docker compose up` → `GET /aggregate` →
`all_upstreams_ok: true`, go и rust достижимы по именам сервисов (тест
`test_task_6_network`). Фикстура гасит стек (`docker compose down -v`) в
teardown — контейнеры и сеть не текут. Нет `bare except`; деградация мягкая.

---

## Задание 8 — healthcheck для каждого сервиса

### Промпт

```
Добавь в docker-compose.yml healthcheck каждому сервису: go — ["CMD",
"/server","-healthcheck"], rust — ["CMD","rust-service","--healthcheck"],
python — inline urllib-проба на /health. interval 10s, retries 3, start_period.
python-service должен ждать go и rust через depends_on condition:
service_healthy. Напиши docker-gated тест: docker compose ps показывает healthy
у всех трёх.
```

**Ответ ИИ:** сгенерировал `healthcheck`-блоки и `depends_on: condition:
service_healthy`, а также тест `test_task_8_health`, читающий `docker compose ps
--format json`.

**Что исправила:** тест сделала устойчивым — не проверяет статус одномоментно, а
опрашивает `docker compose ps` в цикле до ~90 c, потому что healthcheck
переходит в `healthy` не сразу (первая проба после `interval`). Парсинг вывода
поддерживает и JSON-массив, и NDJSON (разные версии compose).

### Аудит задания 8

Проверено вживую: все три сервиса переходят в `healthy`, `python-service`
поднимается только после go и rust (тест `test_task_8_health`, ~22 c на весь
стек). Healthcheck без `curl` — через self-probe бинари (scratch/slim не
содержат curl). Ошибок Go проверены; проба Rust на `TcpStream` закрывает
соединение по выходу из области видимости.

---

## Общие наблюдения по работе с ИИ

1. **Docker-движок сам не поднялся — это съело время.** WSL-дистро
   `docker-desktop` был в статусе `Stopped`, и Docker Desktop долго не запускал
   Linux-движок (pipe `dockerDesktopLinuxEngine` отсутствовал). Пока движок
   поднимался, написала весь код, Dockerfile'ы, compose и тесты — так что, как
   только демон ответил, вся Docker-верификация прошла сразу.

2. **scratch и slim не содержат curl/shell.** Healthcheck нельзя делать через
   `curl` — либо ставить его (и убивать смысл образа в 2.8 MB), либо
   self-probe самим бинарём. Выбрала self-probe: Go/Rust умеют `-healthcheck`,
   Python пробит через inline `urllib`.

3. **Non-root в scratch — числовой UID.** `USER 10001:10001` работает без
   `/etc/passwd`, которого в scratch просто нет.

4. **Реальная compose-интеграция ловит то, что юнит-тесты не видят.**
   Резолв по именам сервисов, порядок старта через `service_healthy`, сама
   отработка healthcheck — всё это проверяется только на поднятом стеке.

5. **Кодировка консоли Windows.** Символ `×` в выводе скрипта уронил его на
   cp1251-консоли (`UnicodeEncodeError`). Держу вывод скриптов в ASCII.
