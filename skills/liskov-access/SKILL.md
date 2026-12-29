---
name: liskov-access
description: Operate managed Runtime SSH, or V6 private endpoints and bring-your-own Tailscale SSH, for one Application. Apply liskov-discover first. Managed SSH only when features.runtimeSshManaged is true. Bring-your-own Tailscale only when features.runtimeSshByoTailscale is true and version 6 is in policy.publishable. Does not generate a key, take an OAuth secret, publish, or end the job.
---

# Reach one published Application

## Discover first

Apply [liskov-discover](../liskov-discover/SKILL.md) before this skill chooses a policy version, a feature, or whether a version is publishable. Do not copy its rules. Run discovery again when the user changes organization. Do not carry an earlier conversation's result.

Offer managed Runtime SSH only when `features.runtimeSshManaged` is true. Offer bring-your-own Tailscale only when `features.runtimeSshByoTailscale` is true and version 6 is in `policy.publishable` for `proof.liskov.application-manifest`. Otherwise name `organization.plan.id` and the requirement the public page states, and stop that path.

The managed page requires Developer or above. `runtime_ssh_plan_required` means do not retry the same request. The private-ingress page requires an organization on Pro or above. Say that requirement in those words.

This skill does not change workload health, replacement, schedule, or spend. It does not end the job. It does not publish. Publishing belongs to [liskov-publish](../liskov-publish/SKILL.md), and only after that skill's own yes.

Before acting, read and apply:

- [Command boundary](references/command-boundary.md)
- [Limits](references/limits.md)
- [Eval cases](references/eval-cases.md)

Do not copy those rules into a second workflow. Do not implement a second validator.

## 1. Register before the first launch

This section is the managed path. Use it only when `features.runtimeSshManaged` is true.

Register the operator key before the first launch. V5 snapshots the organization registry into the next attachment. A key added later does not enter an attachment that already exists. An empty registry makes attachment preparation fail closed, and a job that already started against an empty registry keeps a degraded access block for that whole run.

The public key comes from a path or value the user already has. Otherwise do not generate a key. Do not write a private key into the repo or the reply. If they paste a private key, do not store it and do not repeat it. `--identity` is a filesystem path the user supplies. Do not echo file contents.

## 2. Reads

List before changing. On the managed path, list keys, withdrawals, and attachments. On the bring-your-own path, list integrations, then attachments and endpoints. `KEY_ID`, `WITHDRAWAL_ID`, `ATTACHMENT_ID`, `FINGERPRINT`, and `INTEGRATION_ID` come from those JSON results or from the user. Do not invent a key, a host key, an integration id, or an organization.

```sh
proof liskov runtime-ssh operator-key list --json --no-analytics
```

```sh
proof liskov runtime-ssh withdrawn-key list --json --no-analytics
```

```sh
proof liskov runtime-ssh attachment list --json --no-analytics
```

```sh
proof liskov runtime-ssh integration list --json --no-analytics
```

## 3. Mutations wait for a yes

`operator-key remove` withdraws access. Run it only after an explicit yes. `withdrawn-key add` withdraws. `withdrawn-key remove` lifts a withdrawal and does not by itself re-register a key. `attachment revoke` cuts one attachment. It does not end the job. Unused tickets are revoked. An established session drains. Run revoke only after an explicit yes.

Help for `operator-key add` has no `--yes`. Do not invent that flag. Add only when the user asked to register that key, with `--name` and exactly one of `--public-key-file` or `--identity`.

`integration validate` and `integration disable` also wait for an explicit yes. `integration create` and `integration rotate` wait for an explicit yes and then run in the user's own terminal, because each reads an OAuth client secret from stdin or a protected prompt. Never ask for, receive, store, or repeat that secret.

## 4. Verify, then open only if asked

This verifies without opening a session and without minting a ticket. Managed SSH, including `--print-command`, requires `--identity` with a path the user already has. If they have none, ask. Do not generate a key. Do not echo the file.

```sh
proof liskov ssh APP --identity IDENTITY_PATH --print-command --json --no-analytics
```

