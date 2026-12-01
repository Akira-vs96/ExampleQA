# СРО 12 — порядок показа

Воспроизводимые проверки запускаются из корня проекта:

```bash
npm run report:sro12
```

В терминале появятся результаты `before` и `after`. Перед исправлением внутренний endpoint раскрывает demo-secret, произвольный URL маршрутизируется, учетные заголовки и поддельный IP доходят до backend, защитных headers нет. После исправления ожидаются: 403 для internal endpoint, 400 при попытке задать `target`, отсутствие Authorization/Cookie, X-Forwarded-For равен адресу TCP peer `127.0.0.1`, защитные headers присутствуют.

Все запросы ограничены синтетическим сервисом на localhost. Таблица результата: [results/SUMMARY.md](results/SUMMARY.md); подробные значения: [results/summary.json](results/summary.json). Скрипт также создает Word-отчет `word_reports/Абинсериков Нурасыл АЖ-41 QA СРО-12.docx`.

## Показ через ZAP

### Полный Web UI ZAP в браузере

```bash
npm run zap:sro12:ui
```

Откройте <http://127.0.0.1:8092/zap>. В **Quick Start → Automated Scan** укажите `http://proxy-after:8080` и нажмите **Attack**. Для запроса через ZAP из Firefox/Chrome задайте HTTP proxy `127.0.0.1:8093`, затем откройте `http://127.0.0.1:8080/` (after) или `http://127.0.0.1:8081/` (before).

Остановить контейнеры и освободить порты:

```bash
npm run zap:sro12:ui:down
```

### Фоновый baseline scan и JSON evidence

```bash
docker compose -f sro12/docker-compose.yml --profile scan up --build --abort-on-container-exit
npm run report:sro12
```

Baseline scan не показывает окно. Для него JSON сохраняется в `sro12/results/zap-after.json`.
