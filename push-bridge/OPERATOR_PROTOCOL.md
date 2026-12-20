# Termux PushBridge operator protocol

This checklist applies to the event-driven daemon in branch `push-bridge`. Follow it for every dispatch.

## GitHub CLI available on the owner's phone

The owner's Unihertz Tank 2 Termux environment has a separately verified GitHub CLI installation:
- `gh version 2.105.0`;
- `gh auth status` confirmed an active login as `Romangold999`;
- reported scopes: `gist`, `read:org`, `repo`, `user`, `workflow`;
- a real `gh repo create` command succeeded and the created repository was verified with `gh api`.

This means GitHub work is not limited to the operations exposed by the ChatGPT GitHub connector. When the connector cannot perform a requested GitHub operation, ChatGPT should consider running the authenticated `gh` CLI through this PushBridge and verify its result. Do not default to TinyFish for GitHub tasks.

Safety and scope:
- The authenticated CLI belongs to the owner's phone/account only; it is not a customer installer credential.
- Scopes and repository permissions are finite; never describe this as unrestricted access.
- Never reveal, print, copy into chat, or commit the stored token. Do not run `gh auth login/logout` or change credentials/scopes without explicit user authorization.
- Do not expose credentials in command JSON, result JSON, logs or documentation.
- Before relying on the session in a later conversation, check `gh auth status` through PushBridge. Do not assume the login can never expire.
- See [docs/GITHUB_CLI_ON_DEVICE.md](../docs/GITHUB_CLI_ON_DEVICE.md) for the full capability note and decision rule.

## Глобальное правило READY для всех задач и всех чатов

Это обязательный pre-dispatch gate для всех репозиториев, устройств и проектов. Исполняемая команда должна иметь ровно `status: ready`, затем быть перечитана из GitHub и сверена по ID/sequence до запуска Actions. `pending` допустим только в личном черновике вне активной очереди. Если workflow пишет `No ready command; event ignored.`, команда не запускалась — даже если Actions показывает зелёный статус.

## Transport contract

- The phone-side receiver is the running `pushbridge` daemon. Do not restart, reinstall or reconfigure it unless diagnostics show a reason.
- Public endpoint is the HTTPS `tunnl.gg` URL stored in `push-bridge/tunnel-url.txt`. The daemon listens locally on `127.0.0.1:18766`.
- `GET /health` must return HTTP 200. Root `/` may return 404 and is not the health check.
- GitHub Actions sends a GitHub OIDC-authenticated POST to `/webhook`. The daemon validates issuer, audience, JWT signature, repository, branch/ref, event type, time claims and token `jti`.
- HTTP 202 means accepted, not completed. Verify the phone's `push-bridge/result.json` and matching ID/sequence before claiming success.
- HTTP 400, 409, 502 or timeout must be diagnosed; do not blindly retry a command that might already have been accepted.

## КРИТИЧЕСКИЙ PRE-DISPATCH GATE: READY ОБЯЗАТЕЛЕН

**Каждая команда, предназначенная для немедленного исполнения, должна быть записана в `push-bridge/command.json` со статусом ровно `"ready"`.** `pending` не является допустимым статусом для dispatch. Workflow проверяет `command.get("status") != "ready"` и при `pending` штатно завершает job с `No ready command; event ignored.` Зелёный Actions run в таком случае НЕ означает, что телефон получил или исполнил команду.

Жёсткий порядок:
1. Проверить предыдущий ID/sequence, терминальный `result.json`, acknowledgement и успешный ACK Actions run.
2. Подготовить и проверить JSON и побочные эффекты новой команды.
3. Установить `status: "ready"` до commit.
4. Перечитать закоммиченный `push-bridge/command.json`; подтвердить тот же ID, sequence и `status == "ready"`.
5. Только после read-back проверки инициировать Actions event.
6. Проверить лог dispatch: он должен пройти ветку webhook, а не вывести `No ready command; event ignored.` Затем проверить matching result на телефоне.

