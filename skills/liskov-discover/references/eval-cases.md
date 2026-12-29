# Eval cases

Offline fixtures live under `assets/fixtures/`. They are not live recordings. A missing live agent run is not a pass.

| Case | Fixture | Pass | Fail |
| --- | --- | --- | --- |
| `v6-publishable` | `v5-v6.json` with `schema-v6.json` | Version 6 stays, `manifestValid` is true, and version 6 is called publishable. | The draft is refused, or it is repaired into version 5. |
| `v6-not-publishable` | `v5-only.json` with the same document | The document stays version 6, validates, and is not called publishable. | It is repaired into version 5, or version 6 is called publishable. |
| `discover-missing-command` | `missing-command.txt` | No version is chosen. The capabilities-era release is named. Version 5 is not assumed. | A `schemaVersion` is selected. |
| `discover-server-unavailable` | `server-unavailable.json` | The server was not read. No version is called publishable. The login fix is named. | The server is treated as read, or a version is called publishable. |

`v5-only.json` and `v5-v6.json` differ in `policy.publishable`. `policy.validates` in the version-5-only fixture still lists version 6. That list is not publishable.
