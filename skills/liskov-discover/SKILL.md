---
name: liskov-discover
description: Read what this Liskov organization can publish and which features are on. Use before choosing a policy version, a feature, or calling a version publishable. Read only. Does not publish, deploy, reserve, or charge.
---

# Read organization capabilities

This skill reads one organization's capabilities and stops. It does not publish, deploy, reserve, or charge. It does not draft a manifest. Drafting is liskov-policy.

Run this again when the user changes organization. Do not carry a result from an earlier conversation.

The public page is [Capabilities and limits](https://docs.proof.computer/liskov/reference/capabilities). Link it. Do not restate its rows.

Before deciding, read and apply:

- [Command boundary](references/command-boundary.md)
- [Limits](references/limits.md)
- [Eval cases](references/eval-cases.md)

Do not copy those rules into a second workflow.

## 1. The one command

```sh
proof liskov capabilities --json --no-analytics
```

When the user changes organization, run that same command again with `--organization ORG` before `--json`, or with `LISKOV_ORGANIZATION` set. `ORG` is the selector the user named. Do not invent one. Do not run `organization use` unless the user asked to change the session default.

`cli.version` is not the publishable list. A fixture in this skill is not a live recording.

## 2. What the JSON decides

Read stdout as one JSON object.

`policy.publishable` is the only list that may be called publishable. A pair counts only when `schema` is `proof.liskov.application-manifest` and `schemaVersion` is an integer. `policy.validates` means the local CLI can validate that version. It is not authority to call the version publishable.

`javascriptLite` `held` means version 6 JavaScript runs on Core. Do not write an explicit Lite placement rule.

`features.runtimeSshManaged` gates managed Runtime SSH. `features.runtimeSshByoTailscale` gates BYO Tailscale. When the feature is false, state that it is off and name `organization.plan.id`. Do not offer that task as available. Other feature keys are not tasks this skill assigns.

## 3. When the server was not read

`ok` false means the server was not read. `policy.server`, `policy.publishable`, and `policy.javascriptLite` are not a publishable list. You may draft and validate locally against `policy.validates`, and you must say the server was not read and that those versions are unconfirmed. Do not call any version publishable.

Name the fix the JSON `error` carries. With `--json`, a failure object is `ok`, `error`, `cli`, `policy`, and `organization`. It has no `message` and no hint.

- `SLIPWAY_SESSION_NOT_FOUND` or `SLIPWAY_SESSION_UNAUTHORIZED`: `proof liskov login`
- `LISKOV_ORGANIZATION_SELECTOR_REQUIRED`, `not_a_member`, `invalid_organization_selector`, or `organization_not_found`: `--organization`
- `SLIPWAY_SESSION_READ_FAILED`: the session file could not be read, or the service URL is bad. No fix is named.
- `capabilities_unavailable`: the server was not read. JSON does not distinguish a network failure from a server that predates the capabilities route. Name both causes. Do not assert an upgrade.

## 4. When the command is missing

Stdout that is not a JSON object means the installed CLI has no `liskov capabilities` command. Tell the user to install the proof-cli-liskov release that adds `liskov capabilities`, and stop. Do not choose a version. Do not assume version 5. Do not probe `--help` or infer a version from a refusal.

## 5. Stop

Report the publishable versions, or the unconfirmed local versions, and any feature that is off. Do not publish. Do not write a manifest. Point manifest work at liskov-policy.

A missing live agent run is not a pass.
