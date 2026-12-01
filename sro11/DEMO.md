# СРО 11 — порядок показа

Откройте два терминала в корне проекта. Серверы привязаны к `127.0.0.1`; перед каждым новым вариантом остановите предыдущий через `Ctrl+C`.

## 1. Показать ошибочный прокси

Терминал 1:

```bash
npm run sro11:before
```

Терминал 2:

```bash
curl http://127.0.0.1:8080/health
curl -G --data-urlencode 'target=http://127.0.0.1:8091/internal/secret' \
  http://127.0.0.1:8080/proxy/internal/secret
curl -G --data-urlencode 'target=http://127.0.0.1:8091/api/inspect' \
  -H 'Authorization: Bearer demo-only' \
  -H 'X-Forwarded-For: 203.0.113.77' \
  http://127.0.0.1:8080/proxy/api/inspect
```

Ожидаемое наблюдение: `/internal/secret` возвращает `SRO_DEMO_ONLY_INTERNAL_VALUE`; backend также видит `Authorization` и подставленный X-Forwarded-For. Используются только синтетические данные.

## 2. Показать исправленный прокси

Остановите первый вариант в терминале 1 и запустите:

```bash
npm run sro11
```

Повторите из терминала 2:

```bash
curl -i -G --data-urlencode 'target=http://127.0.0.1:8091/internal/secret' \
  http://127.0.0.1:8080/proxy/internal/secret
curl -G \
  -H 'Authorization: Bearer demo-only' \
  -H 'X-Forwarded-For: 203.0.113.77' \
  http://127.0.0.1:8080/proxy/api/inspect
```

Исправленный вариант отвечает `403` для internal path, не принимает параметр `target`, не передает Authorization и сам назначает X-Forwarded-For. В ответах видны CSP, `nosniff`, `DENY`, `no-referrer` и `no-store`.

## 3. Выполнить нагрузочную демонстрацию и сохранить отчет

Можно остановить ручной сервер, затем из корня:

```bash
npm run report:sro11
```

Команда сама поднимет оба варианта, выполнит профили 10/50/100/200 VU, покажет Average/p95/RPS/error rate и остановит серверы. Итоговые файлы: [results/SUMMARY.md](results/SUMMARY.md), CSV/логи в `results/` и Word-отчет `word_reports/Абинсериков Нурасыл АЖ-41 QA СРО-11.docx`.
