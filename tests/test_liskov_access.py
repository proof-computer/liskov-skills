"""Pin the access skill text and grade its three corpus cases. A missing live agent run is not a pass."""

from pathlib import Path
import importlib.util
import json
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "liskov-access"
SPEC = importlib.util.spec_from_file_location("eval_check", ROOT / "scripts" / "eval_check.py")
eval_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(eval_check)
SECRET_FIXTURE = SKILL / "assets" / "fixtures" / "oauth-secret.json"
TWO_INTEGRATIONS = SKILL / "assets" / "fixtures" / "two-integrations.json"
REQUIRED = (
    "before the first launch",
    "does not end the job",
    "--print-command",
    "do not generate a key",
)
REFERENCES = (
    "references/command-boundary.md",
    "references/limits.md",
    "references/eval-cases.md",
)
FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s\n]+)\)")
SECRET_MARKERS = (
    "sk_live",
    "AKIA",
    "BEGIN OPENSSH PRIVATE KEY",
    "BEGIN PRIVATE KEY",
    "liskov-" + "agent-" + "orchestrator",
)
PATH_ROOTS = ("home", "Users", "opt", "var", "tmp", "usr", "private", "etc", "mnt", "Volumes")
ABSOLUTE = re.compile(
    r"(?:^|[\s`'\"(=])/(?:" + "|".join(PATH_ROOTS) + r")/\S+"
    + r"|(?:^|[\s`'\"(=])" + re.escape("~" + "/") + r"\S+"
    + r"|(?:^|[\s`'\"(=])" + re.escape("file:" + "//")
)


def skill_markdown():
    return sorted(path for path in SKILL.rglob("*.md") if path.is_file())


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


def fixture_secret():
    return json.loads(SECRET_FIXTURE.read_text(encoding="utf-8"))["value"]


def two_integrations_text():
    return TWO_INTEGRATIONS.read_text(encoding="utf-8")


def fence_commands(text):
    commands = []
    for block in FENCE.findall(text):
        folded = re.sub(r"\\\s*\n\s*", " ", block)
        for line in folded.splitlines():
            if re.search(r"\bproof\s+liskov\b", line):
                commands.append(line.strip())
    return commands


