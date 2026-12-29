# Command boundary

Read this while discovering. It is not a second workflow.

## The one command

```sh
proof liskov capabilities --json --no-analytics
```

Always pass `--json` and `--no-analytics`. Flag order is `--json`, then `--no-analytics`.

When the user changes organization, run the same command again. Put `--organization ORG` before `--json`, or set `LISKOV_ORGANIZATION`. Do not drop `--no-analytics`.

```sh
proof liskov capabilities --organization ORG --json --no-analytics
```

`ORG` is the selector the user named. This does not change the session default.

The command reads the stored session and the organization's capabilities. It does not create an Application, publish, deploy, reserve, or charge.

Stdout of a completed run is one JSON object. Parsers use that object. Exit 0 when `ok` is true. Exit 1 when `ok` is false.

There is no second capabilities command and no second validator. Do not copy a schema into this skill.

## Commands that are not discovery

Do not run validate, create, import, publish, explain, source binding, pause, resume, run, or custody from this skill. Do not probe `--help` to invent a version. A refusal from another command is not a capabilities result.

`organization use` changes the session default. Run it only when the user asked to change that default.
