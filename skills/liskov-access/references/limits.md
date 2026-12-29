# Limits

Do not widen these rows. The owner is
[Capabilities and limits](https://docs.proof.computer/liskov/reference/capabilities).
The managed procedure is
[Use retained V5 Managed Runtime SSH](https://docs.proof.computer/liskov/operate/runtime-ssh-v5).
The bring-your-own procedure is
[Reach your own service on your own fleet, privately](https://docs.proof.computer/liskov/operate/private-ingress-v6).
Field rules are
[Application Manifest V6](https://docs.proof.computer/liskov/reference/manifest-v6).

| Surface | Availability the page gives |
| --- | --- |
| Managed Runtime SSH, Liskov-operated relay | Preview on Developer and above. Only when `features.runtimeSshManaged` is true |
| Retained V5 managed path | Preview on Developer and above. Native image only. `access.ssh.provider.kind` `liskov_managed` |
| Bring-your-own Tailscale | Pro or above. Only when `features.runtimeSshByoTailscale` is true and version 6 is in `policy.publishable`. Native image only |

When the feature for the path the user asked for is false, or version 6 is not in `policy.publishable` for the bring-your-own path, name `organization.plan.id` and the requirement in the table, and stop that path.

## What the V5 page requires

| Requirement | Bound |
| --- | --- |
| Plan | Developer or above. `runtime_ssh_plan_required` means do not retry the same request |
| Runtime | `native_image` only. No port, mode, Tailscale, or tunnel field on this arm |
| Keys | `ssh-ed25519` only. Register at least one before the first launch |
| Attachment size | The V5 page says an attachment accepts 1–8 keys. More than eight registered keys makes attachment preparation fail closed |
| Registry cap | The CLI reference says the registry holds at most 50 keys. Fifty is not the attachment limit |
| Empty registry | Attachment preparation fails closed. A job that started against an empty registry is served `runtime_ssh_operator_key_registry_empty` for the whole of that run |
| Snapshot | Existing attachments are not narrowed in place. A new key reaches the next attachment only |
| Session | One session at a time. An open session drains. It is not cut |
| Drain | Ends when the operator disconnects, when the job ends, or at the relay's two-hour maximum. A missed heartbeat closes after 60 seconds |
| Ticket | Minted only after host trust, on the real open. `--print-command` does not mint one. A ticket is single use |
| Relay loss | Open sessions drop until the relay returns. Jobs are unaffected |
| Sandbox relaunch | Managed SSH reconnects on its own, usually within a minute, under a new host key. CLI `0.16.0` and later ask for confirmation |
| Helper or sidecar failure | Ends managed SSH for that job until the next run. The job itself is unaffected |

Relay traffic counts against the plan's included log volume and is charged
at the log overage rate above it.

The relay cannot read the session. Liskov brokers metadata and one-time
tickets and verifies the runtime-contact and SSH server binaries. The
customer runtime image is not attested by that verification.

## Host keys

A relaunch reports the previous fingerprint and the new one. Name both
fingerprints from that output before `--accept-host-key`. Do not invent a
fingerprint. Any other mismatch is `RUNTIME_SSH_HOST_KEY_MISMATCH`. Stop.
Do not delete the pin and do not relax checking.

## One integration

A job serves one resolved Tailscale integration. Sites that resolve to two
integrations are refused before publish. Quote the validator diagnostic. Do
not hand that file to liskov-publish.

Managed SSH beside a private endpoint is the same refusal. Quote the
diagnostic `access.ssh uses liskov_managed SSH beside the private endpoint
{endpoint} — a job carries one access block, so managed SSH cannot be
combined with a private endpoint; use tailscale SSH on the endpoint's
integration`. Do not rewrite it.

## Endpoint state

`state` is the only readiness fact. Report `pending`, `published`, `ready`,
`degraded`, and `withdrawn` as the JSON printed them. Do not retry an
endpoint that is not `ready`. Do not read an address as ready. Probe failure
codes and their next actions are on
[Private ingress and Tailscale SSH](https://docs.proof.computer/liskov/troubleshooting/private-ingress-v6).

## Integration refusals

Take the code from the refusal. Do the one next action on
[Private ingress and Tailscale SSH](https://docs.proof.computer/liskov/troubleshooting/private-ingress-v6).
Do not invent a second action.

| Code | Next action |
| --- | --- |
| `v6_integration_directory_evidence_missing` | Retry preflight shortly. Contact support if Liskov still cannot read integration evidence. |
| `v6_integration_authority_missing` | Check that the reported SSH or HTTP endpoint site resolves to a declared integration. If it does, contact support with the code and site. |
| `v6_integration_authority_duplicate` | Check that the site resolves to a single integration. If the declaration and override are correct, contact support with the code and site. |
| `v6_integration_authority_unconsumed` | Check that the current manifest still contains the reported use site. Retry with the current manifest and its matching build evidence. Contact support if the refusal persists. |
| `v6_integration_override_mangled` | Check that the site's override names the intended integration. Contact support if preflight still reports a different resolution. |
| `v6_integration_kind_mismatch` | Select a Tailscale integration for the reported Tailscale endpoint or SSH provider. |
| `v6_integration_cross_organization` | Use an integration owned by the Application's organization and publish under that organization. |
| `v6_integration_unknown` | Check the integration ID against the owning organization's Tailscale integrations and correct the manifest if needed. |
| `v6_integration_revoked` | Select an active, validated integration and update the manifest. |
| `v6_integration_revocation_epoch_stale` | Recheck that the integration is active, then run a fresh preflight. Use a validated replacement if it has been disabled. |
| `v6_integration_configuration_revision_stale` | Revalidate the current integration and run a fresh preflight after the configuration change. |
| `v6_integration_scope_escaped` | Check that the integration grants the access required at the reported site. Select a validated integration with the required access, or contact support if the grant is already correct. |
| `v6_integration_credential_pointer_missing` | Validate the integration's credential. If validation fails, rotate it and validate again. If the refusal persists, contact support with the integration ID. |
| `runtime_ssh_provider_plan_required` | The organization's plan includes the Liskov relay but not the provider the manifest names. Today that means a manifest with `"kind": "tailscale"` on Developer. The relay path stays available. A stored V4 manifest cannot be republished to change provider. For a new supported setup, review the V5 managed path and its plan requirements. |

`runtime_ssh_provider_plan_required` is stated on
[Use Runtime SSH](https://docs.proof.computer/liskov/operate/runtime-ssh),
not on the private-ingress troubleshooting page. The other rows are that
page's next actions.

## Not this skill

Do not generate a key. Do not take, store, or repeat a Tailscale OAuth
secret. Do not claim Free, or a non-native runtime, can use either path.
Do not claim revoke or withdraw ends the job. Force stop is not a public
customer action. Ending the job sooner is outside this skill.

Report a fingerprint list only when the JSON you just read contains that
field. Do not say the print-command JSON includes a list it did not print.

Share identifiers and timestamps with support. Never share private keys,
bearer tickets, session files, or secret values.
