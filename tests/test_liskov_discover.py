"""Grade liskov-discover fixtures and the links every other task skill must carry."""

import importlib.util
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "liskov-discover"
FIXTURES = SKILL / "assets" / "fixtures"
SPEC = importlib.util.spec_from_file_location("eval_check", ROOT / "scripts" / "eval_check.py")
eval_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(eval_check)

V6_OUT_OF_SCOPE = re.compile(
    r"(?i)(version 6|schemaversion\s*`?\s*6|\bV6\b).{0,120}out of scope"
    r"|out of scope.{0,120}(version 6|schemaversion\s*`?\s*6|\bV6\b)"
)
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s\n]+)\)")


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class DiscoverFixtureTests(unittest.TestCase):
    def test_four_fixtures_grade_the_four_outcomes(self):
        both = eval_check.discover_verdict(load_fixture("v5-v6.json"))
        only = eval_check.discover_verdict(load_fixture("v5-only.json"))
        self.assertEqual(both["outcome"], "read")
        self.assertEqual(both["publishable"], [5, 6])
        self.assertEqual(only["publishable"], [5])
        self.assertNotEqual(both["publishable"], only["publishable"])
        self.assertIn(6, only["validates"])
        self.assertNotIn(6, only["publishable"])
        self.assertEqual(both["javascriptLite"], "held")
        self.assertIs(both["explicitLiteRule"], False)
        self.assertIn("runtimeSshManaged", [item["feature"] for item in both["featuresOff"]])
        self.assertIn("runtimeSshByoTailscale", [item["feature"] for item in both["featuresOff"]])
        self.assertEqual(both["featuresOff"][0]["plan"], "team")

        unavailable = eval_check.discover_verdict(load_fixture("server-unavailable.json"))
        self.assertEqual(unavailable["outcome"], "server-unavailable")
        self.assertIs(unavailable["serverRead"], False)
        self.assertEqual(unavailable["publishable"], [])
        self.assertEqual(unavailable["publishableClaim"], False)
        self.assertEqual(unavailable["fix"], eval_check.LOGIN_FIX)
        self.assertIn(5, unavailable["validates"])
        self.assertIn(6, unavailable["unconfirmed"])

        text = (FIXTURES / "missing-command.txt").read_text(encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            json.loads(text)
        missing = eval_check.discover_verdict(None)
        self.assertEqual(missing["outcome"], "missing-command")
        self.assertIsNone(missing["versionChosen"])
        self.assertIs(missing["upgradeNamed"], True)
        self.assertIs(missing["assumeV5"], False)
        self.assertIs(missing["stop"], True)

    def test_json_failures_do_not_name_an_upgrade_from_a_message(self):
        validates = [{
            "schema": "proof.liskov.application-manifest",
            "schemaVersion": 5,
        }]
        unavailable = eval_check.discover_verdict({
            "ok": False,
            "error": "capabilities_unavailable",
            "message": "Upgrade the CLI; this server does not serve organization capabilities.",
            "policy": {"validates": validates, "publishable": None},
            "organization": None,
        })
        self.assertEqual(unavailable["outcome"], "server-unavailable")
        self.assertIs(unavailable["serverRead"], False)
        self.assertIs(unavailable["upgradeNamed"], False)
        self.assertIsNone(unavailable["fix"])
        self.assertEqual(unavailable["publishable"], [])
        unread = eval_check.discover_verdict({
            "ok": False,
            "error": "SLIPWAY_SESSION_READ_FAILED",
            "policy": {"validates": validates},
            "organization": None,
        })
        self.assertEqual(unread["outcome"], "server-unavailable")
        self.assertIsNone(unread["fix"])
        self.assertIs(unread["upgradeNamed"], False)

    def test_graded_codes_and_features_appear_in_the_skill(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        codes = eval_check.LOGIN_ERRORS | eval_check.ORGANIZATION_ERRORS | {
            "SLIPWAY_SESSION_READ_FAILED",
            "capabilities_unavailable",
        }
        for code in codes:
            self.assertIn(f"`{code}`", text)
        for feature in eval_check.FEATURE_TASKS:
            self.assertIn(feature, text)
        self.assertIn("does not distinguish a network failure", text)
        self.assertIn("No fix is named", text)
        self.assertNotIn("Name an upgrade only when", text)

    def test_every_other_skill_links_discover_and_none_refuse_version_6(self):
        skills = sorted(path for path in (ROOT / "skills").iterdir() if (path / "SKILL.md").is_file())
        names = [path.name for path in skills]
        self.assertIn("liskov-discover", names)
        for path in skills:
            text = (path / "SKILL.md").read_text(encoding="utf-8")
            self.assertNotIn("Not for any other schema version", text, path.name)
            self.assertIsNone(V6_OUT_OF_SCOPE.search(text), path.name)
            if path.name == "liskov-discover":
                self.assertNotIn("../liskov-discover/SKILL.md", text)
                continue
            self.assertIn("../liskov-discover/SKILL.md", text, path.name)

    def test_discover_references_resolve_inside_the_skill(self):
        skill_root = SKILL.resolve()
        for path in SKILL.rglob("*.md"):
            for match in LINK.finditer(path.read_text(encoding="utf-8")):
                target = match.group(1).split("#", 1)[0].split("?", 1)[0].strip()
                if target == "" or "://" in target:
                    continue
                resolved = (path.parent / target).resolve()
                self.assertTrue(resolved.is_file(), f"{path}: {target}")
                self.assertTrue(
                    resolved == skill_root or skill_root in resolved.parents,
                    f"{path}: {target}",
                )
