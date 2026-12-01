# СРО 12. Проверка безопасности reverse proxy

**Студент:** Абинсериков Нурасыл, АЖ-41  
**Дата:** 25.11.2026

## Цель

Проверить учебный reverse proxy на выбор назначения клиентом (SSRF/open proxy), утечку учетных заголовков, доверие подставному `X-Forwarded-For` и защитные HTTP headers. Для проверки используется локальный синтетический upstream; секретное значение является фиксированной демонстрационной строкой.

## Область тестирования

Proxy и backend доступны только на loopback. Автоматические запросы не выходят во внешнюю сеть. Вариант `before` включен для воспроизведения уязвимостей, вариант `after` — для проверки исправлений. Не запускать ошибочный вариант на публичном интерфейсе.

## Проверки и исправления

| ID | Проверка | Ошибочный вариант | Исправленный вариант |
|---|---|---|---|
| SEC-01 | Доступ к `/internal/secret` через proxy | Клиент задает `target`, upstream возвращает demo-secret | Upstream фиксирован на сервере; неизвестный путь отклоняется 403 |
| SEC-02 | Выбор произвольного upstream | Запрос клиента маршрутизируется по параметру `target` | Параметр `target` отклоняется 400 |
| SEC-03 | Authorization/Cookie | Передаются upstream без фильтрации | Передаются только `Accept` и `Content-Type` |
| SEC-04 | Подмена X-Forwarded-For | Значение от клиента доходит до backend | Значение устанавливает сам proxy на основе peer IP |
| SEC-05 | Security headers | Нет защитных browser headers | 9/9: `nosniff`, `DENY`, `no-referrer`, CSP, Permissions-Policy, COEP/COOP/CORP и `no-store` |

## Результат

`npm run report:sro12` формирует фактические ответы в [results/summary.json](results/summary.json), таблицу [results/SUMMARY.md](results/SUMMARY.md) и server logs. Таблица с фактическим PASS/FAIL также добавляется в Word-отчет. В отчете отдельно показано, какие проверки воспроизвели дефект до исправления и прошли после.

OWASP ZAP Baseline был запущен в Docker против `proxy-after` в изолированной Compose-сети. Пассивная проверка прошла **67 правил**, выдала **0 FAIL-NEW** и **1 WARN-NEW**; в JSON это одно informational замечание `Non-Storable Content` на 5 ответах с `Cache-Control: no-store`. Это ожидаемая политика для динамического API, а не уязвимость. Остальные первоначальные предупреждения по CSP, browser isolation headers и раскрытию IP были устранены: защитные headers добавлены, а диагностический `/api/inspect` ограничен loopback. См. [ZAP summary](results/zap-summary.json), [raw JSON](results/zap-after.json) и [ZAP log](results/zap-docker.log).

## Вывод

Клиент не должен выбирать upstream URL: адрес назначения и допустимые пути задаются конфигурацией proxy. Передача Authorization/Cookie без отдельного требования может раскрыть учетные данные соседнему сервису. `X-Forwarded-For` можно считать достоверным только после перезаписи proxy. Защитные headers добавляют отдельный слой для браузера, но не заменяют allowlist, контроль доступа, TLS и безопасное управление секретами.

## Инструменты и ограничения

Воспроизводимые проверки выполняются собственным скриптом. [Docker Compose](docker-compose.yml) поднимает before/after proxy, synthetic backend и OWASP ZAP baseline scanner. ZAP browser proxy, Nmap, Snyk, SonarQube и Nessus команды даны в [README](README.md). Активный scan и внешние адреса не использовались.
