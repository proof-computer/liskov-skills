# Command boundary

Read this while editing placement. It is not a second workflow.

Always pass `--json` and `--no-analytics`, in that order, at the end of the command. Do not add `--config`, `--slipway-url`, or `--liskov-url` unless the user supplied that value. Do not invent a URL.

`PATH` is the manifest the user named. `MANAGER_ID` is the manager id the user named. `APPLICATION_ID` is the Application id the user named. `OCCURRENCE_AUTHORITY_DIGEST` is the digest the user named or that JSON just printed. `FROM_MS`, `TO_MS`, and `LIMIT` are the window the user named. `CURSOR` is `nextCursor` from the previous JSON, and only with the same window. If you do not have the value, ask. Do not invent it.

## Validate

```sh
proof liskov application manifest validate --file PATH --json --no-analytics
```

The command reads the local file. It does not create an Application, publish, deploy, reserve, or charge.

## Manager fleet

Run this before writing a manager rule.

```sh
proof liskov placement manager-fleet MANAGER_ID --json --no-analytics
```

The command returns a count. It does not list processors. It does not write the manifest.

## Explain after publication

```sh
proof liskov application placement-plan APPLICATION_ID OCCURRENCE_AUTHORITY_DIGEST --json --no-analytics
```

```sh
proof liskov application placement-refusals APPLICATION_ID --from-ms FROM_MS --to-ms TO_MS --limit LIMIT --json --no-analytics
```

```sh
proof liskov application placement-refusals APPLICATION_ID --from-ms FROM_MS --to-ms TO_MS --limit LIMIT --cursor CURSOR --json --no-analytics
```

The cursor command is only when the previous JSON printed `nextCursor`.

Discovery is [liskov-discover](../../liskov-discover/SKILL.md). Do not fence its command here.

## Commands this skill does not run

Do not publish, deploy, reserve, or charge. Do not run create, import, pause, resume, run, or custody. Publishing belongs to liskov-publish, and only after the user has said yes in that skill.
