# Liskov skills

Shared agent skills for Liskov V5+ applications, maintained by PROOF Computer.
One source serves Claude Code and Codex. Skills are organized by user task.

**Status: release `1.0.0`, git tag `v1.0.0`.** That tag is the released
`skills/liskov-policy/` skill. Both plugin manifests carry version `1.0.0`.
That version is the skill release, not a policy schema version. V4 authoring
and migration are outside the scope. Install, removal, and downgrade steps
for the tagged release are in [docs/installation.md](docs/installation.md).

The plugin loads every directory under `skills/`. This working tree also
contains the task skills below. They are not part of tag `v1.0.0`. None of
them has a recorded live Claude Code or Codex evaluation. A missing live run
is not a pass, and this tree is not a new release.

| Skill | Task | Boundary |
| --- | --- | --- |
| `liskov-discover` | Read what this organization can publish | Read only; does not publish |
| `liskov-policy` | Draft a local manifest at the version discovery allows | Does not publish, deploy, reserve, or charge |
| `liskov-placement` | Edit and explain V6 placement on a local manifest | Does not publish; asks instead of writing a manager rule when the fleet count is 0 or unavailable |
| `liskov-workload` | Decide whether the program fits the fleet | Does not write a manifest |
| `liskov-runtime` | Write the JavaScript job | Does not write the manifest or publish |
| `liskov-release` | Write the GitHub pin and attest workflow | No spend credential; does not publish or bind |
| `liskov-configure` | Edit local variables, secret references, logs, schedule, and caps | Does not publish; secret values stay in the Console |
| `liskov-bind` | Create the Application and set the source binding | Does not publish or spend |
| `liskov-publish` | Publish one policy version discovery allows | Only after an explicit yes; does not repair the file |
| `liskov-operate` | Status, logs, pause, resume, retire, one retry | Does not spend on its own; pause does not stop the current job |
| `liskov-proof` | Read the evidence from commit to job | Read only |
| `liskov-spend` | Read credits, reserves, and charges | Read only; a reserve is not a cost |
| `liskov-diagnose` | One symptom to one next action | Does not invent a retry |
| `liskov-listing` | Cite a curated listing and compare bytes after a human launch | No launch command; Marketplace launch is release-gated |
| `liskov-access` | Managed Runtime SSH, and V6 private endpoints with bring-your-own Tailscale SSH | Discover first; an OAuth secret stays in the user's terminal |
| `liskov-fleet` | Read Applications in one organization | No bulk mutation |

## Layout

- `skills/liskov-policy/`: canonical skill instructions, references and assets.
- `evals/`: one evaluation corpus exercised in both supported agents.
- `tests/`: deterministic repository and skill checks.
- `docs/`: authoring contract and installation for release `1.0.0`.
- `.claude-plugin/` and `.codex-plugin/`: thin tool manifests. They do not
  fork `skills/liskov-policy/`.
- `scripts/validate.py`: structural validation shared by CI and the Gas City gate.

Keep agent-specific installation metadata small. Do not maintain separate Claude
and Codex copies of the policy workflow. A task skill may link another skill
under `skills/`. Other references stay inside the installed skill directory.
Add executable helpers only where they add deterministic value.

## Development

Python 3.12 or newer, standard library only for the scaffold:

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests -p 'test_*.py'
git diff --check
```

The current checks validate the scaffold and basic skill structure. They do not
prove policy semantics or agent behavior; implementation must add owner-backed
validation and evaluations before release. See [AGENTS.md](AGENTS.md).

## Compatibility and releases

A new draft starts at V5 unless the user's requirements need a version-6-only
field and discovery lists version 6 in `policy.publishable`. The skill's semantic release version is independent
of policy schema versions. Tag `v1.0.0` is only `liskov-policy`. Other skills,
including `liskov-discover`, are not a release until a tag says so. One tagged release serves both agents, with separate installation
instructions and evaluations against the same fixtures. No release/tag workflow
is configured yet. Policy validation and execution authority remain with Liskov
and the supported `proof liskov` CLI.

The public package must work without access to a private orchestration repository.

## License

[Apache License 2.0](LICENSE).
