# GitHub CLI on the owner's Termux device

**Verified:** 7 December 2026, through the existing PushBridge command channel. This is a snapshot of the owner's phone, not a promise that a future customer device is pre-authorized.

## Confirmed installation and authentication

- CLI: GitHub CLI, `gh version 2.105.0`.
- Authentication: `gh auth status` reported the active account `Romangold999` as logged in.
- Reported OAuth scopes: `gist`, `read:org`, `repo`, `user`, `workflow`.
- The token value was masked in command output and was not copied into documentation.
- A real repository-creation operation succeeded from Termux:
  `gh repo create Romangold999/pushbridge-installer --public --description "One-command Android Termux installer for Pushbridge; separate installer project." --add-readme`
- The command returned exit code 0. A follow-up API read confirmed the repository, its `main` default branch, description and public visibility.

## What this enables

When the existing PushBridge daemon is running and the GitHub Actions delivery path is available, ChatGPT can ask Termux to use the already-authenticated `gh` CLI for GitHub operations, then read and verify the command result through the normal PushBridge protocol.

Confirmed practical capability:
- create a GitHub repository (`gh repo create`);
- inspect authentication state without exposing the token (`gh auth status`);
- call GitHub API endpoints using the authenticated CLI (`gh api`), subject to the granted scopes and GitHub permissions;
- use GitHub CLI commands for repository, branch, file, workflow and related operations where the account's permissions and CLI/API support allow them.

This is an additional route alongside the ChatGPT GitHub connector. It is especially useful when a required GitHub operation is not exposed by the connector. Do not default to TinyFish or ask the user to perform the same operation manually before checking whether it can be done with `gh` through PushBridge.

## Operator rules

1. First read the current PushBridge command/result state and follow `push-bridge/OPERATOR_PROTOCOL.md`. Do not bypass the one-command-at-a-time protocol.
2. Use the existing authenticated `gh` session; do not ask the user to paste a PAT or OAuth token into chat.
3. Never print, echo, retrieve for display, or commit the token. `gh auth status` is suitable for a masked status check; do not use commands that dump stored credentials.
4. Do not run `gh auth login`, `gh auth logout`, replace credentials, or change account scopes unless the user explicitly asks.
5. The verified scopes are not unrestricted access. GitHub permissions, repository visibility, organization policy, fine-grained restrictions and endpoint-specific requirements still apply. If an operation is denied, report the exact permission boundary rather than claiming universal access.
6. This authentication belongs to the owner's phone/account only. It must not be copied into the public installer or treated as the onboarding flow for buyers.
7. For future customers, design a separate supported authorization flow. Never embed the owner's token, a GitHub App private key, or any personal credential in installer source.
8. Do not modify the running daemon, tunnel, old configuration or other phone files merely to use GitHub CLI. Execute only the specific user-authorized task.

## Decision rule for ChatGPT

For GitHub-related work:
- Use the GitHub connector directly when it supports the required operation and has the needed repository access.
- If the connector lacks the operation or permission, check whether the already-authenticated `gh` CLI can perform it through PushBridge.
- Use TinyFish only for a genuine browser interaction that cannot be handled by the connector or CLI; it is not the default GitHub tool.
- If PushBridge or the connector is unavailable in a particular chat, explain that concrete limitation honestly. Do not pretend to have executed anything.

**Verified account and device state can change.** Before relying on it in a later session, check `gh auth status` through PushBridge without revealing credentials.