# СРО 12 — проверка безопасности прокси

Цель — исключительно синтетические сервисы на 127.0.0.1. Секрет и учётные данные в проверке демонстрационные.

| ID | Проверка | Ошибочный вариант | Исправленный вариант | Результат сравнения |
|---|---|---|---|---|
| SEC-01 | Доступ к внутреннему endpoint блокируется | VULNERABLE | FIXED | PASS |
| SEC-02 | Клиент не может выбрать upstream destination | VULNERABLE | FIXED | PASS |
| SEC-03 | Authorization и Cookie не передаются upstream | VULNERABLE | FIXED | PASS |
| SEC-04 | X-Forwarded-For назначает proxy | VULNERABLE | FIXED | PASS |
| SEC-05 | Защитные HTTP headers установлены | 0/9 present | 9/9 present | PASS |

Итого: 5/5 сравнительных проверок выполнено.

## OWASP ZAP Baseline

Target: `http://proxy-after:8080`. PASS rules: 67; FAIL-NEW: 0; WARN-NEW: 1; alert instances: 5.

Сканирование пассивное и ограничено Docker Compose сетью. См. [raw JSON](zap-after.json) и [log](zap-docker.log).
