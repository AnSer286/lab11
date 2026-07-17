# Лабораторная работа № 11 — Контейнеризация мультиязычных приложений

- **Студент:** Сергейчева Анастасия Сергеевна
- **Группа:** 221331
- **Вариант:** 4
- **Сложность:** средняя

## Выполненные задания

По таблице индивидуальных вариантов (строка 4): Средн.1 = задание 4, Средн.2 =
задание 6, Средн.3 = задание 8. Повышенная сложность не выполнялась.

| № | Что сделано |
|---|-------------|
| 4 | Собраны образы трёх сервисов и сравнены их размеры |
| 6 | Настроена сеть между контейнерами (общая bridge-сеть, обращение по именам) |
| 8 | Добавлен healthcheck для каждого сервиса |

Для заданий 4/6/8 в качестве основы сделаны три сервиса (Go, Rust, Python) с
многоэтапными Dockerfile и `docker-compose.yml`.

## Структура

```
mitp/lab11/
├── go-service/          # Go (net/http), собирается в scratch
│   ├── main.go, server.go, server_test.go, go.mod
│   └── Dockerfile       # многоэтапный, финал — scratch
├── rust-service/        # Rust (tiny_http), финал — debian-slim
│   ├── src/main.rs, Cargo.toml
│   └── Dockerfile       # многоэтапный, кэш зависимостей
├── python-service/      # FastAPI, /aggregate зовёт go и rust
│   ├── app.py, requirements.txt, test_app.py
│   └── Dockerfile       # python:3.12-slim
├── docker-compose.yml   # общая сеть + healthcheck (задания 6, 8)
├── scripts/
│   └── compare_sizes.py # задание 4
├── tests/               # docker-gated интеграция (сеть + healthcheck)
└── .gitignore / .gitattributes
```

Каждый сервис отдаёт `GET /health` и `GET /info`; `python-service` дополнительно
`GET /aggregate` — опрашивает `/health` у go и rust по сети Docker.

## Требования

- Docker Engine + `docker compose` (v2/v5)
- Для локального прогона юнит-тестов: Go 1.26+, Rust 1.94+, Python 3.9+ с
  `fastapi`, `uvicorn`, `httpx`, `pytest`

## Сборка и запуск

### Задание 6 и 8 — поднять весь стек

```bash
docker compose up -d --build
docker compose ps            # STATUS должен быть healthy у всех трёх
curl -s http://localhost:8000/aggregate
# {"service":"python","all_upstreams_ok":true,"upstreams":{"go":{...},"rust":{...}}}
docker compose down -v
```

`python-service` стартует только после того, как go и rust стали `healthy`
(`depends_on: condition: service_healthy`). Обращение `python → go/rust` идёт по
именам сервисов в общей сети `lab11net` (задание 6). Healthcheck у go и rust —
через self-probe бинарь (`/server -healthcheck`, `rust-service --healthcheck`),
поэтому работает даже в scratch/slim без `curl`; у python — inline-проба на
`urllib` (задание 8).

### Задание 4 — сравнить размеры образов

```bash
python scripts/compare_sizes.py
```

Результат замера (этой машины):

```
image                      size (MB)
------------------------------------
lab11/go-service                 2.8
lab11/rust-service              28.5
lab11/python-service            48.8

Smallest: lab11/go-service (2.8 MB); largest: lab11/python-service (48.8 MB); ratio x17.5.
```

Выводы: статическая сборка Go в `scratch` даёт минимальный образ (2.8 MB); Rust в
`debian-slim` — средний (28.5 MB); Python со `slim`-базой и зависимостями —
крупнейший (48.8 MB). Разница между крайними — ~17×.

## Тесты

```bash
# Юнит-тесты сервисов (без Docker)
cd go-service && go test ./...
cd rust-service && cargo test
cd python-service && python -m pytest test_app.py

# Docker-интеграция (сеть + healthcheck). Пропускается, если демон недоступен.
python -m pytest tests/ -v
```

Итог: go-service — `ok`; rust-service — 4 теста; python-service — 3 теста;
интеграция — 2 теста (сеть между контейнерами + все сервисы healthy), проходят
при запущенном Docker.
