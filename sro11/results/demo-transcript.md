# Ручная демонстрация запуска СРО 11/12

Дата: 25.11.2026. Оба варианта работали локально на `127.0.0.1`; тестовый секрет и заголовки синтетические.

## Ошибочный вариант

Запуск: `npm run sro11:before`.

```text
before proxy: http://127.0.0.1:8080
Uvicorn running on http://127.0.0.1:8091  # synthetic upstream
Uvicorn running on http://127.0.0.1:8080  # proxy
```

Проверка `GET /proxy/internal/secret?target=http://127.0.0.1:8091/internal/secret`:

```http
HTTP/1.1 200 OK
{"training_secret":"SRO_DEMO_ONLY_INTERNAL_VALUE"}
```

Backend также получил `Authorization: Bearer demo-only` и поддельный `X-Forwarded-For: 203.0.113.77`.

## Исправленный вариант

После остановки ошибочного сервера запуск: `npm run sro11`.

```text
after proxy: http://127.0.0.1:8080
Uvicorn running on http://127.0.0.1:8091  # synthetic upstream
Uvicorn running on http://127.0.0.1:8080  # proxy
```

Повторный internal запрос вернул `HTTP/1.1 403 Forbidden` с `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, CSP, `Referrer-Policy` и `Cache-Control: no-store`. `/proxy/api/inspect` вернул:

```json
{"authorization":null,"cookie":null,"x_forwarded_for":"127.0.0.1"}
```

## Автоматические отчеты

- `npm run report:sro11` — 8 Locust профилей для `before/after` и 10/50/100/200 VU; фактический вывод находится в [SUMMARY.md](SUMMARY.md) и соседних CSV/log файлах.
- `npm run report:sro12` — 5 security-сравнений; все PASS после исправления. Результат: [СРО 12 SUMMARY](../../sro12/results/SUMMARY.md).