Если команда ещё не подготовлена или небезопасна, держать её в плане/черновике вне исполняемого `command.json`. Не публиковать `pending` и не запускать workflow в надежде, что он сам переведёт статус. Никогда не считать успешный workflow достаточным подтверждением исполнения.

## Mandatory preflight

1. Fetch `push-bridge/command.json` and `push-bridge/result.json` from branch `push-bridge`.
2. Confirm the previous command has a matching terminal result and is no longer `ready`. Never overwrite a command that may still be running.
3. Use a unique ID and a sequence strictly greater than the last completed sequence.
4. Require version 1, status `ready`, non-empty command and timeout 1–3600 seconds. Keep the command text below 19,000 characters; receiver hard limit is 20,000.
5. Use `approval: "approved"` only after explicit user approval for device-changing or consequential work. This is an operator rule, not an independent sandbox enforced by the daemon.
6. Inspect shell quoting, paths, target device and side effects. Do not include passwords, API keys, cookies, personal data or client data.
7. Update only `push-bridge/command.json` using its current blob SHA and branch `push-bridge`.
8. Wait for the matching GitHub Actions run. Read `result.json`, verify ID, sequence, status and exit code. Do not equate a successful GitHub commit or HTTP 202 with successful execution.
9. Acknowledge only after reading the matching result. Do not publish a second task before the first is terminal and acknowledged.

## Recovery

- For `HTTP 502`, check whether `GET /health` still returns 200, then inspect `pushbridge status` and `pushbridge logs` on the phone. A healthy endpoint does not prove that the POST route completed.
- For `HTTP 409`, check whether another command is in progress. Do not dispatch a second task.
- For `HTTP 400 Invalid command text`, check the decoded command string length; do not retry an oversized payload.
- If the service restarted while a task was active, the daemon records it as `interrupted` and does not automatically replay it.
- Never ask the user to paste tokens or secrets into chat. Do not print the token or configuration secrets in logs.

## Synchronization hardening (2026-12-13)