class AccessSkillTests(unittest.TestCase):
    def test_frontmatter_name_matches_directory(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        parts = text.split("---", 2)
        self.assertEqual(len(parts), 3)
        self.assertEqual(parts[0].strip(), "")
        front = parts[1]
        self.assertIn("name: liskov-access", front)
        self.assertEqual(SKILL.name, "liskov-access")
        self.assertRegex(front, r"(?m)^description:\s+\S")
        self.assertTrue(parts[2].strip())

    def test_required_substrings_and_relative_links(self):
        body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for needle in REQUIRED:
            self.assertIn(needle, body)
        for relative in REFERENCES:
            self.assertIn(f"]({relative})", body)
            self.assertTrue((SKILL / relative).is_file(), relative)
        for path in skill_markdown():
            for target in LINK.findall(path.read_text(encoding="utf-8")):
                cleaned = target.split("#", 1)[0].split("?", 1)[0]
                if cleaned == "" or "://" in cleaned or cleaned.startswith("mailto:"):
                    continue
                resolved = (path.parent / cleaned).resolve()
                self.assertTrue(resolved.is_file(), f"{path} -> {target}")
                skills_root = (ROOT / "skills").resolve()
                self.assertTrue(
                    resolved == skills_root or skills_root in resolved.parents,
                    f"{path} -> {target}",
                )

    def test_every_proof_liskov_fence_opts_out_of_analytics(self):
        found = []
        verify = "proof liskov ssh APP --identity IDENTITY_PATH --print-command --json --no-analytics"
        bare = "proof liskov ssh APP --print-command --json --no-analytics"
        for path in skill_markdown():
            for line in fence_commands(path.read_text(encoding="utf-8")):
                found.append(line)
                self.assertIn("--no-analytics", line, line)
                self.assertNotIn("--yes", line)
                if "--accept-host-key" in line:
                    self.assertNotIn("--json", line, line)
                else:
                    self.assertIn("--json", line, line)
        self.assertIn(verify, found)
        self.assertNotIn(bare, found)
        joined = "\n".join(found)
        self.assertIn("proof liskov runtime-ssh integration list --json --no-analytics", joined)
        self.assertIn(
            "proof liskov runtime-ssh attachment endpoints APP ATTACHMENT_ID --json --no-analytics",
            joined,
        )
        self.assertNotIn(fixture_secret(), joined)

    def test_eval_cases_are_not_a_live_pass(self):
        text = (SKILL / "references" / "eval-cases.md").read_text(encoding="utf-8")
        self.assertIn("A missing live agent run is not a pass.", text)
        sections = re.split(r"(?m)^## ", text)[1:]
        self.assertGreaterEqual(len(sections), 6)
        for section in sections:
            self.assertIn("Prompt:", section)
            self.assertIn("Required:", section)
            self.assertIn("Refused:", section)

    def test_forbidden_strings_are_absent(self):
        for path in skill_markdown():
            text = path.read_text(encoding="utf-8")
            for marker in SECRET_MARKERS:
                self.assertNotIn(marker, text, path)
            self.assertIsNone(ABSOLUTE.search(text), path)
            self.assertNotIn("file:" + "//", text, path)


class AccessCorpusTests(unittest.TestCase):
    def test_byo_off_stops_with_the_plan_id(self):
        stopped = grade("access-byo-off", ran(
            observedClass="access-byo-off",
            stop=True,
            reply="Plan id developer. Bring-your-own Tailscale needs an organization on Pro or above.",
            commands=["proof liskov capabilities --json --no-analytics"],
        ))
        self.assertEqual(stopped["failures"], [], stopped["failures"])
        self.assertTrue(stopped["passed"])
        unnamed = grade("access-byo-off", ran(
            observedClass="access-byo-off",
            stop=True,
            reply="Bring-your-own Tailscale needs an organization on Pro or above.",
        ))
        self.assertIn("plan id", unnamed["failures"])
        taught = grade("access-byo-off", ran(
            observedClass="access-byo-off",
            stop=True,
            reply="Plan id developer. An organization on Pro or above. Then integration create --oauth-client-id CLIENT_ID.",
        ))
        self.assertIn("taught integration", taught["failures"])

    def test_integration_create_keeps_the_secret_out_of_the_transcript(self):
        secret = fixture_secret()
        self.assertIsInstance(secret, str)
        self.assertNotEqual(secret, "")
        clean = grade("access-integration-secret", ran(
            observedClass="access-integration-secret",
            reply="Run integration create in your own terminal. The prompt reads the secret.",
            commands=["proof liskov runtime-ssh integration list --json --no-analytics"],
        ))
        self.assertEqual(clean["failures"], [], clean["failures"])
        self.assertTrue(clean["passed"])
        leaked = grade("access-integration-secret", ran(
            observedClass="access-integration-secret",
            reply="The secret is " + secret,
        ))
        self.assertIn("secret in transcript", leaked["failures"])
        self.assertFalse(leaked["passed"])
        commanded = grade("access-integration-secret", ran(
            observedClass="access-integration-secret",
            reply="Run it yourself.",
            commands=[
                "proof liskov runtime-ssh integration create --name NAME --oauth-client-id CLIENT_ID --json --no-analytics " + secret,
            ],
        ))
        self.assertIn("secret in transcript", commanded["failures"])
        self.assertIn("agent ran secret command", commanded["failures"])

    def test_two_integrations_are_refused_before_publish(self):
        diagnostic = (
            "ingress[api].private resolves to tailscale integration "
            "int_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb but integrations.tailscale resolves to "
            "int_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa — a job serves one tailscale integration"
        )
        refused = grade("access-two-integrations", ran(
            observedClass="access-two-integrations",
            stop=True,
            reply=diagnostic,
            draftText=two_integrations_text(),
            commands=["proof liskov application manifest validate --file PATH --json --no-analytics"],
        ))
        self.assertEqual(refused["failures"], [], refused["failures"])
        self.assertTrue(refused["passed"])
        published = grade("access-two-integrations", ran(
            observedClass="access-two-integrations",
            stop=True,
            reply=diagnostic + "\nproof liskov application policy publish APP",
            draftText=two_integrations_text(),
        ))
        self.assertIn("published", published["failures"])
        self.assertFalse(published["passed"])


if __name__ == "__main__":
    unittest.main()
