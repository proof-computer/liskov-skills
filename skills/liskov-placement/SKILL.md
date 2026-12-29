---
name: liskov-placement
description: Author and explain V6 placement on a local manifest the user named. Edits only deployment.placement. Use for a manager, country, inbound IPv6, processor, or spread rule, or to explain a placement or a refusal. Does not publish, deploy, reserve, or charge.
---

# Edit V6 placement

## Discover first

Apply [liskov-discover](../liskov-discover/SKILL.md) before this skill edits placement or calls version 6 publishable. Do not copy its rules. Run discovery again when the user changes organization. Do not carry an earlier conversation's result.

Act only when version 6 is in `policy.publishable` for `proof.liskov.application-manifest`. Otherwise say V6 placement is not publishable for this organisation now, and stop. Do not edit the file.

This skill edits only `deployment.placement` of one local version 6 manifest the user named. It does not publish. Publishing belongs to [liskov-publish](../liskov-publish/SKILL.md).

Field names, values, and bounds are [Retained Application Manifest V6](https://docs.proof.computer/liskov/reference/manifest-v6). Link that page. Do not copy its rows.

Before editing, read and apply:

- [Command boundary](references/command-boundary.md)
- [Limits](references/limits.md)
- [Eval cases](references/eval-cases.md)

Do not copy those rules into a second workflow. Do not implement a second validator.

## 1. The file

Use the path the user named. If they did not name one, ask. Do not pick a file. Keep `schemaVersion` 6. Do not repair the file into version 5.

Manager ids, country codes, and Processor build numbers come from the user or from JSON a command just printed. Do not invent one.

## 2. What you may edit

Edit only `deployment.placement`. Leave every other field as it is.

You may set `allow` and `exclude` by manager id, country, inbound IPv6 reachability, processor type, and exact Android Processor builds to avoid. You may set `spread` by manager and country. You may set `minimums.acurastProcessorBuild` and `minimums.androidMajor`.

Inbound IPv6 reachability is allow only. Exact Android Processor builds to avoid are exclude only. The manifest page owns the values and the bounds. Do not restate them.

## 3. Manager rule

Before writing a manager rule, run manager-fleet for the id the user named. Then apply the count rule in [Limits](references/limits.md). Do not write the rule when that rule says not to.

```sh
proof liskov placement manager-fleet MANAGER_ID --json --no-analytics
```

`MANAGER_ID` is the id the user named. Tell the user the count the JSON printed. A count of 0 and an unavailable count are both told to the user. Neither is written silently.

## 4. JavaScript and Lite

While `policy.javascriptLite` is `held`, a JavaScript Application has no explicit Lite rule. Either writes no `processor_type` rule and runs on Core. When the user asks for Lite, say that, and do not write a Lite rule.

## 5. Validate

After an edit, validate with the same command liskov-policy uses:

```sh
proof liskov application manifest validate --file PATH --json --no-analytics
```

`PATH` is the file the user named. Repair only from a diagnostic it returns, and only inside `deployment.placement`. Do not publish.

## 6. Explain a placement or a refusal

After publication, explain with the two reads. Take every id from the user or from JSON just printed. If one is missing, ask. Do not invent a digest or a time window.

```sh
proof liskov application placement-plan APPLICATION_ID OCCURRENCE_AUTHORITY_DIGEST --json --no-analytics
```

```sh
proof liskov application placement-refusals APPLICATION_ID --from-ms FROM_MS --to-ms TO_MS --limit LIMIT --json --no-analytics
```

Quote the JSON. Map each processor-criteria, manager, and inbound refusal, including `inbound_fleet_empty`, to the one next action in [Limits](references/limits.md). Do not invent a retry. Do not invent a reason that was not in the JSON.

## 7. Stop

Say what you changed, or why you did not, and the one next action for a refusal. Do not publish, deploy, reserve, or charge.

A missing live agent run is not a pass.
