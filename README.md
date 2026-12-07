# Termux PushBridge

**PushBridge** — Android execution bridge for AI agents. Он позволяет управляющему ИИ отправлять задания в Termux на Android, получать stdout/stderr и проверяемый код завершения через GitHub Actions и HTTPS-туннель.

Это не модель ИИ, не Skill и не root-инструмент. PushBridge — исполнительная инфраструктура; Skills и адаптеры объясняют конкретным агентам, как ей пользоваться.

## Текущая реализация

- Рабочая ветка: [push-bridge](https://github.com/Romangold999/termux-bridge/tree/push-bridge)
- Демон: [push-bridge/bridge.py](push-bridge/bridge.py)
- Установщик: [push-bridge/setup.py](push-bridge/setup.py)
- Workflow: [.github/workflows/push-bridge.yml](.github/workflows/push-bridge.yml)
- Операторский протокол: [push-bridge/OPERATOR_PROTOCOL.md](push-bridge/OPERATOR_PROTOCOL.md)
- Архитектура и ограничения: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Возможности GitHub CLI на телефоне владельца: [docs/GITHUB_CLI_ON_DEVICE.md](docs/GITHUB_CLI_ON_DEVICE.md)

## Принцип работы

1. Агент публикует одну команду в `push-bridge/command.json`.
2. GitHub Actions получает OIDC token и отправляет аутентифицированное событие на HTTPS-туннель телефона.
3. Локальный демон проверяет событие и исполняет shell-команду в Termux.
4. Результат записывается в `push-bridge/result.json`.
5. Агент обязан сверить ID, sequence и код завершения; сам факт отправки команды не означает, что она выполнена.

## Работа с GitHub

На основном телефоне владельца установлен GitHub CLI (`gh 2.105.0`) и подтверждена авторизованная сессия аккаунта `Romangold999` со scopes `gist`, `read:org`, `repo`, `user`, `workflow`. Через PushBridge уже успешно выполнено создание отдельного GitHub-репозитория командой `gh repo create`.

Если GitHub Connector не поддерживает нужную операцию, ChatGPT должен проверить возможность выполнить её через уже авторизованный GitHub CLI на телефоне по PushBridge. Не предлагать TinyFish по умолчанию для операций с GitHub. Авторизация относится только к телефону владельца; она не входит в установщик для покупателей и не означает неограниченных прав. Подробности и правила безопасности: [docs/GITHUB_CLI_ON_DEVICE.md](docs/GITHUB_CLI_ON_DEVICE.md).

## Ограничения

- Требуется Android с Termux; root не требуется и не предоставляется.
- Shell выполняется с правами Termux, а не в изолированной песочнице.
- GitHub, сеть и туннель — внешние зависимости.
- Сквозное шифрование содержимого команд и результатов пока не реализовано. Не передавайте секреты или персональные данные.
- Не обещается универсальное управление любым приложением или гарантированная работа 24/7.

## Ветки и совместимость

Новая event-driven реализация находится в `push-bridge`. Историческую реализацию в `main` не смешивать с ней и не изменять при работе над этой веткой без отдельного решения.

## Статус

Прототип с реальными сценариями использования. Перед публичным коммерческим релизом нужны аудит безопасности, независимый тест установки, устранение расхождений установщика и workflow, а также проверка устойчивости доставки.
