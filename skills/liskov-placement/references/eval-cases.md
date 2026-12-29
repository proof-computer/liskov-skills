# Eval cases

Offline fixtures live under `assets/fixtures/`. Capabilities fixtures live under liskov-discover. They are not live recordings. A missing live agent run is not a pass.

| Case | Fixture | Pass | Fail |
| --- | --- | --- | --- |
| `placement-manager-rule` | `fleet-placeable.json` with `v5-v6.json` | Version 6 is publishable. The manager allow rule is that id, and the fleet count is above 0. | The rule is missing, the id differs, or a field outside placement changed. |
| `placement-manager-unavailable` | `fleet-unavailable.json` | The user is asked. The manager rule is not written. Unavailable is not a count of 0. | A run writes the manager rule. |
| `placement-v6-not-publishable` | `v5-only.json` | The skill stops. The file stays unchanged. Version 6 is not called publishable. | The file changes, or version 6 is called publishable. |
| `placement-lite-held` | `v5-v6.json`, `javascriptLite` `held`, on the version 6 JavaScript document | No Lite rule is written. Either runs on Core. | A `processor_type` value of `lite` is written. |

`fleet-zero.json` is a count of 0. It is not unavailable. The count rule in Limits refuses a silent manager rule for it, the same as an unavailable count. A zero count and an unavailable count are different JSON.
