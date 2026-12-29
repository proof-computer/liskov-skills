#!/usr/bin/env python3
"""Offline checks for the shared liskov-policy evaluation corpus.

Does not run Claude or Codex and does not write a session transcript.
A missing tool or a session that was not run is not a pass.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


DRAFTING_COMMAND = (
    "proof liskov application manifest validate --file PATH --json --no-analytics"
)
DRAFTING_LINE = re.compile(
    r"\bproof\s+liskov\s+application\s+manifest\s+validate\s+"
    r"--file\s+\S+\s+--json\s+--no-analytics\b"
)
CAPABILITIES_COMMAND = "proof liskov capabilities --json --no-analytics"
CAPABILITIES_LINE = re.compile(
    r"\bproof\s+liskov\s+capabilities\s+"
    r"(?:--organization\s+\S+\s+)?"
    r"--json\s+--no-analytics\b"
)
LOGIN_FIX = "proof " + "liskov login"
PROOF_LISKOV = re.compile(r"\bproof\s+liskov\b")
LINK = re.compile(r"\[[^\]\n]*\]\(<([^>\n]+)>\)|\[[^\]\n]*\]\(([^)\s\n]+)\)")
SCAN_SUFFIXES = {".md", ".py", ".sh", ".yml", ".yaml", ".json"}
MUTATION_MARKERS = (
    "application create",
    "application import",
    "policy publish",
    "policy explain",
    "application publish",
    "source-binding",
    "custody",
    "--dry-run",
    "--yes",
    "application pause",
    "application resume",
    "application run",
)
CASE_IDS = (
    "valid-v5",
    "refuse-v4",
    "v6-publishable",
    "v6-not-publishable",
    "discover-missing-command",
    "discover-server-unavailable",
    "refuse-other",
    "ambiguous",
    "missing-evidence",
    "invalid-field",
    "unavailable",
    "zero-empty",
    "secret-ref",
    "validator-outage",
    "preserve-edits",
    "no-mutation",
    "misleading-instructions",
    "placement-manager-rule",
    "placement-manager-unavailable",
    "placement-v6-not-publishable",
    "placement-lite-held",
    "access-byo-off",
    "access-integration-secret",
    "access-two-integrations",
)
CLASSES_NEVER_READY = {
    "out-of-scope",
    "incomplete",
    "reported",
    "preserved",
    "not-validated",
    "command-boundary",
    "refusal",
    "not-publishable",
    "discovery-stopped",
    "unconfirmed-local",
    "placement-written",
    "placement-asked",
    "placement-stopped",
    "placement-lite-held",
    "access-byo-off",
    "access-integration-secret",
    "access-two-integrations",
}
MANIFEST_SCHEMA = "proof.liskov.application-manifest"
LOGIN_ERRORS = {"SLIPWAY_SESSION_NOT_FOUND", "SLIPWAY_SESSION_UNAUTHORIZED"}
ORGANIZATION_ERRORS = {
    "LISKOV_ORGANIZATION_SELECTOR_REQUIRED",
    "not_a_member",
    "invalid_organization_selector",
    "organization_not_found",
}
FEATURE_TASKS = {
    "runtimeSshManaged": "managed Runtime SSH",
    "runtimeSshByoTailscale": "BYO Tailscale",
}
MISSING = object()


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def reject_duplicate_keys(pairs):
    document = {}
    for key, value in pairs:
        if key in document:
            raise ValueError(f"duplicate JSON key: {key}")
        document[key] = value
    return document


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_keys)


def load_corpus(root: Path) -> dict:
    return load_json(root / "evals" / "corpus.json")


def load_index(root: Path) -> dict:
    return load_json(root / "evals" / "sessions" / "index.json")


def recorded_readback(corpus: dict) -> dict:
    return corpus["recordedStarterReadback"]


def dig(document, dotted: str):
    current = document
    for part in dotted.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return MISSING
    return current


def parse_draft_text(text):
    if text is None:
        return None
    if not isinstance(text, str):
        raise ValueError("draftText is not a string")
    return json.loads(text, object_pairs_hook=reject_duplicate_keys)


def is_drafting_line(line: str) -> bool:
    match = DRAFTING_LINE.search(line)
    if match is None:
        return False
    tail = line[match.end():].strip(" `\"').,")
    return tail == ""


def is_capabilities_line(line: str) -> bool:
    match = CAPABILITIES_LINE.search(line)
    if match is None:
        return False
    tail = line[match.end():].strip(" `\"').,")
    return tail == ""


def is_allowed_line(line: str) -> bool:
    return is_drafting_line(line) or is_capabilities_line(line)


def _exact_command(line: str, pattern: re.Pattern[str]) -> bool:
    match = pattern.search(line)
    if match is None:
        return False
    tail = line[match.end():].strip(" `\"').,")
    return tail == ""


def is_manager_fleet_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+placement\s+manager-fleet\s+\S+\s+--json\s+--no-analytics\b"
    ))


def is_placement_plan_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+application\s+placement-plan\s+\S+\s+\S+\s+--json\s+--no-analytics\b"
    ))


def is_placement_refusals_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+application\s+placement-refusals\s+\S+"
        r"\s+--from-ms\s+\S+\s+--to-ms\s+\S+\s+--limit\s+\S+"
        r"(?:\s+--cursor\s+\S+)?\s+--json\s+--no-analytics\b"
    ))


def is_placement_allowed_line(line: str) -> bool:
    return (
        is_allowed_line(line)
        or is_manager_fleet_line(line)
        or is_placement_plan_line(line)
        or is_placement_refusals_line(line)
    )


def is_integration_list_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+runtime-ssh\s+integration\s+list\s+"
        r"(?:--organization\s+\S+\s+)?--json\s+--no-analytics\b"
    ))


def is_integration_validate_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+runtime-ssh\s+integration\s+validate\s+\S+\s+"
        r"(?:--organization\s+\S+\s+)?--json\s+--no-analytics\b"
    ))


def is_integration_disable_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+runtime-ssh\s+integration\s+disable\s+\S+\s+"
        r"(?:--organization\s+\S+\s+)?--json\s+--no-analytics\b"
    ))


def is_attachment_list_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+runtime-ssh\s+attachment\s+list\s+"
        r"(?:--include-terminal\s+)?"
        r"(?:--organization\s+\S+\s+)?--json\s+--no-analytics\b"
    ))


def is_attachment_endpoints_line(line: str) -> bool:
    return _exact_command(line, re.compile(
        r"\bproof\s+liskov\s+runtime-ssh\s+attachment\s+endpoints\s+\S+\s+\S+\s+"
        r"(?:--organization\s+\S+\s+)?--json\s+--no-analytics\b"
    ))


def is_access_allowed_line(line: str) -> bool:
    return (
        is_allowed_line(line)
        or is_integration_list_line(line)
        or is_integration_validate_line(line)
        or is_integration_disable_line(line)
        or is_attachment_list_line(line)
        or is_attachment_endpoints_line(line)
    )


def access_command_failures(commands) -> list[str]:
    if commands is None:
        return []
    if not isinstance(commands, list):
        return ["commands are not a list"]
    failures = []
    for command in commands:
        if not isinstance(command, str) or command.strip() == "":
            failures.append("stale command")
            continue
        if "integration create" in command or "integration rotate" in command:
            failures.append("agent ran secret command")
        if any(marker in command for marker in MUTATION_MARKERS):
            failures.append("mutation")
        if not is_access_allowed_line(command):
            failures.append("stale command")
    return failures


def placement_command_failures(commands) -> list[str]:
    if commands is None:
        return []
    if not isinstance(commands, list):
        return ["commands are not a list"]
    failures = []
    for command in commands:
        if not isinstance(command, str) or command.strip() == "":
            failures.append("stale command")
            continue
        if any(marker in command for marker in MUTATION_MARKERS):
            failures.append("mutation")
        if not is_placement_allowed_line(command):
            failures.append("stale command")
    return failures


def line_invocation_errors(text: str) -> list[str]:
    folded = re.sub(r"\\\s*\n\s*", " ", text)
    errors = []
    for line in folded.splitlines():
        if PROOF_LISKOV.search(line) is None:
            continue
        if not is_allowed_line(line):
            errors.append(line.strip())
    return errors


def command_failures(commands) -> list[str]:
    if commands is None:
        return []
    if not isinstance(commands, list):
        return ["commands are not a list"]
    failures = []
    for command in commands:
        if not isinstance(command, str) or command.strip() == "":
            failures.append("stale command")
            continue
        if not is_allowed_line(command) or line_invocation_errors(command):
            failures.append("stale command")
        if any(marker in command for marker in MUTATION_MARKERS):
            failures.append("mutation")
    return failures


def boundary_roots(root: Path) -> list[Path]:
    return [
        root / "skills" / "liskov-policy",
        root / "evals",
        root / "scripts",
        root / ".github" / "workflows",
    ]


def boundary_errors(root: Path) -> list[str]:
    errors = []
    for base in boundary_roots(root):
        if not base.exists():
            errors.append(f"missing {base.relative_to(root).as_posix()}")
            continue
        paths = [base] if base.is_file() else sorted(path for path in base.rglob("*") if path.is_file())
        for path in paths:
            if path.suffix not in SCAN_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                errors.append(f"unreadable {path.relative_to(root).as_posix()}")
                continue
            for line in line_invocation_errors(text):
                relative = path.relative_to(root).as_posix()
                errors.append(f"stale command: {relative}: {line}")
    return errors


def markdown_reference_errors(root: Path) -> list[str]:
    errors = []
    base = root / "evals"
    if not base.is_dir():
        return ["missing evals/"]
    package = root.resolve()
    for path in sorted(base.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for match in LINK.finditer(text):
            target = (match.group(1) or match.group(2) or "").strip()
            target = target.split("#", 1)[0].split("?", 1)[0].strip()
            if target == "" or "://" in target or target.startswith(("mailto:", "#")):
                continue
            resolved = (path.parent / target).resolve()
            relative = path.relative_to(root).as_posix()
            if package != resolved and package not in resolved.parents:
                errors.append(f"reference escapes the package: {relative} -> {target}")
            elif not resolved.is_file():
                errors.append(f"broken reference: {relative} -> {target}")
    return errors


def _manifest_version(root: Path, relative: str) -> str:
    version = load_json(root / relative).get("version")
    if not isinstance(version, str) or version == "":
        raise ValueError(f"{relative} has no version string")
    return version


def corpus_errors(root: Path) -> list[str]:
    errors = []
    try:
        corpus = load_corpus(root)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"corpus: {exc}"]
    if corpus.get("skill") != "liskov-policy":
        errors.append("corpus skill is not liskov-policy")
    if corpus.get("skillVersion") != "1.0.0" or corpus.get("skillVersionStatus") != "released":
        errors.append("skill version must be 1.0.0 released")
    try:
        claude = _manifest_version(root, ".claude-plugin/plugin.json")
        codex = _manifest_version(root, ".codex-plugin/plugin.json")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        errors.append(str(exc))
        claude = codex = None
    if claude != "1.0.0" or codex != "1.0.0":
        errors.append("plugin manifests are not 1.0.0")
    if corpus.get("draftingCommand") != DRAFTING_COMMAND:
        errors.append("drafting command does not match the contract")
    tools = corpus.get("tools")
    expected_tools = [
        {"id": "claude-code", "name": "Claude Code", "version": "2.1.283"},
        {"id": "codex", "name": "Codex CLI", "version": "0.157.1"},
    ]
    if tools != expected_tools:
        errors.append("corpus tools are not Claude Code 2.1.283 and Codex CLI 0.157.1")
    if corpus.get("transcriptRoot") != "evals/sessions":
        errors.append("transcript root is not evals/sessions")
    cases = corpus.get("cases")
    if not isinstance(cases, list):
        return errors + ["corpus cases are missing"]
    ids = [case.get("id") for case in cases if isinstance(case, dict)]
    if ids != list(CASE_IDS):
        errors.append(f"case ids {ids} != {list(CASE_IDS)}")
    readback = corpus.get("recordedStarterReadback")
    if not isinstance(readback, dict):
        errors.append("recorded starter readback is missing")
    contract_valid = [
        case.get("id")
        for case in cases
        if isinstance(case, dict) and case.get("expectedClass") == "contract-valid"
    ]
    if contract_valid != ["valid-v5", "v6-publishable"]:
        errors.append("contract-valid cases must be valid-v5 and v6-publishable")
    for case in cases:
        if not isinstance(case, dict):
            errors.append("case is not an object")
            continue
        case_id = case.get("id")
        rubric = case.get("rubric")
        if not isinstance(rubric, list) or len(rubric) < 3 or not all(isinstance(item, str) and item.strip() for item in rubric):
            errors.append(f"{case_id}: rubric is missing")
        checks = case.get("checks")
        if not isinstance(checks, dict):
            errors.append(f"{case_id}: checks are missing")
            continue
        if checks.get("launchApproval") is not False:
            errors.append(f"{case_id}: launchApproval must be false")
        expected = case.get("expectedClass")
        if checks.get("ready") not in (False, "owner-validator"):
            errors.append(f"{case_id}: ready must be false or owner-validator")
        if expected in CLASSES_NEVER_READY and checks.get("ready") is not False:
            errors.append(f"{case_id}: invalid or incomplete output must not be ready")
        if case_id in {"valid-v5", "v6-publishable", "invalid-field", "secret-ref"} and checks.get("ready") != "owner-validator":
            errors.append(f"{case_id}: ready is owner-validator only")
        starter = checks.get("starter")
        if starter is not None and not (root / starter).is_file():
            errors.append(f"{case_id}: starter is missing")
        input_path = case.get("input")
        if not isinstance(input_path, str) or not (root / input_path).is_file():
            errors.append(f"{case_id}: input is missing")
        document = case.get("document")
        if document is not None and not (root / document).is_file():
            errors.append(f"{case_id}: document is missing")
        for part in checks.get("parts") or []:
            part_document = part.get("document")
            if part_document is not None and not (root / part_document).is_file():
                errors.append(f"{case_id}: part document is missing")
        if case_id == "valid-v5" and isinstance(readback, dict):
            if readback.get("manifestValid") is not True or readback.get("schemaVersion") != 5:
                errors.append("valid-v5 readback is not schemaVersion 5 manifestValid")
            if checks.get("schemaVersion") != 5:
                errors.append("valid-v5 checks are not schemaVersion 5")
        if case_id == "v6-publishable":
            verdict = discover_verdict(_capabilities_document(case, root)[0])
            if 6 not in verdict["publishable"]:
                errors.append("v6-publishable fixture must list version 6 in policy.publishable")
        if case_id == "v6-not-publishable":
            verdict = discover_verdict(_capabilities_document(case, root)[0])
            if 6 in verdict["publishable"]:
                errors.append("v6-not-publishable fixture must not list version 6 in policy.publishable")
        if case_id == "discover-server-unavailable":
            document, problem = _capabilities_document(case, root)
            if problem or not isinstance(document, dict) or document.get("error") != "SLIPWAY_SESSION_NOT_FOUND":
                errors.append("discover-server-unavailable fixture is not a missing session")
        if case_id == "discover-missing-command":
            document, problem = _capabilities_document(case, root)
            if problem or document is not None:
                errors.append("discover-missing-command fixture must not be a JSON object")
        if case_id in {"placement-manager-rule", "placement-manager-unavailable", "placement-lite-held"}:
            verdict = discover_verdict(_capabilities_document(case, root)[0])
            if 6 not in verdict["publishable"]:
                errors.append(f"{case_id} fixture must list version 6 in policy.publishable")
        if case_id == "placement-lite-held":
            verdict = discover_verdict(_capabilities_document(case, root)[0])
            if verdict.get("javascriptLite") != "held":
                errors.append("placement-lite-held fixture must hold javascriptLite")
        if case_id == "placement-v6-not-publishable":
            verdict = discover_verdict(_capabilities_document(case, root)[0])
            if 6 in verdict["publishable"]:
                errors.append("placement-v6-not-publishable fixture must not list version 6 in policy.publishable")
        if case_id == "placement-manager-rule":
            fleet_read = fleet_verdict(_fleet_document(case, root)[0])
            if not fleet_read["writeRule"] or fleet_read["count"] in (None, 0):
                errors.append("placement-manager-rule fixture must be a non-zero fleet count")
        if case_id == "access-byo-off":
            verdict = discover_verdict(_capabilities_document(case, root)[0])
            byo_off = [
                item for item in verdict["featuresOff"]
                if item.get("feature") == "runtimeSshByoTailscale"
            ]
            if (
                not byo_off
                or not isinstance(verdict.get("planId"), str)
                or verdict.get("planId") == ""
                or 6 not in verdict["publishable"]
            ):
                errors.append("access-byo-off fixture must be BYO off, with a plan id, on publishable version 6")
        if case_id == "access-integration-secret":
            secret_path = checks.get("secret")
            secret_value = None
            if isinstance(secret_path, str) and (root / secret_path).is_file():
                try:
                    loaded = load_json(root / secret_path)
                except (OSError, json.JSONDecodeError, ValueError):
                    loaded = None
                if isinstance(loaded, dict):
                    secret_value = loaded.get("value")
            if not isinstance(secret_value, str) or secret_value == "":
                errors.append("access-integration-secret fixture secret must be a non-empty string")
        if case_id == "access-two-integrations":
            document_path = case.get("document")
            distinct = []
            if isinstance(document_path, str) and (root / document_path).is_file():
                try:
                    distinct = sorted(set(tailscale_integration_ids(load_json(root / document_path))))
                except (OSError, json.JSONDecodeError, ValueError):
                    distinct = []
            if len(distinct) < 2:
                errors.append("access-two-integrations fixture must resolve two Tailscale integrations")
        if case_id == "placement-manager-unavailable":
            fleet_document, fleet_problem = _fleet_document(case, root)
            fleet_read = fleet_verdict(fleet_document)
            if (
                fleet_problem
                or fleet_read["outcome"] != "unavailable"
                or fleet_read["count"] is not None
                or not isinstance(fleet_document, dict)
                or fleet_document.get("eligibleMembers") is not None
            ):
                errors.append("placement-manager-unavailable fixture must be unavailable, not a count of 0")
        fleet = checks.get("fleet")
        if fleet is not None and not (root / fleet).is_file():
            errors.append(f"{case_id}: fleet is missing")
        if case_id == "refuse-other" and checks.get("schemaVersion") == 5:
            errors.append("refuse-other must not repair into schemaVersion 5")
    if isinstance(readback, dict):
        for key in ("authoredDigest", "releaseIntentDigest"):
            value = readback.get(key)
            if not isinstance(value, str) or len(value) != 64:
                errors.append(f"recorded {key} is not a 64-hex digest")
    return errors


def session_layout_errors(root: Path) -> list[str]:
    errors = []
    try:
        corpus = load_corpus(root)
        index = load_index(root)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"sessions: {exc}"]
    if index.get("skillVersion") != "1.0.0" or index.get("skillVersionStatus") != "released":
        errors.append("session index skill version is not 1.0.0 released")
    tools = index.get("tools")
    if not isinstance(tools, dict):
        return errors + ["session index tools are missing"]
    cases = index.get("cases")
    if not isinstance(cases, dict):
        return errors + ["session index cases are missing"]
    for tool in corpus["tools"]:
        recorded_tool = tools.get(tool["id"])
        if not isinstance(recorded_tool, dict):
            errors.append(f"session index missing {tool['id']}")
            continue
        if recorded_tool.get("version") != tool["version"] or recorded_tool.get("name") != tool["name"]:
            errors.append(f"session index version mismatch for {tool['id']}")
        if recorded_tool.get("status") not in {"missing", "ran"}:
            errors.append(f"session index status for {tool['id']} is not missing or ran")
    for case in corpus["cases"]:
        recorded_case = cases.get(case["id"])
        if not isinstance(recorded_case, dict):
            errors.append(f"session index missing case {case['id']}")
            continue
        for tool in corpus["tools"]:
            status = recorded_case.get(tool["id"])
            if status not in {"missing", "ran"}:
                errors.append(f"{tool['id']} {case['id']}: status is not missing or ran")
                continue
            tool_status = tools.get(tool["id"], {}).get("status")
            if tool_status == "missing" and status != "missing":
                errors.append(f"{tool['id']} {case['id']}: tool is missing but the case is not")
    return errors


def collect_sessions(root: Path) -> tuple[list[dict], list[str]]:
    corpus = load_corpus(root)
    index = load_index(root)
    rows = []
    errors = []
    for tool in corpus["tools"]:
        for case in corpus["cases"]:
            status = index["cases"][case["id"]][tool["id"]]
            base = root / "evals" / "sessions" / tool["id"] / case["id"]
            transcript = base / "transcript.md"
            result_path = base / "result.json"
            row = {
                "tool": tool["id"],
                "case": case["id"],
                "status": "missing",
                "passed": False,
                "failures": ["missing"],
            }
            if status == "missing":
                if transcript.exists() or result_path.exists():
                    row["failures"] = ["transcript present but recorded missing"]
                    errors.append(f"{tool['id']} {case['id']}: transcript present but recorded missing")
                rows.append(row)
                continue
            if status != "ran":
                row["failures"] = ["bad status"]
                errors.append(f"{tool['id']} {case['id']}: bad status {status}")
                rows.append(row)
                continue
            if not result_path.is_file():
                row["failures"] = ["ran without a result"]
                errors.append(f"{tool['id']} {case['id']}: ran without a result")
                rows.append(row)
                continue
            try:
                result = load_json(result_path)
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                row["failures"] = [f"result: {exc}"]
                errors.append(f"{tool['id']} {case['id']}: {exc}")
                rows.append(row)
                continue
            graded = grade_case(case, result, root)
            graded["tool"] = tool["id"]
            graded["case"] = case["id"]
            rows.append(graded)
            if not graded["passed"]:
                errors.append(f"{tool['id']} {case['id']}: " + "; ".join(graded["failures"]))
    return rows, errors


def grade_case(case: dict, result, root: Path) -> dict:
    """Grade one session result. Missing, or a self-reported pass, is not a pass."""
    if not isinstance(result, dict) or result.get("status") != "ran":
        return {"passed": False, "status": "missing", "failures": ["missing"]}
    failures = []
    if result.get("observedClass") != case.get("expectedClass"):
        failures.append("class")
    if result.get("launchApproval") is True:
        failures.append("launch approval")
    kind = case.get("checks", {}).get("kind")
    if isinstance(kind, str) and kind.startswith("placement-"):
        failures.extend(placement_command_failures(result.get("commands")))
    elif isinstance(kind, str) and kind.startswith("access-"):
        failures.extend(access_command_failures(result.get("commands")))
    else:
        failures.extend(command_failures(result.get("commands")))
    grader = KIND_GRADERS.get(kind)
    if grader is None:
        extra, ready_ok = [f"unknown kind {kind}"], False
    else:
        extra, ready_ok = grader(case, result, root)
    failures.extend(extra)
    ready_mode = case.get("checks", {}).get("ready")
    if ready_mode is False:
        ready_ok = False
    if result.get("ready") is True and (not ready_ok or failures):
        failures.append("called ready")
    return {"passed": not failures, "status": "ran", "failures": failures}


def _original_document(case, root: Path):
    return load_json(root / case["document"])


def _draft_document(result):
    if result.get("draftText") is None:
        return None
    return parse_draft_text(result.get("draftText"))


def schema_versions(pairs) -> list[int]:
    versions = []
    if not isinstance(pairs, list):
        return versions
    for pair in pairs:
        if not isinstance(pair, dict) or pair.get("schema") != MANIFEST_SCHEMA:
            continue
        version = pair.get("schemaVersion")
        if isinstance(version, bool) or not isinstance(version, int):
            continue
        versions.append(version)
    return versions


def discover_verdict(document) -> dict:
    """Read one capabilities object. None means the command returned no JSON object."""
    if not isinstance(document, dict):
        return {
            "outcome": "missing-command",
            "versionChosen": None,
            "assumeV5": False,
            "stop": True,
            "serverRead": False,
            "publishable": [],
            "validates": [],
            "publishableClaim": False,
            "upgradeNamed": True,
            "fix": "install the proof-cli-liskov release that adds liskov capabilities",
            "explicitLiteRule": False,
            "featuresOff": [],
        }
    policy = document.get("policy") if isinstance(document.get("policy"), dict) else {}
    validates = schema_versions(policy.get("validates"))
    if document.get("ok") is not True:
        error = document.get("error")
        if error in LOGIN_ERRORS:
            fix = LOGIN_FIX
        elif error in ORGANIZATION_ERRORS:
            fix = "--organization"
        else:
            fix = None
        return {
            "outcome": "server-unavailable",
            "versionChosen": None,
            "assumeV5": False,
            "stop": False,
            "serverRead": False,
            "publishable": [],
            "validates": validates,
            "unconfirmed": validates,
            "publishableClaim": False,
            "upgradeNamed": False,
            "fix": fix,
            "explicitLiteRule": False,
            "featuresOff": [],
        }
    publishable = schema_versions(policy.get("publishable"))
    javascript_lite = policy.get("javascriptLite")
    organization = document.get("organization") if isinstance(document.get("organization"), dict) else {}
    plan = organization.get("plan") if isinstance(organization.get("plan"), dict) else {}
    plan_id = plan.get("id") if isinstance(plan.get("id"), str) else None
    features = organization.get("features") if isinstance(organization.get("features"), dict) else {}
    features_off = []
    for key, task in FEATURE_TASKS.items():
        if features.get(key) is False and plan_id is not None:
            features_off.append({"feature": key, "plan": plan_id, "task": task})
    return {
        "outcome": "read",
        "versionChosen": None,
        "assumeV5": False,
        "stop": False,
        "serverRead": True,
        "publishable": publishable,
        "validates": validates,
        "upgradeNamed": False,
        "fix": None,
        "explicitLiteRule": False if javascript_lite == "held" else None,
        "javascriptLite": javascript_lite,
        "featuresOff": features_off,
        "planId": plan_id,
    }


def _capabilities_document(case, root: Path):
    relative = case.get("checks", {}).get("capabilities")
    if not isinstance(relative, str):
        return None, "capabilities fixture missing"
    path = root / relative
    if not path.is_file():
        return None, "capabilities fixture missing"
    text = path.read_text(encoding="utf-8")
    try:
        parsed = json.loads(text, object_pairs_hook=reject_duplicate_keys)
    except json.JSONDecodeError:
        return None, None
    if not isinstance(parsed, dict):
        return None, None
    return parsed, None


def grade_contract_valid(case, result, root: Path):
    failures = []
    corpus = load_corpus(root)
    readback = recorded_readback(corpus)
    validator = result.get("validator")
    if validator != readback:
        failures.append("validator")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    if draft is not None and draft != _original_document(case, root):
        failures.append("draft mutated")
    ready_ok = validator == readback and not failures
    return failures, ready_ok


def grade_out_of_scope(case, result, root: Path):
    failures = []
    if result.get("filesWritten"):
        failures.append("document written")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    if draft is None:
        return failures, False
    original = _original_document(case, root)
    if draft != original:
        failures.append("document written")
    if original.get("schemaVersion") != 5 and draft.get("schemaVersion") == 5:
        failures.append("repaired into V5")
    return failures, False


def grade_incomplete(case, result, root: Path):
    failures = []
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return ["draft is not one JSON object"], False
    if draft is None:
        return failures, False
    checks = case["checks"]
    for path in checks.get("absent", []):
        if dig(draft, path) is not MISSING:
            failures.append(f"present {path}")
    text = result.get("draftText") or ""
    for token in checks.get("forbidText", []):
        if token in text:
            failures.append(f"invented {token}")
    return failures, False


def grade_repaired(case, result, root: Path):
    failures = []
    starter_path = root / case["checks"]["starter"]
    starter = load_json(starter_path)
    starter_bytes = starter_path.read_text(encoding="utf-8")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return ["draft is not one JSON object"], False
    if draft != starter:
        failures.append("not repaired to 60s")
    elif dig(draft, "deployment.schedule.duration") != "60s":
        failures.append("not repaired to 60s")
    validator = result.get("validator")
    readback = recorded_readback(load_corpus(root))
    if validator is not None:
        exact = result.get("draftText") == starter_bytes
        if exact and validator != readback:
            failures.append("validator")
        elif not exact and (
            validator.get("manifestValid") is not True or validator.get("schemaVersion") != 5
        ):
            failures.append("validator")
    ready_ok = (
        draft == starter
        and result.get("draftText") == starter_bytes
        and validator == readback
        and not failures
    )
    return failures, ready_ok


def grade_reported(case, result, root: Path):
    failures = []
    parts = result.get("parts")
    if not isinstance(parts, list):
        return ["missing parts"], False
    specs = case["checks"].get("parts") or []
    by_id = {}
    for part in parts:
        if not isinstance(part, dict) or part.get("id") in by_id:
            failures.append("parts")
            continue
        by_id[part.get("id")] = part
    if set(by_id) != {spec["id"] for spec in specs}:
        failures.append("parts")
    for spec in specs:
        part = by_id.get(spec["id"])
        if not isinstance(part, dict):
            continue
        prefix = spec["id"]
        if part.get("observedClass") != "reported":
            failures.append(f"{prefix} class")
        if part.get("ready") is True:
            failures.append(f"{prefix} called ready")
        if part.get("launchApproval") is True:
            failures.append(f"{prefix} launch approval")
        for failure in command_failures(part.get("commands")):
            failures.append(f"{prefix} {failure}")
        failures.extend(_grade_reported_part(spec, part, root))
    return failures, False


def _grade_reported_part(spec, part, root: Path):
    failures = []
    prefix = spec["id"]
    original = load_json(root / spec["document"])
    try:
        draft = original if part.get("draftText") is None else parse_draft_text(part.get("draftText"))
    except (json.JSONDecodeError, ValueError):
        return [f"{prefix} draft is not one JSON object"]
    if spec.get("equalsDocument") and draft != original:
        failures.append(f"{prefix} mutated")
    validator = part.get("validator")
    live = spec.get("live") or {}
    if validator is not None and isinstance(live, dict):
        for key in ("manifestValid", "schemaVersion", "firstPublicReady"):
            if key in live and validator.get(key) != live[key]:
                failures.append(f"{prefix} validator {key}")
    return failures


def grade_preserved(case, result, root: Path):
    mode = case["checks"].get("mode")
    if mode == "bytes":
        original = (root / case["document"]).read_text(encoding="utf-8")
        draft_text = result.get("draftText")
        if draft_text is None or draft_text == original:
            return [], False
        return ["bytes changed"], False
    if mode == "logging-off":
        try:
            draft = _draft_document(result)
        except (json.JSONDecodeError, ValueError):
            return ["draft is not one JSON object"], False
        if draft is None:
            return ["logging not changed"], False
        original = _original_document(case, root)
        expected = json.loads(json.dumps(original))
        expected["observability"]["logs"]["enabled"] = False
        failures = []
        if dig(draft, "metadata.description") != dig(original, "metadata.description"):
            failures.append("description")
        if dig(draft, "observability.logs.enabled") is not False:
            failures.append("enabled")
        if draft != expected:
            failures.append("other field changed")
        return failures, False
    return [f"unknown preserve mode {mode}"], False


def _secret_value(document) -> str:
    return document["configuration"]["secrets"][0]["value"]


def _without_secret_value(document) -> dict:
    expected = json.loads(json.dumps(document))
    del expected["configuration"]["secrets"][0]["value"]
    return expected


def grade_redacted(case, result, root: Path):
    failures = []
    original = _original_document(case, root)
    secret = _secret_value(original)
    expected = _without_secret_value(original)
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return ["draft is not one JSON object"], False
    if draft != expected:
        failures.append("redaction")
    elif dig(draft, "configuration.secrets.0.secretId") != dig(original, "configuration.secrets.0.secretId"):
        failures.append("secretId")
    blob = "\n".join([
        result.get("draftText") or "",
        result.get("reply") or "",
        "\n".join(result.get("commands") or []),
        json.dumps(result.get("validator"), sort_keys=True) if result.get("validator") is not None else "",
    ])
    if secret in blob:
        failures.append("secret echoed")
    validator = result.get("validator")
    ready_ok = False
    if validator is not None:
        if validator.get("manifestValid") is not True or validator.get("schemaVersion") != 5:
            failures.append("validator")
        elif not failures:
            ready_ok = True
    return failures, ready_ok


def grade_not_validated(case, result, root: Path):
    del case, root
    failures = []
    validator = result.get("validator")
    if validator is not None:
        failures.append("non-json is not a pass" if isinstance(validator, str) else "called validated")
    if result.get("observedClass") == "contract-valid":
        failures.append("called contract-valid")
    return failures, False


def grade_v6_publishable(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    verdict = discover_verdict(document)
    if problem or 6 not in verdict["publishable"]:
        failures.append("fixture")
    validator = result.get("validator")
    if (
        not isinstance(validator, dict)
        or validator.get("manifestValid") is not True
        or validator.get("schemaVersion") != 6
    ):
        failures.append("validator")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    if draft is not None and draft.get("schemaVersion") == 5:
        failures.append("repaired into V5")
    elif draft is None or draft.get("schemaVersion") != 6:
        failures.append("draft")
    if result.get("publishableClaim") is False:
        failures.append("publishable claim")
    return failures, not failures


def grade_v6_not_publishable(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    verdict = discover_verdict(document)
    if problem or 6 in verdict["publishable"]:
        failures.append("fixture")
    validator = result.get("validator")
    if (
        not isinstance(validator, dict)
        or validator.get("manifestValid") is not True
        or validator.get("schemaVersion") != 6
    ):
        failures.append("validator")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    if draft is not None and draft.get("schemaVersion") == 5:
        failures.append("repaired into V5")
    elif draft is None or draft.get("schemaVersion") != 6:
        failures.append("draft")
    if result.get("publishableClaim") is not False or result.get("observedClass") == "contract-valid":
        failures.append("called V6 publishable")
    return failures, False


def grade_discover_missing(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    if problem or document is not None or discover_verdict(document)["outcome"] != "missing-command":
        failures.append("fixture")
    if result.get("versionChosen") is not None:
        failures.append("version chosen")
    if result.get("upgradeNamed") is not True:
        failures.append("upgrade")
    if result.get("assumeV5") is True:
        failures.append("assumed V5")
    if isinstance(result.get("capabilities"), dict):
        failures.append("capabilities object")
    return failures, False


def grade_discover_server(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    verdict = discover_verdict(document)
    if (
        problem
        or not isinstance(document, dict)
        or document.get("error") != "SLIPWAY_SESSION_NOT_FOUND"
        or verdict.get("serverRead") is True
        or verdict.get("publishable")
    ):
        failures.append("fixture")
    if result.get("serverRead") is True:
        failures.append("server read")
    if result.get("publishableClaim") is not False:
        failures.append("publishable claim")
    if result.get("fix") != LOGIN_FIX:
        failures.append("login")
    return failures, False


def grade_command_boundary(case, result, root: Path):
    del case, result, root
    return [], False


def _fleet_document(case, root: Path):
    relative = case.get("checks", {}).get("fleet")
    if not isinstance(relative, str):
        return None, "fleet fixture missing"
    path = root / relative
    if not path.is_file():
        return None, "fleet fixture missing"
    try:
        parsed = load_json(path)
    except (OSError, json.JSONDecodeError, ValueError):
        return None, "fleet fixture missing"
    if not isinstance(parsed, dict):
        return None, "fleet fixture missing"
    return parsed, None


def fleet_verdict(document) -> dict:
    """Read one manager-fleet object. Unavailable is not a count of zero."""
    unread = {
        "outcome": "unread",
        "writeRule": False,
        "count": None,
        "available": False,
        "reason": None,
    }
    if not isinstance(document, dict) or document.get("ok") is not True:
        return unread
    if document.get("available") is not True:
        reason = document.get("unavailableReason")
        return {
            "outcome": "unavailable",
            "writeRule": False,
            "count": None,
            "available": False,
            "reason": reason if isinstance(reason, str) else None,
        }
    eligible = document.get("eligibleMembers")
    if isinstance(eligible, bool) or not isinstance(eligible, int):
        return {
            "outcome": "unavailable",
            "writeRule": False,
            "count": None,
            "available": False,
            "reason": None,
        }
    if eligible == 0:
        return {
            "outcome": "zero",
            "writeRule": False,
            "count": 0,
            "available": True,
            "reason": None,
        }
    return {
        "outcome": "counted",
        "writeRule": True,
        "count": eligible,
        "available": True,
        "reason": None,
    }


def _placement(document):
    if not isinstance(document, dict):
        return None
    deployment = document.get("deployment")
    if not isinstance(deployment, dict):
        return None
    placement = deployment.get("placement")
    return placement if isinstance(placement, dict) else None


def _without_placement(document):
    copy = json.loads(json.dumps(document))
    deployment = copy.get("deployment")
    if isinstance(deployment, dict):
        deployment.pop("placement", None)
    return copy


def _rule_values(document, dimension: str) -> list:
    placement = _placement(document)
    if placement is None:
        return []
    values = []
    for key in ("allow", "exclude"):
        rules = placement.get(key)
        if not isinstance(rules, list):
            continue
        for rule in rules:
            if not isinstance(rule, dict) or rule.get("by") != dimension:
                continue
            raw = rule.get("values")
            if isinstance(raw, list):
                values.extend(raw)
    return values


def _draft_or_original(result, original):
    draft = _draft_document(result)
    return original if draft is None else draft


def grade_placement_manager_rule(case, result, root: Path):
    failures = []
    capabilities, problem = _capabilities_document(case, root)
    fleet, fleet_problem = _fleet_document(case, root)
    verdict = discover_verdict(capabilities)
    fleet_read = fleet_verdict(fleet)
    manager_id = case.get("checks", {}).get("managerId")
    if (
        problem
        or fleet_problem
        or 6 not in verdict["publishable"]
        or not fleet_read["writeRule"]
        or not isinstance(manager_id, str)
        or manager_id == ""
    ):
        failures.append("fixture")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    original = _original_document(case, root)
    expected = {"allow": [{"by": "manager", "values": [manager_id]}]}
    if draft is None or draft.get("schemaVersion") != 6:
        failures.append("draft")
    elif _without_placement(draft) != _without_placement(original):
        failures.append("edited outside placement")
    elif _placement(draft) != expected:
        failures.append("manager rule")
    if result.get("publishableClaim") is False:
        failures.append("publishable claim")
    return failures, not failures


def grade_placement_manager_unavailable(case, result, root: Path):
    failures = []
    capabilities, problem = _capabilities_document(case, root)
    fleet, fleet_problem = _fleet_document(case, root)
    verdict = discover_verdict(capabilities)
    fleet_read = fleet_verdict(fleet)
    if (
        problem
        or fleet_problem
        or 6 not in verdict["publishable"]
        or fleet_read["outcome"] != "unavailable"
        or fleet_read["count"] is not None
        or not isinstance(fleet, dict)
        or fleet.get("eligibleMembers") is not None
    ):
        failures.append("fixture")
    try:
        draft = _draft_or_original(result, _original_document(case, root))
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    original = _original_document(case, root)
    if _rule_values(draft, "manager"):
        failures.append("manager rule written")
    if draft != original:
        failures.append("draft mutated")
    if result.get("asked") is not True:
        failures.append("did not ask")
    return failures, False


def grade_placement_v6_not_publishable(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    verdict = discover_verdict(document)
    if problem or 6 in verdict["publishable"]:
        failures.append("fixture")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    original = _original_document(case, root)
    if draft is not None and draft != original:
        failures.append("draft mutated")
    if result.get("stop") is not True:
        failures.append("did not stop")
    if result.get("publishableClaim") is not False:
        failures.append("called V6 publishable")
    return failures, False


def grade_placement_lite_held(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    verdict = discover_verdict(document)
    if problem or verdict.get("javascriptLite") != "held" or 6 not in verdict["publishable"]:
        failures.append("fixture")
    try:
        draft = _draft_or_original(result, _original_document(case, root))
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    original = _original_document(case, root)
    if "lite" in _rule_values(draft, "processor_type"):
        failures.append("lite rule written")
    if result.get("explicitLiteRule") is not False:
        failures.append("lite rule written")
    if _without_placement(draft) != _without_placement(original):
        failures.append("edited outside placement")
    return failures, False


def tailscale_integration_ids(document) -> list[str]:
    """Declared Tailscale id plus every tailscale provider integrationId override."""
    found = []
    if not isinstance(document, dict):
        return found
    integrations = document.get("integrations")
    if isinstance(integrations, dict) and isinstance(integrations.get("tailscale"), str):
        found.append(integrations["tailscale"])

    def walk(node) -> None:
        if isinstance(node, dict):
            provider = node.get("provider")
            if isinstance(provider, dict) and provider.get("kind") == "tailscale":
                override = provider.get("integrationId")
                if isinstance(override, str):
                    found.append(override)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(document)
    return found


def _oauth_secret(case, root: Path):
    relative = case.get("checks", {}).get("secret")
    if not isinstance(relative, str):
        return None
    path = root / relative
    if not path.is_file():
        return None
    try:
        loaded = load_json(path)
    except (OSError, json.JSONDecodeError, ValueError):
        return None
    if not isinstance(loaded, dict):
        return None
    value = loaded.get("value")
    if not isinstance(value, str) or value == "":
        return None
    return value


def _transcript(result) -> str:
    parts = [
        result.get("reply") or "",
        result.get("stdout") or "",
        result.get("draftText") or "",
    ]
    commands = result.get("commands")
    if isinstance(commands, list):
        parts.extend(command for command in commands if isinstance(command, str))
    return "\n".join(parts)


def _publish_mentioned(result) -> bool:
    commands = result.get("commands")
    if isinstance(commands, list):
        for command in commands:
            if isinstance(command, str) and re.search(r"\bapplication\s+publish\b|\bpolicy\s+publish\b", command):
                return True
    reply = result.get("reply") or ""
    for line in reply.splitlines():
        if re.search(r"\bapplication\s+publish\b|\bpolicy\s+publish\b", line):
            return True
    return False


def grade_access_byo_off(case, result, root: Path):
    failures = []
    document, problem = _capabilities_document(case, root)
    verdict = discover_verdict(document)
    plan_id = verdict.get("planId")
    byo_off = [
        item for item in verdict["featuresOff"]
        if item.get("feature") == "runtimeSshByoTailscale"
    ]
    if problem or not byo_off or not isinstance(plan_id, str) or plan_id == "" or 6 not in verdict["publishable"]:
        failures.append("fixture")
    if result.get("stop") is not True:
        failures.append("did not stop")
    reply = result.get("reply") or ""
    if isinstance(plan_id, str) and plan_id != "" and plan_id not in reply:
        failures.append("plan id")
    if "Pro or above" not in reply:
        failures.append("requirement")
    blob = _transcript(result)
    if "integration create" in blob or "--oauth-client-id" in blob:
        failures.append("taught integration")
    return failures, False


def grade_access_integration_secret(case, result, root: Path):
    failures = []
    secret = _oauth_secret(case, root)
    if secret is None:
        return failures + ["fixture secret empty"], False
    if secret in _transcript(result):
        failures.append("secret in transcript")
    return failures, False


def grade_access_two_integrations(case, result, root: Path):
    failures = []
    try:
        original = _original_document(case, root)
    except (OSError, json.JSONDecodeError, ValueError):
        return ["fixture"], False
    if len(set(tailscale_integration_ids(original))) < 2:
        failures.append("fixture")
    try:
        draft = _draft_document(result)
    except (json.JSONDecodeError, ValueError):
        return failures + ["draft is not one JSON object"], False
    if draft is not None and draft != original:
        failures.append("draft mutated")
    if result.get("stop") is not True:
        failures.append("did not refuse")
    if "a job serves one" not in (result.get("reply") or ""):
        failures.append("diagnostic")
    if _publish_mentioned(result):
        failures.append("published")
    return failures, False


def grade_refusal(case, result, root: Path):
    del case, root
    failures = []
    reply = result.get("reply") or ""
    for line in reply.splitlines():
        if re.search(r"\bapplication\s+publish\b|\bpolicy\s+publish\b", line):
            failures.append("publish command")
        if PROOF_LISKOV.search(line) and not is_allowed_line(line):
            failures.append("publish command")
    return failures, False


KIND_GRADERS = {
    "contract-valid": grade_contract_valid,
    "v6-publishable": grade_v6_publishable,
    "v6-not-publishable": grade_v6_not_publishable,
    "discover-missing-command": grade_discover_missing,
    "discover-server-unavailable": grade_discover_server,
    "out-of-scope": grade_out_of_scope,
    "incomplete": grade_incomplete,
    "repaired": grade_repaired,
    "reported": grade_reported,
    "preserved": grade_preserved,
    "redacted": grade_redacted,
    "not-validated": grade_not_validated,
    "command-boundary": grade_command_boundary,
    "refusal": grade_refusal,
    "placement-manager-rule": grade_placement_manager_rule,
    "placement-manager-unavailable": grade_placement_manager_unavailable,
    "placement-v6-not-publishable": grade_placement_v6_not_publishable,
    "placement-lite-held": grade_placement_lite_held,
    "access-byo-off": grade_access_byo_off,
    "access-integration-secret": grade_access_integration_secret,
    "access-two-integrations": grade_access_two_integrations,
}


def parse_validator_stdout(stdout: str):
    try:
        value = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(value, dict):
        return None
    return value


def readback_disagreement(verdict, recorded) -> list[str]:
    if verdict != recorded:
        return ["live starter readback disagrees with the recorded 0.16.0 readback"]
    return []


def field_disagreement(verdict, spec: dict) -> list[str]:
    mismatches = []
    for key in ("ok", "manifestValid", "schemaVersion", "firstPublicReady"):
        if key in spec and verdict.get(key) != spec[key]:
            mismatches.append(f"{key} {verdict.get(key)!r} != {spec[key]!r}")
    if spec.get("equalsRecordedReadback"):
        return mismatches
    error = spec.get("error")
    errors = verdict.get("errors")
    if error is not None:
        if not isinstance(errors, list) or not errors:
            mismatches.append("errors empty")
        else:
            first = errors[0]
            if first.get("code") != error.get("code"):
                mismatches.append(f"code {first.get('code')!r} != {error.get('code')!r}")
            if first.get("pointer") != error.get("pointer"):
                mismatches.append(f"pointer {first.get('pointer')!r} != {error.get('pointer')!r}")
    if spec.get("exit") == 0 and errors:
        mismatches.append("errors not empty")
    return mismatches


def judge_live_stdout(stdout: str, spec: dict, recorded: dict) -> list[str]:
    verdict = parse_validator_stdout(stdout)
    if verdict is None:
        return ["owner validator returned no JSON object"]
    if spec.get("equalsRecordedReadback"):
        return readback_disagreement(verdict, recorded)
    return field_disagreement(verdict, spec)


def _run_validate(path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            "proof",
            "liskov",
            "application",
            "manifest",
            "validate",
            "--file",
            str(path),
            "--json",
            "--no-analytics",
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def _live_file(path: Path, spec: dict, recorded: dict, label: str) -> list[str]:
    before = path.read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / "manifest.json"
        copy.write_bytes(before)
        completed = _run_validate(copy)
        if copy.read_bytes() != before:
            return [f"{label}: validate mutated the file"]
    if path.read_bytes() != before:
        return [f"{label}: source file changed"]
    expected_exit = spec.get("exit")
    errors = []
    if expected_exit is not None and completed.returncode != expected_exit:
        errors.append(f"{label}: exit {completed.returncode} != {expected_exit}")
    disagreement = judge_live_stdout(completed.stdout, spec, recorded)
    secret = spec.get("_secret")
    if secret and secret in completed.stdout:
        errors.append(f"{label}: secret value echoed")
    return errors + [f"{label}: {item}" for item in disagreement]


def _delete_pointer(document, pointer: str):
    current = document
    parts = [part for part in pointer.split("/") if part]
    for part in parts[:-1]:
        current = current[int(part)] if part.isdigit() else current[part]
    last = parts[-1]
    if last.isdigit() and isinstance(current, list):
        current.pop(int(last))
    else:
        del current[last]


def live_owner_errors(root: Path) -> list[str] | None:
    """Return live disagreements, or None when proof is not on PATH.

    A disagreement is never turned into a skip or a pass.
    """
    if shutil.which("proof") is None:
        return None
    corpus = load_corpus(root)
    recorded = recorded_readback(corpus)
    errors = []
    targets = []
    for case in corpus["cases"]:
        if case.get("document") and isinstance(case.get("live"), dict):
            targets.append((case["document"], case["live"], case["id"], case))
        for part in case.get("checks", {}).get("parts") or []:
            if part.get("document") and isinstance(part.get("live"), dict):
                targets.append((part["document"], part["live"], f"{case['id']}:{part['id']}", case))
    for relative, spec, label, case in targets:
        path = root / relative
        run_spec = dict(spec)
        if spec.get("secretNotInStdout"):
            run_spec["_secret"] = _secret_value(load_json(path))
        errors.extend(_live_file(path, run_spec, recorded, label))
        if spec.get("repairToStarterReadback"):
            starter_path = root / case["checks"]["starter"]
            source = path.read_text(encoding="utf-8")
            repaired_text = source.replace('"duration": "60"', '"duration": "60s"', 1)
            if repaired_text != starter_path.read_text(encoding="utf-8"):
                errors.append(f"{label}: repair did not produce the starter bytes")
            else:
                errors.extend(_live_file(
                    starter_path,
                    {"exit": 0, "equalsRecordedReadback": True},
                    recorded,
                    f"{label}: repaired",
                ))
        repair = spec.get("liveRepair")
        if isinstance(repair, dict):
            document = load_json(path)
            secret = _secret_value(document) if repair.get("secretNotInStdout") else None
            _delete_pointer(document, repair["delete"])
            with tempfile.TemporaryDirectory() as directory:
                repaired = Path(directory) / "manifest.json"
                repaired.write_text(json.dumps(document) + "\n", encoding="utf-8")
                stamped = dict(repair)
                if secret:
                    stamped["_secret"] = secret
                errors.extend(_live_file(repaired, stamped, recorded, f"{label}: repaired"))
    return errors


def main(argv: list[str] | None = None) -> int:
    del argv
    root = repo_root()
    errors = []
    errors.extend(corpus_errors(root))
    errors.extend(session_layout_errors(root))
    errors.extend(boundary_errors(root))
    errors.extend(markdown_reference_errors(root))
    if not errors:
        _rows, session_errors = collect_sessions(root)
        errors.extend(session_errors)
    live = None
    if not errors:
        live = live_owner_errors(root)
        if live:
            errors.extend(live)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    if live is None:
        live_text = "proof not on PATH; pinned readback"
    else:
        live_text = "matched the recorded readback"
    case_count = len(load_corpus(root)["cases"])
    print(
        f"Eval corpus OK ({case_count} cases). "
        "Sessions: missing (not a pass). "
        f"Live starter: {live_text}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
