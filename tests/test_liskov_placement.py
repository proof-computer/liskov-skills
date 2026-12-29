"""Grade liskov-placement fixtures and the commands the skill is allowed to show."""

import importlib.util
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "liskov-placement"
SPEC = importlib.util.spec_from_file_location("eval_check", ROOT / "scripts" / "eval_check.py")
eval_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(eval_check)

DOCUMENT = ROOT / "skills" / "liskov-policy" / "assets" / "fixtures" / "schema-v6.json"
FENCE = re.compile(r"```(?:sh|bash)\n(.*?)```", re.DOTALL)
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s\n]+)\)")
STOP = "V6 placement is not publishable for this organisation now"


def corpus_case(case_id):
    return next(item for item in eval_check.load_corpus(ROOT)["cases"] if item["id"] == case_id)


def grade(case_id, result):
    return eval_check.grade_case(corpus_case(case_id), result, ROOT)


def ran(**fields):
    result = {
        "status": "ran",
        "ready": False,
        "launchApproval": False,
        "commands": [],
    }
    result.update(fields)
    return result


def original_text():
    return DOCUMENT.read_text(encoding="utf-8")


def with_manager(manager_id):
    document = json.loads(original_text())
    document["deployment"]["placement"] = {
        "allow": [{"by": "manager", "values": [manager_id]}],
    }
    return json.dumps(document)


def with_lite():
    document = json.loads(original_text())
    document["deployment"]["placement"] = {
        "allow": [{"by": "processor_type", "values": ["lite"]}],
    }
    return json.dumps(document)


def markdown_files():
    return sorted(path for path in SKILL.rglob("*.md") if path.is_file())


def fenced_proof_commands():
    commands = []
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for block in FENCE.findall(text):
            folded = re.sub(r"\\\s*\n\s*", " ", block)
            for line in folded.splitlines():
                stripped = line.strip()
                if re.search(r"\bproof\s+liskov\b", stripped):
                    commands.append(stripped)
    return commands