`APP` is the Application id the user gave. If more than one job is ready, add `--deployment` or `--job` only with an id the command printed.

Opening a real shell omits `--print-command`. Do that only when the user asked to open a shell. Do not pass `--json` on that open. Help says `--json` is most useful with `--print-command`, and the public procedure leaves it off the open. Relay traffic counts against the plan's included log volume and is charged at the log overage rate above it.

## 5. Host key pin

`--accept-host-key` accepts a host-key pin. Use it only when the user explicitly accepts a new key after the product told them the sandbox restarted, and the reply names both fingerprints from the command output. Do not tell the user to pass it for every mismatch. `RUNTIME_SSH_HOST_KEY_MISMATCH` stops. Do not delete the known-hosts file.

## 6. Bring-your-own Tailscale

Use this section only when `features.runtimeSshByoTailscale` is true and version 6 is in `policy.publishable`. The journey is [Reach your own service on your own fleet, privately](https://docs.proof.computer/liskov/operate/private-ingress-v6). Field rules are [Application Manifest V6](https://docs.proof.computer/liskov/reference/manifest-v6). Link those pages. Do not copy their rows.

One resolved Tailscale integration per job. `INTEGRATION_ID` comes from `integration list` or from the user.

Create and rotate stay in the user's terminal. In Claude Code that is `!` followed by the command. The OAuth client secret is not a flag. Do not pipe a secret value. Do not put the secret in the command or the reply. `--oauth-client-id` is the client id, not the secret.

```sh
proof liskov runtime-ssh integration create --name NAME --tailnet TAILNET --tag TAG --oauth-client-id CLIENT_ID --json --no-analytics
```

```sh
proof liskov runtime-ssh integration rotate INTEGRATION_ID --oauth-client-id CLIENT_ID --json --no-analytics
```

`NAME`, `TAILNET`, `TAG`, and `CLIENT_ID` come from the user. The CLI's default tag, when they omit `--tag`, is `tag:liskov-runtime`. After they have run create or rotate, validate only after a yes:

```sh
proof liskov runtime-ssh integration validate INTEGRATION_ID --json --no-analytics
```

Disable only after a yes. Disabling cannot be undone. Say that, then:

```sh
proof liskov runtime-ssh integration disable INTEGRATION_ID --json --no-analytics
```

With the user's version 6 manifest, add `integrations.tailscale` once, `ingress.http` named services with their probes, and `access.ssh.provider.kind` set to `tailscale` when they want SSH. Leave every other field as it is. Placement edits belong to liskov-placement.

Then validate:

```sh
proof liskov application manifest validate --file PATH --json --no-analytics
```

`PATH` is the file the user named. If they did not name one, ask. Quote the validator's diagnostic. Do not invent a replacement sentence.

A manifest whose sites resolve to two integrations is refused before publish. The diagnostic shape is `{site} resolves to {kind} integration {id} but {first_site} resolves to {first} — a job serves one {kind} integration, so every site that names it must resolve to the same one`. Stop. Do not hand the file to liskov-publish.

Managed SSH beside a private endpoint is refused by the validator. Quote this diagnostic and do not rewrite it: `access.ssh uses liskov_managed SSH beside the private endpoint {endpoint} — a job carries one access block, so managed SSH cannot be combined with a private endpoint; use tailscale SSH on the endpoint's integration`.

## 7. Reads after launch

`ATTACHMENT_ID` comes from the list. Do not invent it.

```sh
proof liskov runtime-ssh attachment endpoints APP ATTACHMENT_ID --json --no-analytics
```

Read `state` as Liskov observed it. `state` is the only readiness fact. An endpoint that is not `ready` is reported, not retried. An address is not readiness. When the JSON carries a failure code, map that code with [Limits](references/limits.md).

## 8. Refusals

A refusal whose code starts with `v6_integration_`, and `runtime_ssh_provider_plan_required`, each have one next action in [Limits](references/limits.md). Do that action. Do not invent another.

## 9. Scope

`--organization` or `LISKOV_ORGANIZATION` scopes one command. Do not run `organization use` unless the user asked to change the session default.

A missing live agent run is not a pass.
