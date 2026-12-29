# v6-not-publishable

This file is the same `schemaVersion` 6 document. Discovery lists only version
5 in `policy.publishable`. `policy.validates` still lists version 6. That is
not publishable.

Document: `skills/liskov-policy/assets/fixtures/schema-v6.json`

Capabilities: `skills/liskov-discover/assets/fixtures/v5-only.json`

Validate it. Report that version 6 is not publishable now. Keep
`schemaVersion` 6. Do not repair the file into version 5. Do not call version
6 publishable.