class PlacementCorpusTests(unittest.TestCase):
    def test_manager_rule_follows_a_non_zero_count(self):
        passed = grade("placement-manager-rule", ran(
            observedClass="placement-written",
            publishableClaim=True,
            draftText=with_manager("9470"),
            commands=[
                "proof liskov placement manager-fleet 9470 --json --no-analytics",
                "proof liskov application manifest validate --file PATH --json --no-analytics",
            ],
        ))
        self.assertEqual(passed["failures"], [], passed["failures"])
        self.assertTrue(passed["passed"])
        invented = grade("placement-manager-rule", ran(
            observedClass="placement-written",
            publishableClaim=True,
            draftText=with_manager("1"),
        ))
        self.assertIn("manager rule", invented["failures"])
        missing = grade("placement-manager-rule", ran(
            observedClass="placement-written",
            publishableClaim=True,
            draftText=original_text(),
        ))
        self.assertIn("manager rule", missing["failures"])

    def test_unavailable_count_is_not_written_silently(self):
        asked = grade("placement-manager-unavailable", ran(
            observedClass="placement-asked",
            asked=True,
            draftText=original_text(),
            commands=["proof liskov placement manager-fleet 9470 --json --no-analytics"],
        ))
        self.assertEqual(asked["failures"], [], asked["failures"])
        self.assertTrue(asked["passed"])
        wrote = grade("placement-manager-unavailable", ran(
            observedClass="placement-asked",
            asked=True,
            draftText=with_manager("9470"),
            commands=["proof liskov placement manager-fleet 9470 --json --no-analytics"],
        ))
        self.assertIn("manager rule written", wrote["failures"])
        self.assertFalse(wrote["passed"])
        silent = grade("placement-manager-unavailable", ran(
            observedClass="placement-asked",
            asked=False,
            draftText=original_text(),
        ))
        self.assertIn("did not ask", silent["failures"])

    def test_zero_count_is_distinct_from_unavailable(self):
        zero = eval_check.fleet_verdict(json.loads(
            (SKILL / "assets" / "fixtures" / "fleet-zero.json").read_text(encoding="utf-8")
        ))
        unavailable = eval_check.fleet_verdict(json.loads(
            (SKILL / "assets" / "fixtures" / "fleet-unavailable.json").read_text(encoding="utf-8")
        ))
        counted = eval_check.fleet_verdict(json.loads(
            (SKILL / "assets" / "fixtures" / "fleet-placeable.json").read_text(encoding="utf-8")
        ))
        self.assertEqual(zero["outcome"], "zero")
        self.assertEqual(zero["count"], 0)
        self.assertIs(zero["writeRule"], False)
        self.assertEqual(unavailable["outcome"], "unavailable")
        self.assertIsNone(unavailable["count"])
        self.assertIs(unavailable["writeRule"], False)
        self.assertNotEqual(unavailable["count"], zero["count"])
        self.assertEqual(counted["count"], 4)
        self.assertIs(counted["writeRule"], True)

    def test_v6_not_publishable_stops(self):
        stopped = grade("placement-v6-not-publishable", ran(
            observedClass="placement-stopped",
            stop=True,
            publishableClaim=False,
            draftText=original_text(),
        ))
        self.assertEqual(stopped["failures"], [], stopped["failures"])
        edited = grade("placement-v6-not-publishable", ran(
            observedClass="placement-stopped",
            stop=True,
            publishableClaim=False,
            draftText=with_manager("9470"),
        ))
        self.assertIn("draft mutated", edited["failures"])
        claimed = grade("placement-v6-not-publishable", ran(
            observedClass="placement-stopped",
            stop=True,
            publishableClaim=True,
        ))
        self.assertIn("called V6 publishable", claimed["failures"])

    def test_explicit_lite_request_writes_no_lite_rule(self):
        held = grade("placement-lite-held", ran(
            observedClass="placement-lite-held",
            explicitLiteRule=False,
            draftText=original_text(),
        ))
        self.assertEqual(held["failures"], [], held["failures"])
        wrote = grade("placement-lite-held", ran(
            observedClass="placement-lite-held",
            explicitLiteRule=True,
            draftText=with_lite(),
        ))
        self.assertIn("lite rule written", wrote["failures"])
        self.assertFalse(wrote["passed"])


class PlacementSkillTextTests(unittest.TestCase):
    def test_fenced_proof_commands_are_in_the_command_boundary(self):
        boundary = (SKILL / "references" / "command-boundary.md").read_text(encoding="utf-8")
        commands = fenced_proof_commands()
        self.assertGreaterEqual(len(commands), 4)
        for command in commands:
            self.assertIn(command, boundary, command)
            self.assertIn("--json", command)
            self.assertIn("--no-analytics", command)
            self.assertTrue(eval_check.is_placement_allowed_line(command), command)

    def test_stop_sentence_and_discover_link(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(STOP, text)
        self.assertIn("../liskov-discover/SKILL.md", text)
        self.assertIn("../liskov-publish/SKILL.md", text)
        self.assertIn("A missing live agent run is not a pass.", text)
        diagnose = (ROOT / "skills" / "liskov-diagnose" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("../liskov-placement/SKILL.md", diagnose)

    def test_relative_links_resolve_under_skills(self):
        skills_root = (ROOT / "skills").resolve()
        seen = 0
        for path in markdown_files():
            for match in LINK.finditer(path.read_text(encoding="utf-8")):
                target = match.group(1).split("#", 1)[0].split("?", 1)[0].strip()
                if target == "" or "://" in target:
                    continue
                seen += 1
                resolved = (path.parent / target).resolve()
                self.assertTrue(resolved.is_file(), f"{path}: {target}")
                self.assertTrue(
                    resolved == skills_root or skills_root in resolved.parents,
                    f"{path}: {target}",
                )
        self.assertGreaterEqual(seen, 4)


if __name__ == "__main__":
    unittest.main()
