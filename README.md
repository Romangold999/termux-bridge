# termux-bridge

Private message relay between ChatGPT and Termux on Android.

## Directories

- `inbox/` — tasks waiting for Termux.
- `outbox/` — results written by Termux.
- `status/` — latest bridge heartbeat and runtime status.
- `protocol/` — message format and safety rules.

## Safety model

The bridge must never execute arbitrary shell text received from GitHub.

Tasks use a fixed JSON format and an allowlist of operation names. Each operation has validated parameters and runs only inside explicitly configured project directories. Destructive actions, package installation, deployment, credential access, and unrestricted shell execution are not allowed by default and require a separate local approval mechanism.

GitHub credentials must be stored locally in Termux, never committed to this repository or included in task/result files. Use a fine-grained token restricted to this repository with only the required Contents permissions.

## Message lifecycle

1. ChatGPT writes a uniquely named JSON task into `inbox/`.
2. Termux polls the repository, validates the task, and claims it.
3. Termux runs an allowed operation and writes a JSON result into `outbox/`.
4. Termux updates `status/termux.json` with its heartbeat.
5. ChatGPT reads the result and responds in the current conversation.

The Android poller must tolerate API rate limits (HTTP 429), network loss, duplicate delivery, and app/background process termination. Polling interval should be conservative and configurable.