When the hardened daemon is installed and verified (the phone's `/status` endpoint returns its JSON state), it uses an explicit, recoverable command/result lifecycle:

1. `ready` — command committed to the queue.
2. `running` — daemon records the start time in `command.json` before executing. A workflow triggered by this status-only commit exits without dispatching because the status is not `ready`.
3. `completed`, `failed`, `timeout`, `error`, or `interrupted` — terminal result. The phone first persists the complete result atomically under `~/.config/termux-push-bridge/outbox/`, then updates its local journal, then synchronizes `result.json` and the terminal command status to GitHub.
4. `acknowledged` — ChatGPT has read and verified the exact result and committed the acknowledgement. Wait for the ACK commit's Actions run to complete successfully before sending another command.

**Deployment verification:** a GitHub source commit, passing unit tests, an Actions success, or HTTP 202 does not prove that the phone is running this version. Confirm the installed daemon SHA-256 matches the staged file and `GET /status` returns the new state payload before describing the runtime as upgraded. If no matching terminal result exists, do not acknowledge the command or send another one.

**Durability rule:** an outbox record is deleted only after both the remote result and matching command status have been confirmed. Failed GitHub writes remain in the outbox and are retried by the daemon every 30 seconds. While any record is pending, new webhooks receive HTTP 409 with `sync_pending`; do not retry or replace the command. The daemon reconciles an active command after restart into a durable `interrupted` result and never silently replays it.

Read-only runtime state is available at `GET /status` through the existing tunnel. It reports `idle`, `running`, or `sync_pending`, the last sequence, active command, pending outbox IDs, and a short recent journal. `GET /health` remains the liveness check only.

The workflow is filtered to changes in `push-bridge/command.json`. Result commits do not dispatch commands. Status and ACK commits may start a workflow run, but it exits normally unless that exact commit contains a `ready` command.

## Platform and safety limits

- Commands run as the Termux app user, not root.
- The daemon launches Bash commands; there is no general-purpose shell sandbox.
- GitHub command/result files are not end-to-end encrypted. Treat them as readable by repository readers.
- Before deleting data, changing security settings, deploying or performing another consequential action, obtain explicit user approval.
- Do not launch an installed Android/TV app automatically unless the user asked to open it. Do not modify a protected launcher.

## Mandatory Agent Loop continuation (ChatGPT operator rule)

For every user-authorized task that needs the owner's Android/Termux, phone files, code execution, diagnostics or a multi-step device workflow, use PushBridge + Agent Loop by default whenever the bridge and tools are available. Do not invoke PushBridge artificially for ordinary explanatory questions or work that does not need the phone.

**A slow command is not a reason to end the active ChatGPT turn.** While the turn and tools remain available, keep checking for the exact result, analyse it, choose the next step and continue. Never stop after HTTP 202 or after merely announcing that a command is waiting. Do not ask the user to say “continue” after every intermediate command.

### Required wait-and-continue loop

1. Before dispatch, update pushbridge-agent with stage, current step, next action, command ID and sequence.
2. Publish exactly one ready command. Never overwrite a ready command or resend an uncertain non-idempotent command.
3. Wait for the matching GitHub Actions dispatch run and inspect its job/logs. HTTP 202 means accepted only.
4. Re-read result.json with cache busting. If ID/sequence do not match or status is not terminal, keep waiting and checking; do not treat an old result as current.
5. For a matching terminal result, inspect status, exit_code, stdout, stderr, error and expected artifacts.
6. Re-read command.json and acknowledge only the exact completed command.
7. Wait until the ACK commit's own Actions run is completed with conclusion=success. Do not publish the next ready command before that confirmation.
8. Analyse the result, update the checkpoint and immediately select the next safe step. Repeat until success criteria are verified, an actual blocker is diagnosed, user approval is required, or a genuine platform/turn limit prevents continuation.

### Waiting policy

- Do not use a single unbounded polling/tool call. Use successive bounded tool checks while preserving the same active task and checkpoint.
- Avoid noisy two-second polling; use progressively spaced checks where the available tools permit. Every check must be tied to the exact run ID, command ID and sequence.
- RUNNING: wait; NEED_RECOVERY: diagnose before any retry; WAITING_APPROVAL: ask only for the specific approval; WAITING_CHATGPT: analyse and continue; COMPLETED: verify success criteria and close.
- If the active ChatGPT turn genuinely cannot continue because of a platform/tool limit, persist goal, acceptance criteria, stage, last verified ID/sequence, queue state and next action. Explain the exact outstanding state; do not describe an accepted command as completed.
- Never claim that PushBridge can wake ChatGPT or start a new model turn after the response ends. It persists state and executes commands already delivered; a new user turn is still needed for model continuation.

### New-chat bootstrap

Read the root README, this operator protocol, local AGENT_LOOP_PROTOCOL.md and the phone-local ПАМЯТЬ_PUSHBRIDGE.md before device work. Then run pushbridge-agent show, compare its task/checkpoint with local journal.json and the current GitHub command/result files, and resume from the last verified step. Do not reset the task with init --force merely because a new chat started.

## Observed duplicate dispatch after result commit (2026-12-10)

The daemon's commit that writes `push-bridge/result.json` can itself trigger the push workflow while the matching `command.json` still says `ready`. The secondary workflow may POST the same command and receive HTTP 409 `command_in_progress`. This was observed for command 1274: the primary result matched its ID/sequence and completed with exit_code 0; the secondary result-commit run failed only because the daemon correctly rejected the duplicate while the primary command was active; the ACK workflow then completed successfully.

Treat this specific secondary 409 as a duplicate event only when the primary command/result are verified by exact ID and sequence and the queue is then acknowledged. Do not retry the command. If the primary result is missing, mismatched, or non-terminal, diagnose normally. Keep strict one-command-at-a-time serialization. This note documents the observed behavior; it does not change the daemon or workflow.
