# СРО 12 — безопасность прокси-сервера

Проверяется тот же локальный reverse proxy, что и в СРО 11. `before` содержит учебные уязвимости, `after` исправляет их. В качестве upstream используется синтетическая служба со специальным тестовым endpoint `/internal/secret`; реальных секретов и внешних целей нет.

Команды показа и ожидаемые результаты приведены в [DEMO.md](DEMO.md).

## Что подготовлено

- Исполняемые проверки до/после для SSRF, выбора upstream, утечки Authorization/Cookie, подмены X-Forwarded-For и security headers.
- [Docker Compose](docker-compose.yml) с двумя изолированными вариантами прокси, backend и профилем OWASP ZAP.
- Команды для ZAP, браузерного intercept proxy, Nmap, Snyk и SonarQube.
- JSON evidence, сводная таблица и отчет.
- Скриншот security findings: [PNG](results/screenshots/sro12-report.png). Отдельный Word-файл с изображениями обеих СРО создается через `npm run screenshots:sro`.

## Запуск локальных проверок

Из корня репозитория:

```bash
npm run report:sro12
```

Исполняются только HTTP запросы к временным серверам на `127.0.0.1`; скрипт не подключается к внешним хостам.

## OWASP ZAP через Docker

Если Docker Engine запущен:

```bash
docker compose -f sro12/docker-compose.yml --profile scan up --build --abort-on-container-exit
docker compose -f sro12/docker-compose.yml down
npm run report:sro12
```

Базовый passive scan запускается против исправленного контейнера `proxy-after`; JSON файл сохраняется в `sro12/results/zap-after.json`, а консольный журнал — в `zap-docker.log`. Последняя команда добавляет результаты ZAP в общий Markdown/Word отчет. Фактический запуск: 67 правил PASS, 0 FAIL-NEW, 1 informational WARN-NEW по `Cache-Control: no-store`. Для сравнения замените target `proxy-after` на `proxy-before` и имя файла на `zap-before.json`. Активный scan и проверка внешней сети в этой работе не используются.

## Показать полноценный ZAP Web UI

Профиль `scan` выше запускает ZAP без окна и завершает работу после baseline-сканирования. Чтобы показать сам интерфейс ZAP в браузере, поднимите отдельный профиль:

```bash
npm run zap:sro12:ui
```

Откройте **http://127.0.0.1:8092/zap**. Это WebSwing-интерфейс ZAP Desktop в браузере. В ZAP выберите **Quick Start → Automated Scan**, укажите `http://proxy-after:8080` и нажмите **Attack**. Адрес `proxy-after` доступен ZAP внутри Docker-сети Compose.

Для перехвата запросов обычного браузера задайте в настройках браузера HTTP proxy `127.0.0.1`, порт `8093`; затем откройте прокси-приложение по `http://127.0.0.1:8080/` (after) или `http://127.0.0.1:8081/` (before). Для HTTP сертификат не требуется. Остановить Web UI и связанные контейнеры:

```bash
npm run zap:sro12:ui:down
```

Порты Web UI `8092` и intercept proxy `8093` выбраны отдельно от приложения на `8080/8081`. Официальный Docker-образ ZAP поддерживает запуск `zap-webswing.sh` и открытие Desktop UI через `/zap`.

## OWASP ZAP как браузерный proxy

Запустите локальный ZAP Desktop, в настройках Network → Local Servers/Proxies оставьте bind address `127.0.0.1`, port `8090`. В Firefox/Chrome укажите HTTP proxy `127.0.0.1:8090`; откройте исправленный прокси `http://127.0.0.1:8080/`. В ZAP появятся браузерные запросы и ответы. Для HTTPS нужно установить CA сертификат ZAP только в отдельный учебный профиль браузера. Не вводите реальные пароли и не включайте перехват трафика за пределами учебного окружения. В Uvicorn отключите безусловное доверие proxy headers (`--no-proxy-headers`); если перед приложением стоит доверенный load balancer, задайте только его адрес в `--forwarded-allow-ips`.

## Дополнительные инструменты

При наличии инструментов и только после запуска Compose:

```bash
nmap -sV -p 8080,8081 127.0.0.1
snyk code test sro_proxy
sonar-scanner -Dsonar.projectKey=sro-proxy -Dsonar.sources=sro_proxy
```

Nessus Essentials можно направить на разрешенный локальный target `127.0.0.1` с портами 8080/8081. Его отчет храните локально и не сканируйте адреса, которыми не управляете. Эти внешние сканеры перечислены как расширение; воспроизводимые результаты задания дает [run_security.py](run_security.py).

## Ошибочный и исправленный варианты

| Проверка | До исправления | После исправления |
|---|---|---|
| SSRF/open proxy | Клиент передает `target`; синтетический internal endpoint достижим | Upstream задан администратором, путь allowlist; internal endpoint возвращает 403 |
| Пересылка учетных данных | Authorization и Cookie целиком уходят upstream | Пересылаются только Accept/Content-Type; секретные headers удалены |
| X-Forwarded-For | Клиент может подставить IP | Значение назначает сам proxy из TCP peer |
| HTTP заголовки браузера | Защитные headers отсутствуют | 9/9: `nosniff`, `DENY`, no-referrer, CSP, Permissions-Policy, COEP/COOP/CORP, no-store |

Числа и фактические ответы находятся в [results/SUMMARY.md](results/SUMMARY.md) и [results/summary.json](results/summary.json). Это учебная проверка собственного локального target, а не сертификат безопасности production.

Готовый отчет: [REPORT.md](REPORT.md), [Word-файл](<../word_reports/Абинсериков Нурасыл АЖ-41 QA СРО-12.docx>).
