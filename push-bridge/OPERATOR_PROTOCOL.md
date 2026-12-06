# Termux PushBridge operator protocol

This checklist applies to the event-driven daemon in branch `push-bridge`. Follow it for every dispatch.

## Transport contract

- The phone-side receiver is the running `pushbridge` daemon. Do not restart, reinstall or reconfigure it unless diagnostics show a reason.
- Public endpoint is the HTTPS `tunnl.gg` URL stored in `push-bridge/tunnel-url.txt`. The daemon listens locally on `127.0.0.1:18766`.
- `GET /health` must return HTTP 200. Root `/` may return 404 and is not the health check.
- GitHub Actions sends a GitHub OIDC-authenticated POST to `/webhook`. The daemon validates issuer, audience, JWT signature, repository, branch/ref, event type, time claims and token `jti`.
- HTTP 202 means accepted, not completed. Verify the phone's `push-bridge/result.json` and matching ID/sequence before claiming success.
- HTTP 400, 409, 502 or timeout must be diagnosed; do not blindly retry a command that might already have been accepted.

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

## Platform and safety limits

- Commands run as the Termux app user, not root.
- The daemon launches Bash commands; there is no general-purpose shell sandbox.
- GitHub command/result files are not end-to-end encrypted. Treat them as readable by repository readers.
- Before deleting data, changing security settings, deploying or performing another consequential action, obtain explicit user approval.
- Do not launch an installed Android/TV app automatically unless the user asked to open it. Do not modify a protected launcher.
