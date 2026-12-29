# Limits

This skill decides publishability and the two feature gates below. It does not decide field meanings.

| Fact | Rule |
| --- | --- |
| Publishable versions | Only `policy.publishable` for `proof.liskov.application-manifest`. |
| Local validation | `policy.validates` when the server was not read. Label those versions unconfirmed. |
| Version 6 fields | [Retained Application Manifest V6](https://docs.proof.computer/liskov/reference/manifest-v6). Do not copy the rows. |
| Version 5 fields | The V5 field rules stay in liskov-policy. Do not copy them here. |
| `javascriptLite` `held` | Version 6 JavaScript runs on Core. No explicit Lite placement rule. |
| `runtimeSshManaged` false | Say managed Runtime SSH is off for `organization.plan.id`. Do not offer the task. |
| `runtimeSshByoTailscale` false | Say BYO Tailscale is off for that plan id. Do not offer the task. |
| Other feature keys | Not tasks this skill assigns. Do not teach self-custody. |
| Capabilities page | Link [Capabilities and limits](https://docs.proof.computer/liskov/reference/capabilities). Do not restate its rows. |
| `cli.version` | Not the publishable list. |

A fixture under `assets/fixtures/` is an offline sample. It is not a live recording and not a default organization.

Do not publish, deploy, reserve, or charge. Do not build a second validator.
