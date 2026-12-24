"""Offline tests for the stable promotion: boundaries, selection, the run, and the publisher."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from validation import release as release_module
from validation.context import REPOSITORY_ROOT
from validation.release import (
    BOUNDARY_TRAILER,
    GITHUB_ACTIONS_APP_ID,
    PROMOTION_RULE,
    PUBLISHED_RELEASE_CHECK,
    PUBLISHER_WORKFLOW,
    RELEASE_BRANCH_CHECK,
    RELEASE_BRANCH_ROOT,
    RELEASE_MODULE_EARLIER,
    RELEASE_MODULE_RELATIVE,
    REQUIRED_CHECKS,
    SIGNATURE_GUARD_WORKFLOW,
    Clock,
    ReleaseError,
    Reporter,
    boundary_from_message,
    check_promotion_workflow_contract,
    declared_promotion_rule,
    format_boundary,
    input_manifest_at,
    parse_boundary,
    previous_published_tag,
    promotion_boundary,
    promotion_rule_at,
    read_release_files,
    run_promotion,
    runtime_digest,
    select_promotion,
    stamp_files,
    subject_for_publisher,
    weekly_boundary,
)
from validation.release_versions import parse_release_tag

from .test_release import REPOSITORY, FakeGitHub, fixture_repository, git


CHANGED_FILE = "plugin/skills/using-axiom/SKILL.md"
# One tree per candidate: where its release module lies, and the rule that module declares.
# A tree without a declaration is one tagged before the daily rule, and the first holds the
# module where it lay before the validation package was renamed. The last declares a rule
# this promotion does not apply; no tree that passed its own checks declares that one.
FIXTURE_TREES = (
    ("earlier-1", RELEASE_MODULE_EARLIER[0], None),
    ("weekly-1", RELEASE_MODULE_RELATIVE, None),
    ("weekly-2", RELEASE_MODULE_RELATIVE, None),
    ("daily-1", RELEASE_MODULE_RELATIVE, PROMOTION_RULE),
    ("daily-2", RELEASE_MODULE_RELATIVE, PROMOTION_RULE),
    ("daily-3", RELEASE_MODULE_RELATIVE, PROMOTION_RULE),
    ("declared-weekly-1", RELEASE_MODULE_RELATIVE, "weekly"),
)


def at(day: int, hour: int = 0, minute: int = 0, second: int = 0) -> datetime:
    """A moment in January 2027, whose 4th and 11th are Mondays."""
    return datetime(2027, 1, day, hour, minute, second, tzinfo=timezone.utc)


def promotion_repository(directory: Path) -> tuple[Path, dict[str, str]]:
    """Commit one installed tree per candidate, each with the rule its release module declares."""
    root, base = fixture_repository(directory)
    commits = {"base": base}
    for name, location, rule in FIXTURE_TREES:
        for held in (RELEASE_MODULE_RELATIVE, *RELEASE_MODULE_EARLIER):
            (root / held).unlink(missing_ok=True)
        module = root / location
        module.parent.mkdir(parents=True, exist_ok=True)
        declaration = "" if rule is None else f'PROMOTION_RULE = "{rule}"\n'
        module.write_text('"""The release module of a fixture tree."""\n' + declaration, encoding="utf-8")
        with (root / CHANGED_FILE).open("a", encoding="utf-8") as stream:
            stream.write(f"\nFixture change for {name}.\n")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", name)
        commits[name] = git(root, "rev-parse", "HEAD").strip()
    return root, commits


class PromotionGitHub(FakeGitHub):
    """An offline GitHub with several release tags, their Releases, and a publisher.

    The publisher derives each stable subject with ``subject_for_publisher``,
    as the publisher at a daily-rule commit does. For a commit whose release
    module declares no rule it first applies the weekly rule: a Monday
    boundary, and the highest qualifying core.
    """

    def __init__(self, root: Path, commits: dict[str, str], now: datetime, *,
                 latest_digest: str = "sha256:" + "0" * 64) -> None:
        super().__init__(root, commits["base"], tag="v1.2.2", tags=(), latest_digest=latest_digest)
        self.now = now
        self.clock = Clock(now=lambda: 0.0, sleep=lambda _: None, utc_now=lambda: self.now)
        self.main_commits = set(commits.values())
        self.candidate_tags: dict[str, str] = {}
        self.created_tags: list[str] = []
        self.messages: dict[str, str] = {}
        self.assets: dict[int, bytes] = {}
        self.latest_id: int | None = self.latest["id"]
        self.next_id = 700
        self.fail_once: set[tuple[str, str, str]] = set()
        self.publisher_errors: list[str] = []

    def _new_id(self) -> int:
        self.next_id += 1
        return self.next_id

    @staticmethod
    def _tag_object(tag: str) -> str:
        return hashlib.sha1(tag.encode("utf-8")).hexdigest()

    def add_candidate(self, tag: str, commit: str, published: datetime | None) -> None:
        """Tag one candidate; ``published`` adds its immutable prerelease."""
        self.candidate_tags[tag] = commit
        self.tags = (*self.tags, tag)
        if published is not None:
            self.releases.append({
                "id": self._new_id(), "tag_name": tag, "draft": False, "prerelease": True, "immutable": True,
                "published_at": format_boundary(published), "assets": [],
            })

    def release_for(self, tag: str) -> dict:
        return next(release for release in self.releases if release["tag_name"] == tag)

    def get(self, path: str, *, allow_not_found: bool = False):
        local = path.removeprefix(f"/repos/{REPOSITORY}")
        name = local.rsplit("/", 1)[1] if "/" in local else ""
        if local.startswith("/git/ref/tags/"):
            if name in self.candidate_tags:
                return {"ref": f"refs/tags/{name}", "object": {"type": "tag", "sha": self._tag_object(name)}}
            if name not in self.lightweight and name != self.tag:
                assert allow_not_found, path
                return None
        if local.startswith("/git/tags/"):
            for tag, commit in self.candidate_tags.items():
                if self._tag_object(tag) == name:
                    return {"tag": tag, "object": {"type": "commit", "sha": commit},
                            "verification": {"verified": True}, "message": f"Notes of {tag}.\n"}
        if local.startswith("/git/commits/"):
            if name in self.main_commits:
                return {"sha": name, "message": "A main commit.\n"}
            return {**super().get(path), "message": self.messages.get(name, "")}
        if local.startswith("/compare/main..."):
            return {"status": "behind"}
        if "/check-runs" in local:
            return {"check_runs": [
                {"id": index + 1, "name": check, "status": "completed", "conclusion": "success",
                 "app": {"id": GITHUB_ACTIONS_APP_ID}} for index, check in enumerate(REQUIRED_CHECKS)]}
        if local == "/releases/latest":
            return next((release for release in self.releases if release["id"] == self.latest_id), None)
        return super().get(path, allow_not_found=allow_not_found)

    def download(self, path: str) -> bytes:
        asset_id = int(path.rsplit("/", 1)[1])
        return self.assets[asset_id] if asset_id in self.assets else super().download(path)

    def post(self, path: str, payload: dict):
        local = path.removeprefix(f"/repos/{REPOSITORY}")
        if local == "/git/refs" and payload["ref"].startswith("refs/tags/"):
            self.writes.append(("POST", path))
            name = payload["ref"].removeprefix("refs/tags/")
            assert name not in self.tags, name
            self.lightweight[name] = payload["sha"]
            self.tags = (*self.tags, name)
            self.created_tags.append(name)
            return {}
        if local == "/releases":
            self.writes.append(("POST", path))
            release = {**payload, "id": self._new_id(), "immutable": False, "assets": []}
            self.releases.append(release)
            return release
        if local.endswith("/dispatches"):
            self.writes.append(("POST", path))
            workflow = local.split("/")[3]
            self.runs.setdefault(workflow, []).append({
                "id": len(self.writes), "status": "completed", "conclusion": self._conclude(workflow, payload),
            })
            return None
        return super().post(path, payload)

    def upload(self, url: str, data: bytes, content_type: str):
        self.writes.append(("UPLOAD", url))
        release_id = int(url.split("/releases/", 1)[1].split("/", 1)[0])
        name = url.rsplit("name=", 1)[1]
        next(release for release in self.releases if release["id"] == release_id)["assets"].append(
            {"name": name, "size": len(data)})
        return {"name": name, "size": len(data)}

    def graphql(self, query: str, variables: dict):
        result = super().graphql(query, variables)
        if query.startswith("mutation"):
            change = variables["input"]
            self.messages[self.branches[change["branch"]["branchName"]]] = (
                change["message"]["headline"] + "\n\n" + change["message"]["body"])
        return result

    def _conclude(self, workflow: str, payload: dict) -> str:
        key = (workflow, payload["ref"], payload["inputs"].get("phase", ""))
        if key in self.fail_once:
            self.fail_once.remove(key)
            return "failure"
        if workflow == PUBLISHER_WORKFLOW:
            try:
                self.publish(payload["inputs"]["tag"])
            except ReleaseError as error:
                self.publisher_errors.append(str(error))
                return "failure"
        return "success"

    def _weekly_rule_accepts(self, tag: str) -> None:
        """The check of the publisher at a weekly-rule commit."""
        version = parse_release_tag(tag)
        boundary = boundary_from_message(self.messages[self.branches["release"]])
        if weekly_boundary(boundary) != boundary:
            raise ReleaseError(f"the promotion boundary {format_boundary(boundary)} is not a Monday 00:00 UTC")
        previous = previous_published_tag(self.releases, version, stable_only=True)
        floor = parse_release_tag(previous).core_precedence if previous is not None else None
        tags = {name: parse_release_tag(name) for name in self.tags}
        qualified = select_promotion(tags, self.releases, floor, boundary).qualified
        if not qualified or qualified[-1][0].core != version.core:
            raise ReleaseError(f"the weekly rule does not select a candidate of {tag}")

    def publish(self, tag: str) -> None:
        """Publish the Draft of one stable tag as the immutable Latest Release."""
        if promotion_rule_at(self.root, self.lightweight[tag]) is None:
            self._weekly_rule_accepts(tag)
        with tempfile.TemporaryDirectory() as scratch:
            subject = subject_for_publisher(self.root, self, REPOSITORY, tag, Path(scratch), self.clock)
        draft = next(release for release in self.releases
                     if release["tag_name"] == tag and release["draft"] is True)
        evidence = json.dumps({"runtimeContract": {"digest": subject["runtimeDigest"]}}).encode("utf-8")
        asset_id = self._new_id()
        self.assets[asset_id] = evidence
        draft["assets"].append({
            "id": asset_id, "size": len(evidence),
            "name": f"axiom-{tag}-release-evidence-{hashlib.sha256(evidence).hexdigest()}.json",
        })
        draft.update(draft=False, immutable=True, published_at=format_boundary(self.now))
        self.latest_id = draft["id"]


class PromotionRuleTests(unittest.TestCase):
    def test_boundary_is_the_start_of_the_utc_day(self):
        self.assertEqual(at(12), promotion_boundary(at(12, 0, 7)))
        self.assertEqual(at(12), promotion_boundary(at(12, 23, 59, 59)))
        self.assertEqual(at(12), promotion_boundary(at(12)))
        pacific = timezone(timedelta(hours=-8))
        self.assertEqual(at(12), promotion_boundary(datetime(2027, 1, 11, 20, 30, tzinfo=pacific)))
        with self.assertRaisesRegex(ReleaseError, "timezone-aware"):
            promotion_boundary(datetime(2027, 1, 12, 0, 7))

    def test_weekly_boundary_is_the_most_recent_monday(self):
        self.assertEqual(at(11), weekly_boundary(at(11)))
        self.assertEqual(at(11), weekly_boundary(at(13, 9)))
        self.assertEqual(at(4), weekly_boundary(at(10, 23, 59, 59)))

    def test_a_recorded_boundary_is_any_day_at_midnight_utc(self):
        self.assertEqual(at(12), parse_boundary("2027-01-12T00:00:00Z"))
        self.assertEqual(at(11), parse_boundary("2027-01-11T00:00:00Z"))
        with self.assertRaisesRegex(ReleaseError, "is not 00:00 UTC of a day"):
            parse_boundary("2027-01-12T00:07:00Z")
        with self.assertRaisesRegex(ReleaseError, "is not a promotion boundary"):
            parse_boundary("yesterday")
        message = f"release: v1.2.3\n\nInstalled tree.\n\n{BOUNDARY_TRAILER}: 2027-01-12T00:00:00Z"
        self.assertEqual(at(12), boundary_from_message(message))
        for broken in ("release: v1.2.3", message + f"\n{BOUNDARY_TRAILER}: 2027-01-13T00:00:00Z",
                       message.replace("T00:00:00Z", "T00:07:00Z")):
            with self.subTest(broken=broken), self.assertRaisesRegex(ReleaseError, "exactly one"):
                boundary_from_message(broken)

    def test_selection_lists_every_qualifying_core_lowest_first(self):
        published = {
            "v1.2.2-rc.1": at(1),            # at or below Latest: never listed
            "v1.2.3-rc.1": at(1),            # superseded by rc.2
            "v1.2.3-rc.2": at(5),            # exactly seven days before the boundary
            "v1.2.4-rc.1": at(4, 12),
            "v1.3.0-rc.1": at(5, 0, 0, 1),   # one second inside the quiet period
            "v1.3.1-rc.1": None,             # its release failed
            "v1.3.2-rc.1": at(2),
        }
        tags = {name: parse_release_tag(name) for name in ("v1.2.2", *published)}
        releases = [
            {"id": index, "tag_name": name, "draft": False, "prerelease": True, "immutable": True,
             "published_at": format_boundary(moment)}
            for index, (name, moment) in enumerate(published.items(), start=1) if moment is not None
        ]
        latest = parse_release_tag("v1.2.2").core_precedence
        selection = select_promotion(tags, releases, latest, at(12))
        self.assertEqual(["v1.2.3-rc.2", "v1.2.4-rc.1", "v1.3.2-rc.1"],
                         [candidate.tag for candidate, _ in selection.qualified])
        self.assertEqual(["v1.2.3-rc.2", "v1.2.4-rc.1", "v1.3.2-rc.1"],
                         [release["tag_name"] for _, release in selection.qualified])
        self.assertEqual(2, len(selection.waiting))
        self.assertRegex(selection.waiting[0], r"^1\.3\.0: .*published at 2027-01-05T00:00:01Z, after 2027-01-05T00:00:00Z$")
        self.assertRegex(selection.waiting[1], r"^1\.3\.1: .*v1\.3\.1-rc\.1 has no published prerelease$")
        self.assertEqual(["v1.3.2-rc.1"],
                         [candidate.tag for candidate, _ in select_promotion(tags, releases, latest, at(11)).qualified])
        self.assertEqual([], list(select_promotion(tags, releases, latest, at(8)).qualified))
        for state in ({"draft": True}, {"immutable": False}, {"prerelease": False}):
            with self.subTest(state=state):
                changed = [{**release, **state} if release["tag_name"] == "v1.2.4-rc.1" else release
                           for release in releases]
                self.assertNotIn("v1.2.4-rc.1",
                                 [candidate.tag for candidate, _ in select_promotion(tags, changed, latest, at(12)).qualified])

    def test_a_tree_declares_the_rule_its_publisher_verifies(self):
        module = Path(release_module.__file__).resolve()
        self.assertEqual(RELEASE_MODULE_RELATIVE, module.relative_to(REPOSITORY_ROOT).as_posix())
        self.assertEqual(PROMOTION_RULE, declared_promotion_rule(module.read_bytes(), "the release module"))
        self.assertEqual("daily", PROMOTION_RULE)
        self.assertIsNone(declared_promotion_rule(b'"""PROMOTION_RULE = "daily"."""\n', "a module"))
        self.assertIsNone(declared_promotion_rule(b'RULES = (PROMOTION_QUIET_PERIOD, "PROMOTION_RULE")\n', "a module"))
        self.assertEqual("weekly", declared_promotion_rule(b'PROMOTION_RULE = "weekly"\n', "a module"))
        self.assertEqual("daily", declared_promotion_rule(b'PROMOTION_RULE: str = "daily"\n', "a module"))
        # Any other way of binding the name is refused: it is never read as a module without a declaration.
        for source in (
            b'PROMOTION_RULE = "daily"\nPROMOTION_RULE = "weekly"\n',
            b"PROMOTION_RULE = 7\n",
            b'PROMOTION_RULE = OTHER = "daily"\n',
            b"PROMOTION_RULE: str\n",
            b'def rule():\n    PROMOTION_RULE = "daily"\n',
            b'if True:\n    PROMOTION_RULE = "daily"\n',
            b'PROMOTION_RULE, OTHER = ("daily", 0)\n',
            b'PROMOTION_RULE = "dai"\nPROMOTION_RULE += "ly"\n',
            b'for PROMOTION_RULE in ("daily",):\n    pass\n',
        ):
            with self.subTest(source=source), self.assertRaisesRegex(ReleaseError, "exactly once, at module level"):
                declared_promotion_rule(source, "a module")
        with self.assertRaisesRegex(ReleaseError, "cannot be parsed"):
            declared_promotion_rule(b"PROMOTION_RULE = (\n", "a module")

    def test_checked_in_promotion_workflow_contract(self):
        failures: list[str] = []
        self.assertIsNotNone(check_promotion_workflow_contract(failures))
        self.assertEqual([], failures)
        text = (REPOSITORY_ROOT / ".github/workflows/promote-stable-release.yml").read_text(encoding="utf-8")
        self.assertEqual(1, text.count('cron: "0 0 * * *"'))
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "promote-stable-release.yml"
            path.write_text(text.replace('"0 0 * * *"', '"0 0 * * 1"'), encoding="utf-8")
            failures = []
            check_promotion_workflow_contract(failures, path)
            self.assertTrue(any("'on' differs" in failure for failure in failures), failures)


class PromotionRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("git") is None:
            raise unittest.SkipTest("git is unavailable")
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root, cls.commits = promotion_repository(Path(cls.temporary.name))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.summary = Path(scratch.name) / "summary.md"
        self.checked: list[tuple[str, str]] = []

    def github(self, now: datetime, *candidates: tuple[str, str, datetime | None], **options) -> PromotionGitHub:
        api = PromotionGitHub(self.root, self.commits, now, **options)
        for tag, tree, published in candidates:
            api.add_candidate(tag, self.commits[tree], published)
        return api

    def promote(self, api: PromotionGitHub, during_checks=None, reporter: Reporter | None = None) -> list[dict]:
        def check_tree(root: Path, commit: str, version: str) -> None:
            self.checked.append((commit, version))
            if during_checks is not None:
                during_checks()

        return run_promotion(root=self.root, api=api, repository=REPOSITORY,
                             reporter=reporter or Reporter(self.summary), clock=api.clock, check_tree=check_tree)

    def report(self) -> str:
        return self.summary.read_text(encoding="utf-8") if self.summary.exists() else ""

    def boundary_of(self, api: PromotionGitHub, commit: str) -> str:
        return format_boundary(boundary_from_message(api.messages[commit]))

    def two_quiet_cores(self, now: datetime = at(12, 0, 7), **options) -> PromotionGitHub:
        return self.github(now, ("v1.2.3-rc.1", "daily-1", at(4, 10)), ("v1.2.4-rc.1", "daily-2", at(4, 12)),
                           **options)

    def test_promotion_rule_is_read_from_the_candidate_commit(self):
        self.assertIsNone(promotion_rule_at(self.root, self.commits["weekly-1"]))
        self.assertIsNone(promotion_rule_at(self.root, self.commits["earlier-1"]))
        self.assertEqual(PROMOTION_RULE, promotion_rule_at(self.root, self.commits["daily-1"]))
        self.assertEqual("weekly", promotion_rule_at(self.root, self.commits["declared-weekly-1"]))
        with self.assertRaisesRegex(ReleaseError, "holds no release module"):
            promotion_rule_at(self.root, self.commits["base"])

    def test_one_run_promotes_every_quiet_core_in_version_order(self):
        api = self.two_quiet_cores()
        subjects = self.promote(api)
        self.assertEqual(["v1.2.3", "v1.2.4"], [subject["tag"] for subject in subjects])
        self.assertEqual(["v1.2.3", "v1.2.4"], api.created_tags)
        self.assertEqual({"v1.2.3": self.commits["daily-1"], "v1.2.4": self.commits["daily-2"]}, api.lightweight)
        self.assertEqual([(self.commits["daily-1"], "1.2.3"), (self.commits["daily-2"], "1.2.4")], self.checked)
        self.assertEqual("v1.2.4", api.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])
        first, second = subjects
        head = api.branches["release"]
        self.assertEqual(second["branchCommit"], head)
        self.assertEqual([first["branchCommit"]], api.commits[head]["parents"])
        self.assertEqual([RELEASE_BRANCH_ROOT], api.commits[first["branchCommit"]]["parents"])
        self.assertEqual((True, False), (first["bootstrap"], second["bootstrap"]))
        self.assertEqual(("v1.2.2", "v1.2.3"), (first["previousTag"], second["previousTag"]))
        for subject, candidate in ((first, "v1.2.3-rc.1"), (second, "v1.2.4-rc.1")):
            self.assertEqual({"boundary": "2027-01-12T00:00:00Z", "candidateTag": candidate,
                              "candidateRelease": api.release_for(candidate)["id"]}, subject["promotion"])
            self.assertEqual("2027-01-12T00:00:00Z", self.boundary_of(api, subject["branchCommit"]))
            self.assertEqual(stamp_files(read_release_files(self.root, subject["commit"]), subject["version"]),
                             api.commits[subject["branchCommit"]]["files"])
        body = api.release_for("v1.2.4")["body"]
        self.assertIn("## v1.2.4-rc.1\n\nNotes of v1.2.4-rc.1.", body)
        self.assertNotIn("v1.2.3-rc.1", body)
        self.assertTrue(body.endswith("/compare/v1.2.3...v1.2.4\n"), body)
        self.assertEqual([], api.publisher_errors)
        report = self.report()
        self.assertLess(report.index("## Published v1.2.3"), report.index("## Published v1.2.4"))
        self.assertIn("## Stable promotion\n\nBoundary: `2027-01-12T00:00:00Z`\n\n"
                      "Promotions completed, in order: `v1.2.3`, `v1.2.4`\n", report)
        writes = len(api.writes)
        self.assertEqual([], self.promote(api))
        self.assertEqual(writes, len(api.writes))

    def test_a_core_waits_while_its_last_candidate_is_inside_the_quiet_period(self):
        api = self.github(at(12, 23, 59, 59), ("v1.2.3-rc.1", "daily-1", at(5, 0, 0, 1)))
        self.assertEqual([], self.promote(api))
        self.assertEqual([], api.writes)
        self.assertIn("## No stable promotion\n\nBoundary: `2027-01-12T00:00:00Z`\n\n"
                      "No core qualifies at this boundary.\n", self.report())
        self.assertIn("- 1.2.3: its last candidate v1.2.3-rc.1 was published at 2027-01-05T00:00:01Z", self.report())
        api.now = at(13)
        self.assertEqual(["v1.2.3"], [subject["tag"] for subject in self.promote(api)])
        self.assertEqual("2027-01-13T00:00:00Z", self.boundary_of(api, api.branches["release"]))

    def test_a_newer_candidate_restarts_the_quiet_period_of_its_core_only(self):
        api = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "daily-1", at(1)), ("v1.2.3-rc.2", "daily-2", at(10)))
        self.assertEqual([], self.promote(api))
        self.assertEqual([], api.writes)
        api = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "daily-1", at(4)), ("v1.2.4-rc.1", "daily-2", at(10)))
        self.assertEqual(["v1.2.3"], [subject["tag"] for subject in self.promote(api)])
        self.assertNotIn("v1.2.4", api.lightweight)
        self.assertIn("Cores still waiting:\n\n- 1.2.4: its last candidate v1.2.4-rc.1 was published at", self.report())
        api.now = at(17, 0, 7)
        self.assertEqual(["v1.2.4"], [subject["tag"] for subject in self.promote(api)])

    def test_a_failed_promotion_stops_the_run_and_is_resumed_before_any_higher_core(self):
        api = self.two_quiet_cores()
        api.fail_once.add((SIGNATURE_GUARD_WORKFLOW, "v1.2.3", "created-tag"))
        with self.assertRaisesRegex(ReleaseError, "Verify created release tag: run .* concluded 'failure'"):
            self.promote(api)
        self.assertEqual(["v1.2.3"], api.created_tags)
        self.assertNotIn("release", api.branches)
        self.assertEqual("v1.2.2", api.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])
        self.assertRegex(self.report(), r"^## No stable promotion\n\nBoundary: `2027-01-12T00:00:00Z`\n\n"
                                        r"The run stopped on a failure at core 1\.2\.3: Verify created release tag: run ")
        self.assertIn("Qualifying cores this run did not reach:\n\n- 1.2.4\n", self.report())
        self.assertNotIn("No core qualifies", self.report())
        subjects = self.promote(api)
        self.assertEqual(["v1.2.3", "v1.2.4"], [subject["tag"] for subject in subjects])
        self.assertEqual(["v1.2.3", "v1.2.4"], api.created_tags)
        self.assertEqual("v1.2.4", api.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])

    def test_a_failure_after_publication_is_reported_at_its_core_and_not_as_completed(self):
        for phase, check in (("release-branch", RELEASE_BRANCH_CHECK), ("published-release", PUBLISHED_RELEASE_CHECK)):
            with self.subTest(phase=phase):
                self.summary.unlink(missing_ok=True)
                api = self.two_quiet_cores()
                api.fail_once.add((SIGNATURE_GUARD_WORKFLOW, "v1.2.4", phase))
                with self.assertRaisesRegex(ReleaseError, f"{check}: run .* concluded 'failure'"):
                    self.promote(api)
                self.assertEqual(["v1.2.3", "v1.2.4"], api.created_tags)
                self.assertIn("## Stable promotion\n\nBoundary: `2027-01-12T00:00:00Z`\n\n"
                              "Promotions completed, in order: `v1.2.3`\n\n"
                              f"The run stopped on a failure at core 1.2.4: {check}: run ", self.report())
                # The publisher had already published v1.2.4: it is GitHub Latest, and no later run takes it again.
                self.assertEqual("v1.2.4", api.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])
                writes = len(api.writes)
                self.assertEqual([], self.promote(api))
                self.assertEqual(writes, len(api.writes))

    def test_a_candidate_tagged_during_the_run_keeps_its_core_from_the_stable_tag(self):
        api = self.two_quiet_cores()

        def push_a_newer_candidate() -> None:
            if self.checked[-1][1] == "1.2.4" and "v1.2.4-rc.2" not in api.candidate_tags:
                api.add_candidate("v1.2.4-rc.2", self.commits["daily-3"], None)

        subjects = self.promote(api, during_checks=push_a_newer_candidate)
        self.assertEqual(["v1.2.3"], [subject["tag"] for subject in subjects])
        self.assertEqual(["v1.2.3"], api.created_tags)
        self.assertEqual("v1.2.3", api.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])
        self.assertIn("Promotions completed, in order: `v1.2.3`\n\n"
                      "Qualifying cores this run published nothing for:\n\n"
                      "- 1.2.4: v1.2.4-rc.2 was tagged after this run selected v1.2.4-rc.1, so the core is no longer "
                      "quiet and nothing is published\n", self.report())
        writes = len(api.writes)
        self.assertEqual([], self.promote(api))
        self.assertEqual(writes, len(api.writes))
        self.assertIn("- 1.2.4: its last candidate v1.2.4-rc.2 has no published prerelease\n", self.report())

    def test_a_draft_holds_the_higher_cores_until_it_is_recovered(self):
        api = self.two_quiet_cores()
        api.fail_once.add((PUBLISHER_WORKFLOW, "v1.2.3", ""))
        with self.assertRaisesRegex(ReleaseError, "immutable publisher: run .* concluded 'failure'"):
            self.promote(api)
        written = api.branches["release"]
        with self.assertRaisesRegex(ReleaseError, "a Draft uses v1.2.3; recover it by dispatching"):
            self.promote(api)
        self.assertEqual(["v1.2.3"], api.created_tags)
        self.assertEqual(written, api.branches["release"])
        api.releases.remove(api.release_for("v1.2.3"))
        api.now = at(13, 0, 7)
        first, second = self.promote(api)
        self.assertEqual(written, first["branchCommit"])
        self.assertEqual("2027-01-12T00:00:00Z", first["promotion"]["boundary"])
        self.assertEqual("2027-01-13T00:00:00Z", second["promotion"]["boundary"])
        self.assertEqual([written], api.commits[second["branchCommit"]]["parents"])
        self.assertEqual(["v1.2.3", "v1.2.4"], api.created_tags)
        # The other recovery: the maintainer dispatches the publisher on the same tag.
        dispatched = self.two_quiet_cores()
        dispatched.fail_once.add((PUBLISHER_WORKFLOW, "v1.2.3", ""))
        with self.assertRaisesRegex(ReleaseError, "immutable publisher: run .* concluded 'failure'"):
            self.promote(dispatched)
        dispatched.publish("v1.2.3")
        self.assertEqual("v1.2.3", dispatched.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])
        (subject,) = self.promote(dispatched)
        self.assertEqual(("v1.2.4", "v1.2.3"), (subject["tag"], subject["previousTag"]))
        self.assertEqual(["v1.2.3", "v1.2.4"], dispatched.created_tags)

    def test_a_core_no_run_can_promote_is_passed_over_and_fails_the_run(self):
        elsewhere = self.two_quiet_cores()
        elsewhere.lightweight["v1.2.3"] = self.commits["daily-3"]
        elsewhere.tags = (*elsewhere.tags, "v1.2.3")
        occupied = self.two_quiet_cores()
        occupied.releases.append({"id": 650, "tag_name": "v1.2.3", "draft": False, "prerelease": False,
                                  "immutable": True, "published_at": "2027-01-06T00:00:00Z", "assets": []})
        for label, api, reason in (
            ("tag-elsewhere", elsewhere, "v1.2.3 exists and points at " + self.commits["daily-3"]),
            ("release-exists", occupied, "a Release already uses v1.2.3"),
        ):
            with self.subTest(label=label):
                self.summary.unlink(missing_ok=True)
                with self.assertRaisesRegex(ReleaseError, f"passed over cores that no run can promote: 1.2.3: {reason}"):
                    self.promote(api)
                self.assertEqual(["v1.2.4"], api.created_tags)
                self.assertEqual("v1.2.4", api.get(f"/repos/{REPOSITORY}/releases/latest")["tag_name"])
                self.assertEqual([], api.publisher_errors)
                self.assertIn("Promotions completed, in order: `v1.2.4`\n\n"
                              "The run fails: it passed over a core that no run can promote.\n", self.report())
                self.assertRegex(self.report(), rf"- 1\.2\.3: {reason}.*; this core is never promoted\n")
                self.assertEqual([], self.promote(api))

    def test_a_core_with_the_runtime_digest_of_latest_publishes_nothing(self):
        commit = self.commits["daily-1"]
        digest = runtime_digest(stamp_files(read_release_files(self.root, commit), "1.2.3"),
                                input_manifest_at(self.root, commit))
        api = self.two_quiet_cores(latest_digest=digest)
        self.assertEqual(["v1.2.4"], [subject["tag"] for subject in self.promote(api)])
        self.assertEqual(["v1.2.4"], api.created_tags)
        self.assertIn(f"- 1.2.3: its last candidate v1.2.3-rc.1 carries the runtime digest of GitHub Latest v1.2.2 ({digest})",
                      self.report())
        body = api.release_for("v1.2.4")["body"]
        self.assertLess(body.index("## v1.2.3-rc.1"), body.index("## v1.2.4-rc.1"))
        self.assertTrue(body.endswith("/compare/v1.2.2...v1.2.4\n"), body)

    def test_the_publisher_derives_the_same_subject_and_rejects_a_core_that_does_not_qualify(self):
        api = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "daily-1", at(4, 10)))
        (promoted,) = self.promote(api)
        head = api.branches["release"]

        def derive() -> dict:
            with tempfile.TemporaryDirectory() as scratch:
                return subject_for_publisher(self.root, api, REPOSITORY, "v1.2.3", Path(scratch), api.clock)

        self.assertEqual(promoted, derive())
        recorded = api.messages[head]
        api.messages[head] = recorded.replace("2027-01-12", "2027-01-11")
        with self.assertRaisesRegex(ReleaseError, r"at the recorded boundary 2027-01-11T00:00:00Z, the core of v1\.2\.3 "
                                                  r"does not qualify for promotion \(1\.2\.3: its last candidate "
                                                  r"v1\.2\.3-rc\.1 was published at 2027-01-04T10:00:00Z"):
            derive()
        api.messages[head] = recorded.replace("2027-01-12", "2027-01-14")
        with self.assertRaisesRegex(ReleaseError, "the promotion boundary 2027-01-14T00:00:00Z is after now"):
            derive()
        api.messages[head] = recorded
        api.add_candidate("v1.2.3-rc.2", self.commits["daily-2"], at(12, 0, 1))
        with self.assertRaisesRegex(ReleaseError, r"does not qualify for promotion \(1\.2\.3: its last candidate "
                                                  r"v1\.2\.3-rc\.2 was published"):
            derive()
        api.release_for("v1.2.3-rc.2")["published_at"] = "2027-01-04T11:00:00Z"
        with self.assertRaisesRegex(ReleaseError, "v1.2.3 does not point at the commit of its promoted candidate v1.2.3-rc.2"):
            derive()
        absent = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "daily-1", at(4, 10)))
        self.promote(absent)
        del absent.candidate_tags["v1.2.3-rc.1"]
        absent.tags = tuple(name for name in absent.tags if name != "v1.2.3-rc.1")
        with self.assertRaisesRegex(ReleaseError, "it has no candidate above the previous stable version"):
            with tempfile.TemporaryDirectory() as scratch:
                subject_for_publisher(self.root, absent, REPOSITORY, "v1.2.3", Path(scratch), absent.clock)

    def test_a_weekly_rule_candidate_is_promoted_only_as_the_highest_core_at_a_monday_boundary(self):
        # The lower candidate's tree holds its release module where it lay before the package was renamed.
        candidates = (("v1.2.3-rc.1", "earlier-1", at(1, 0, 53)), ("v1.2.4-rc.1", "weekly-2", at(1, 3, 45)))
        # Both are quiet at the daily boundary of Saturday the 9th, and neither at the Monday before it.
        saturday = self.github(at(9, 0, 7), *candidates)
        self.assertEqual(2, len(select_promotion({name: parse_release_tag(name) for name in saturday.tags},
                                                 saturday.releases, parse_release_tag("v1.2.2").core_precedence,
                                                 at(9)).qualified))
        self.assertEqual([], self.promote(saturday))
        self.assertEqual([], saturday.writes)
        for core in ("1.2.3", "1.2.4"):
            self.assertIn(f"- {core}: the commit of its last candidate v{core}-rc.1 carries the weekly rule, which "
                          "promotes only the highest qualifying core; at the weekly boundary 2027-01-04T00:00:00Z "
                          "no core qualifies yet\n", self.report())
        for label, now in (("the scheduled run", at(11, 0, 7)), ("a later dispatch", at(13, 9))):
            with self.subTest(label=label):
                self.summary.unlink(missing_ok=True)
                api = self.github(now, *candidates)
                (subject,) = self.promote(api)
                self.assertEqual("v1.2.4", subject["tag"])
                self.assertEqual("2027-01-11T00:00:00Z", subject["promotion"]["boundary"])
                self.assertEqual("2027-01-11T00:00:00Z", self.boundary_of(api, subject["branchCommit"]))
                self.assertEqual(["v1.2.4"], api.created_tags)
                self.assertEqual([], api.publisher_errors)
                self.assertIn("- 1.2.3: the commit of its last candidate v1.2.3-rc.1 carries the weekly rule, which "
                              "promotes only the highest qualifying core; at the weekly boundary "
                              "2027-01-11T00:00:00Z that is 1.2.4\n", self.report())
                self.assertEqual([], self.promote(api))

    def test_each_candidate_is_promoted_under_the_rule_of_its_own_commit(self):
        api = self.github(at(13, 0, 7), ("v1.2.3-rc.1", "weekly-1", at(1)), ("v1.2.4-rc.1", "daily-1", at(5, 12)))
        first, second = self.promote(api)
        self.assertEqual(("v1.2.3", "v1.2.4"), (first["tag"], second["tag"]))
        self.assertEqual("2027-01-11T00:00:00Z", first["promotion"]["boundary"])
        self.assertEqual("2027-01-13T00:00:00Z", second["promotion"]["boundary"])
        self.assertEqual([], api.publisher_errors)
        api = self.github(at(13, 0, 7), ("v1.2.3-rc.1", "weekly-1", at(1)), ("v1.2.4-rc.1", "daily-1", at(2)))
        (subject,) = self.promote(api)
        self.assertEqual("v1.2.4", subject["tag"])
        self.assertEqual("2027-01-13T00:00:00Z", subject["promotion"]["boundary"])
        self.assertEqual(["v1.2.4"], api.created_tags)
        self.assertEqual([], api.publisher_errors)

    def test_a_declared_rule_the_promotion_does_not_apply_stops_before_any_write(self):
        # A declaration is never read as the weekly rule: only a module without one carries that rule.
        api = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "declared-weekly-1", at(4)))
        with self.assertRaisesRegex(ReleaseError, "declares the promotion rule 'weekly', which this promotion does not apply"):
            self.promote(api)
        self.assertEqual([], api.writes)
        self.assertIn("The run stopped on a failure at core 1.2.3: the commit of v1.2.3-rc.1, ", self.report())
        higher = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "declared-weekly-1", at(4)), ("v1.2.4-rc.1", "daily-1", at(4)))
        with self.assertRaisesRegex(ReleaseError, "which this promotion does not apply"):
            self.promote(higher)
        self.assertEqual([], higher.writes)
        self.assertIn("Qualifying cores this run did not reach:\n\n- 1.2.4\n", self.report())

    def test_a_summary_that_cannot_be_written_does_not_hide_the_failure(self):
        class Unwritable(Reporter):
            def summary(self, text: str) -> None:
                raise OSError("the summary file is gone")

        api = self.github(at(12, 0, 7), ("v1.2.3-rc.1", "declared-weekly-1", at(4)))
        printed = io.StringIO()
        with contextlib.redirect_stderr(printed), self.assertRaisesRegex(ReleaseError, "which this promotion does not apply"):
            self.promote(api, reporter=Unwritable())
        self.assertEqual("release: the job summary could not be closed: the summary file is gone\n", printed.getvalue())
        # A run that did not fail keeps the earlier behavior: an unwritten summary fails it.
        with self.assertRaisesRegex(OSError, "the summary file is gone"):
            self.promote(self.github(at(12, 0, 7)), reporter=Unwritable())


if __name__ == "__main__":
    unittest.main()
