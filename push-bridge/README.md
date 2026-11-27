# Termux Push Bridge — separate event-driven sidecar

This implementation lives on branch `push-bridge`. The original polling bridge on `main` is the untouched reserve. No root-level bridge files, script, token config, or launcher are changed.

## Flow

A commit changing only `push-bridge/command.json` starts GitHub Actions. The workflow signs a small event with `PUSH_BRIDGE_HMAC` and POSTs it to the phone. The Termux listener verifies HMAC, fetches the exact command at the pushed commit, executes once, writes `push-bridge/result.json`, and marks the command completed.

## Tunnel

Uses tunnl.gg with a dedicated registered Ed25519 key and a stable URL. The service reconnects after disconnection and pings its own `/health` endpoint every 55 minutes. Free tier limits: 2 hours idle, 24 hours maximum per session, stable URL across reconnects; 5 GB/day transfer. This is not a guaranteed carrier-grade always-on server.

## Security

Listener binds only to 127.0.0.1. Public POSTs require HMAC-SHA256. Repository, branch, commit, payload size, timestamp, command ID, sequence and timeout are checked. IDs are journaled locally; interrupted commands are never automatically replayed. GitHub token is read locally from the existing bridge config and never committed or printed.

## GitHub secret

Create repository Actions secret `PUSH_BRIDGE_HMAC` using the value printed by the setup command. Do not put it in a file in this repository.

## Command schema

```json
{
  "version": 1,
  "id": "unique-id",
  "sequence": 1,
  "status": "ready",
  "command": "echo PUSH_BRIDGE_OK",
  "timeout_seconds": 60,
  "approval": "not_required"
}
```
