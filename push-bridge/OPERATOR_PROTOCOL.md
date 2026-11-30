# Termux Push Bridge operator protocol

This file is the operational checklist for every command sent to the phone. Follow it before every dispatch; do not rely on memory or guesswork.

## Verified transport contract
- The phone-side receiver is the running `pushbridge` daemon; keep it running. Do not restart, reinstall, or reconfigure it unless diagnostics prove that is necessary.
- Public endpoint is the stable `https://…tunnl.gg` URL. `GET /health` must return HTTP 200. `GET /` returning 404 is expected and is not a failure.
- GitHub Actions sends an OIDC-authenticated POST to `/webhook`. The bridge validates OIDC, repository, branch, commit and event age, then fetches `push-bridge/command.json` at that exact commit.
- HTTP 202 means accepted, not completed. Verify the phone's `push-bridge/result.json` and its matching ID/sequence before claiming success.
- HTTP 400 must be diagnosed from `pushbridge logs`. In particular, `Invalid command text.` means the decoded JSON field `command` is empty or longer than 20,000 characters. Do not retry the same oversized payload.

## Mandatory preflight before each command
1. Fetch `command.json` and `result.json` from branch `push-bridge`.
2. Confirm the previous command has a matching terminal result and is no longer `ready`. Never overwrite a command that may still be running.
3. Parse the JSON locally in the orchestration step. Require version 1, unique ID, integer sequence strictly greater than the last completed sequence, status `ready`, operation `shell`, approval `approved` for device-changing work, and timeout 1–3600 seconds.
4. Measure the decoded `command` string length in characters. Hard receiver limit is 20,000; use a safety ceiling of 19,000. Reject and shorten/compress the shell payload before publishing if it exceeds 19,000. Never assume JSON file byte length equals command string length.
5. Check shell quoting, heredoc terminators, paths, device target and commands. Avoid known compile errors; inspect generated source and run build/test commands before installing.
6. Update `command.json` using its current blob SHA and push only that file. Wait for the workflow, inspect the bridge log if rejected, and then verify the matching result ID and sequence.
7. After installing an Android APK, do NOT launch its Activity with `monkey` or `am start` unless the user explicitly asks to open it. Prefer `am force-stop` after install and leave the TV on its existing launcher. Do not trigger permission/onboarding screens automatically.
8. Treat TV launcher state as protected: never modify, replace, disable, or reconfigure the launcher. Verify focus returns to the known HomeActivity after any device operation.
9. Do not publish a second command until the first has completed and been acknowledged.

## Recovery
- The command rejected with HTTP 400 is not executed and does not advance the phone journal. Correct the payload and reuse its sequence only after confirming no matching result/journal execution exists.
- For `Invalid command text.`, check `len(json.loads(command_file)["command"])`; the receiver limit is exactly 20,000 characters.
- For tunnel checks use `curl -i <tunnel-url>/health`; root `/` is not a health endpoint.
- Never ask the user to manually edit JSON or code when the bridge can safely perform the operation.
