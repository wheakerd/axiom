"""Tag-driven release candidates and the daily stable promotion of Axiom.

Two branches carry the installed tree. ``preview`` holds one GitHub-signed
commit per release candidate ``vX.Y.Z-rc.N``: the tagged ``plugin/`` tree with
the candidate's version stamped into both plugin manifests, ``LICENSE``, and
two generated catalogs that name the marketplace ``axiom-preview`` and select
``preview``. ``release`` holds one such commit per stable version ``vX.Y.Z``,
without catalogs; both catalogs on ``main`` select it.

A maintainer pushes a signed candidate tag on a GitHub-signed ``main`` commit,
and the Release workflow runs ``run_release`` on it. A stable tag pushed by
hand is refused before any read or write: stable tags come only from the
promotion. Every candidate gate reads GitHub and the tagged tree before the
first write:

1. the tag is ``vX.Y.Z-rc.N``, and an annotated tag carries a verified
   signature;
2. the tagged commit is on ``main`` history with GitHub's signature;
3. the required checks and ``Verify created release tag`` succeeded on it;
4. the candidate's core is above every stable tag, and the candidate is either
   the next unused ``rc.N`` of the highest core among all release tags or
   ``rc.1`` of that core's immediate patch, minor, or major successor;
5. the runtime digest differs from the one recorded for the newest published
   release of either kind;
6. no Release uses the tag, and ``preview`` descends from the branch root,
   holds only the preview paths, and carries an older version;
7. the tagged tree with both manifests stamped passes the repository checks.

It then writes one ``preview`` commit, the Draft of a prerelease, the
immutable publisher run, which publishes with ``make_latest=false``, and the
observations. GitHub Latest does not change.

The promotion workflow runs ``run_promotion`` every day at 00:00 UTC and on a
recovery dispatch. Its boundary is the most recent 00:00 UTC at or before the
run. A core qualifies when it is above GitHub Latest's version, its last
candidate tag has a published prerelease, and that prerelease was published at
or before the boundary minus seven days. A run promotes every qualifying core,
from the lowest to the highest, so each becomes a stable Release in turn and
GitHub Latest ends at the highest.

For each core, every gate that does not need the stable tag runs first, so
creating the lightweight tag ``vX.Y.Z`` on the candidate's commit with
``GITHUB_TOKEN`` is the first write. A candidate whose runtime digest equals
Latest's publishes nothing. The promotion then dispatches ``Verify created
release tag``, writes one ``release`` commit whose message records the
boundary, stages the Draft, runs the publisher, which sets
``make_latest=true``, and dispatches the observations. A promotion that failed
after its tag resumes only when the tag points at the candidate's commit, no
Release or Draft uses it, and ``release`` holds the pre-promotion head or a
GitHub-signed commit with exactly this tag's tree. A failure stops the run,
so the cores above the failed one wait until a later run has published it. A
core whose stable tag points at another commit, or whose tag a Release already
uses, can never be promoted: the run reports it, promotes the cores above it,
and then fails.

The publisher of a stable version runs at that version's tagged commit, so a
candidate is promoted under the rule its commit carries. A tree declares its
rule as ``PROMOTION_RULE`` in this module, and the promotion reads it from the
candidate's commit before any write. A tree whose release module carries no
declaration is under the weekly rule: its candidate is promoted at the most
recent Monday 00:00 UTC boundary, and only when its core is the highest
qualifying core.

Neither branch carries ``.github/workflows/``: ``GITHUB_TOKEN`` cannot write
workflow files. An absent branch starts at ``main``'s root commit, whose tree
holds only ``LICENSE``.

Standard library only; it runs no AI model or agent.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

from .context import REPOSITORY_ROOT, display_path
from .manifests import MANIFEST_FILES, RELEASE_BRANCH
from .release_versions import (
    ReleaseVersion,
    parse_release_tag,
    parse_release_version,
    parse_stable_version,
)
from .runtime_identity import INPUT_MANIFEST_RELATIVE, compute_runtime_contract
from .yaml_subset import (
    CanonicalYamlError,
    CanonicalYamlScalar,
    parse_canonical_yaml_document,
)


API_VERSION = "2026-03-10"
GITHUB_ACTIONS_APP_ID = 15368
REPOSITORY_URL = "https://github.com/wheakerd/axiom"
RELEASE_BRANCH_REF = f"refs/heads/{RELEASE_BRANCH}"
PREVIEW_BRANCH = "preview"
PREVIEW_BRANCH_REF = f"refs/heads/{PREVIEW_BRANCH}"
PREVIEW_MARKETPLACE = "axiom-preview"
# main's root commit; its tree holds only LICENSE. An absent release or preview
# branch starts here, so neither branch ever contains .github/workflows/.
RELEASE_BRANCH_ROOT = "fb86eb61e8161642c627bcce84c214730634b570"
CODEX_MANIFEST = MANIFEST_FILES[0]
CATALOG_FILES = (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json")
REQUIRED_CHECKS = (
    "repository-guards",
    "unit-and-integration-tests",
    "hook-runtime-gate",
    "Verify signed main history",
)
CREATED_TAG_CHECK = "Verify created release tag"
RELEASE_BRANCH_CHECK = "Verify release branch commit"
PUBLISHED_RELEASE_CHECK = "Observe published immutable release"
PUBLISHER_WORKFLOW = "publish-immutable-release.yml"
SIGNATURE_GUARD_WORKFLOW = "release-signature-guard.yml"
WORKFLOW_PATH = REPOSITORY_ROOT / ".github" / "workflows" / "release.yml"
PROMOTION_WORKFLOW_PATH = REPOSITORY_ROOT / ".github" / "workflows" / "promote-stable-release.yml"
PROMOTION_QUIET_PERIOD = timedelta(days=7)
# The promotion rule that this tree's publisher verifies. The promotion reads
# this assignment from a candidate's commit with ``promotion_rule_at``, so it
# stays one plain string assignment at module level. A tree whose release
# module carries no such assignment is under the weekly rule: a Monday
# boundary, and only the highest qualifying core.
PROMOTION_RULE = "daily"
RELEASE_MODULE_RELATIVE = ".ci/validation/release.py"
# Where a tree tagged before the validation package was renamed holds this
# module. A published tag is never rewritten, so its tree keeps this path.
RELEASE_MODULE_EARLIER = (".ci/axiom_validation/release.py",)
BOUNDARY_TRAILER = "Promotion-Boundary"
BOUNDARY_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
BOUNDARY_LINE = re.compile(rf"^{BOUNDARY_TRAILER}: ([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}T00:00:00Z)$", re.MULTILINE)
RELEASE_NOTES_MAX_CHARACTERS = 125_000
FILE_MODE = "100644"
FIXED_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
POLL_SECONDS = 20
CHECK_TIMEOUT_SECONDS = 75 * 60
RUN_DISCOVERY_SECONDS = 5 * 60
RUN_TIMEOUT_SECONDS = 45 * 60
CHECK_OUTPUT_LIMIT = 4000
OID_PATTERN = re.compile(r"[0-9a-f]{40}")
DIGEST_PATTERN = re.compile(r"sha256:[0-9a-f]{64}")
REPOSITORY_PATTERN = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SIGNATURE_BLOCK = re.compile(
    r"(?:\A|\n)-----BEGIN (?:PGP|SSH) SIGNATURE-----\n.*\Z", re.DOTALL
)
CREATE_COMMIT_MUTATION = (
    "mutation($input: CreateCommitOnBranchInput!) { "
    "createCommitOnBranch(input: $input) { commit { oid } } }"
)
SIGNATURE_QUERY = (
    "query($owner: String!, $name: String!, $oid: GitObjectID!) { "
    "repository(owner: $owner, name: $name) { object(oid: $oid) { "
    "... on Commit { oid signature { isValid state wasSignedByGitHub } } } } }"
)


@dataclass(frozen=True)
class Channel:
    """One branch that carries installed trees, and the top-level paths it holds."""

    branch: str
    ref: str
    entries: tuple[tuple[str, str], ...]
    candidate: bool


RELEASE_CHANNEL = Channel(
    RELEASE_BRANCH, RELEASE_BRANCH_REF, (("LICENSE", "blob"), ("plugin", "tree")), False
)
PREVIEW_CHANNEL = Channel(
    PREVIEW_BRANCH,
    PREVIEW_BRANCH_REF,
    (("LICENSE", "blob"), ("plugin", "tree"), (".agents", "tree"), (".claude-plugin", "tree")),
    True,
)


def channel_for(version: ReleaseVersion) -> Channel:
    """Return the branch that carries a version: ``preview`` for a candidate."""
    return PREVIEW_CHANNEL if version.is_candidate else RELEASE_CHANNEL


class ReleaseError(RuntimeError):
    """A fail-closed release decision."""


class Api(Protocol):
    def get(self, path: str, *, allow_not_found: bool = False) -> Any: ...

    def download(self, path: str) -> bytes: ...

    def post(self, path: str, payload: dict[str, Any]) -> Any: ...

    def upload(self, url: str, data: bytes, content_type: str) -> Any: ...

    def graphql(self, query: str, variables: dict[str, Any]) -> Any: ...


class GitHubClient:
    """No-retry GitHub REST, GraphQL, download, and upload client for one token."""

    def __init__(
        self,
        token: str,
        *,
        api_url: str = "https://api.github.com",
        user_agent: str = "axiom-release",
    ) -> None:
        if not token:
            raise ReleaseError("a GitHub token is required")
        if not api_url.startswith("https://"):
            raise ReleaseError("the GitHub API URL must use HTTPS")
        self.api_url = api_url.rstrip("/")
        self.token = token
        self.user_agent = user_agent

    def _send(
        self,
        method: str,
        url: str,
        data: bytes | None,
        content_type: str,
        *,
        accept: str = "application/vnd.github+json",
        allow_not_found: bool = False,
        raw: bool = False,
    ) -> Any:
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Accept": accept,
                "Authorization": f"Bearer {self.token}",
                "Content-Type": content_type,
                "User-Agent": self.user_agent,
                "X-GitHub-Api-Version": API_VERSION,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            if allow_not_found and error.code == 404:
                return None
            try:
                detail = json.loads(error.read().decode("utf-8")).get("message")
            except (UnicodeError, json.JSONDecodeError, AttributeError):
                detail = None
            suffix = f": {detail}" if isinstance(detail, str) and detail else ""
            raise ReleaseError(f"GitHub {method} {url} returned HTTP {error.code}{suffix}") from error
        except (OSError, urllib.error.URLError) as error:
            raise ReleaseError(
                f"GitHub {method} {url} did not return a definitive response: {error}"
            ) from error
        if raw:
            return body
        if not body:
            return None
        try:
            return json.loads(body.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ReleaseError(f"GitHub {method} {url} returned invalid JSON") from error

    def _path(self, path: str) -> str:
        if not path.startswith("/"):
            raise ReleaseError("GitHub API paths must be absolute")
        return f"{self.api_url}{path}"

    def get(self, path: str, *, allow_not_found: bool = False) -> Any:
        return self._send(
            "GET", self._path(path), None, "application/json", allow_not_found=allow_not_found
        )

    def download(self, path: str) -> bytes:
        return self._send(
            "GET", self._path(path), None, "application/json",
            accept="application/octet-stream", raw=True,
        )

    def post(self, path: str, payload: dict[str, Any]) -> Any:
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        return self._send("POST", self._path(path), data, "application/json")

    def upload(self, url: str, data: bytes, content_type: str) -> Any:
        if not url.startswith("https://uploads.github.com/"):
            raise ReleaseError("release assets upload only to uploads.github.com")
        return self._send("POST", url, data, content_type)

    def graphql(self, query: str, variables: dict[str, Any]) -> Any:
        response = self.post("/graphql", {"query": query, "variables": variables})
        if not isinstance(response, dict) or response.get("errors"):
            raise ReleaseError(f"GitHub GraphQL request failed: {response!r}")
        return response.get("data")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Clock:
    """Wall clock, UTC time, and sleep, injectable for offline tests."""

    now: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    utc_now: Callable[[], datetime] = _utc_now


@dataclass
class Reporter:
    """Write the job summary, or print it locally."""

    summary_path: Path | None = None

    def summary(self, text: str) -> None:
        if self.summary_path is None:
            sys.stdout.write(text)
            return
        with self.summary_path.open("a", encoding="utf-8") as stream:
            stream.write(text)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ReleaseError(message)


def _quoted(value: str) -> str:
    return urllib.parse.quote(value, safe="")


def validate_repository(repository: str) -> None:
    _require(REPOSITORY_PATTERN.fullmatch(repository) is not None, f"invalid repository {repository!r}")


def parse_tag(tag: str) -> ReleaseVersion:
    """Return the version a release tag ``vX.Y.Z`` or ``vX.Y.Z-rc.N`` names."""
    version = parse_release_tag(tag)
    _require(
        version is not None,
        f"{tag!r} is not a release tag vX.Y.Z or a release candidate tag vX.Y.Z-rc.N",
    )
    return version


def validate_tag(tag: str) -> str:
    """Return the version text a release tag names."""
    return parse_tag(tag).text


def immediate_successors(core: str) -> tuple[str, str, str]:
    """Return the next patch, minor, and major versions of a stable core."""
    _require(parse_stable_version(core) is not None, f"invalid version {core!r}")
    major, minor, patch = (int(part) for part in core.split("."))
    return (
        f"{major}.{minor}.{patch + 1}",
        f"{major}.{minor + 1}.0",
        f"{major + 1}.0.0",
    )


def promotion_boundary(now: datetime) -> datetime:
    """Return the most recent 00:00 UTC at or before ``now``."""
    _require(now.tzinfo is not None, "the promotion clock must be timezone-aware")
    moment = now.astimezone(timezone.utc)
    return datetime(moment.year, moment.month, moment.day, tzinfo=timezone.utc)


def weekly_boundary(now: datetime) -> datetime:
    """Return the most recent Monday 00:00 UTC at or before ``now``.

    This is the boundary of the weekly rule, which a candidate carries when
    its commit's release module has no ``PROMOTION_RULE`` declaration.
    """
    day = promotion_boundary(now)
    return day - timedelta(days=day.weekday())


def format_boundary(boundary: datetime) -> str:
    return boundary.astimezone(timezone.utc).strftime(BOUNDARY_FORMAT)


def parse_boundary(text: str) -> datetime:
    """Parse one boundary, 00:00 UTC of a day, in the fixed format."""
    try:
        boundary = datetime.strptime(text, BOUNDARY_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError as error:
        raise ReleaseError(f"{text!r} is not a promotion boundary") from error
    _require(
        format_boundary(boundary) == text and promotion_boundary(boundary) == boundary,
        f"the promotion boundary {text} is not 00:00 UTC of a day",
    )
    return boundary


def boundary_from_message(message: str) -> datetime:
    """Return the boundary that one ``release`` commit message records exactly once."""
    matches = BOUNDARY_LINE.findall(message)
    _require(
        len(matches) == 1,
        f"the release commit message must record exactly one `{BOUNDARY_TRAILER}:` line",
    )
    return parse_boundary(matches[0])


def published_at(release: dict[str, Any]) -> datetime:
    value = release.get("published_at")
    try:
        return datetime.strptime(str(value), BOUNDARY_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError as error:
        raise ReleaseError(
            f"the {release.get('tag_name')} Release has no publication time {value!r}"
        ) from error


def git(root: Path, *arguments: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise ReleaseError(f"git {' '.join(arguments)} failed: {detail}")
    return result.stdout


# --- The stamped installed tree -------------------------------------------


def read_release_files(root: Path, commit: str) -> dict[str, bytes]:
    """Return ``plugin/**`` and ``LICENSE`` at a commit, as regular-file bytes."""
    raw = git(root, "ls-tree", "-r", "-z", commit, "--", "LICENSE", "plugin")
    files: dict[str, bytes] = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        mode, kind, blob = meta.decode("ascii").split(" ")
        relative = path.decode("utf-8")
        _require(
            kind == "blob" and mode == FILE_MODE,
            f"{relative} at {commit} is {mode} {kind}; the release tree holds only "
            f"regular {FILE_MODE} files",
        )
        files[relative] = git(root, "cat-file", "blob", blob)
    _require("LICENSE" in files, f"LICENSE is missing at {commit}")
    for manifest in MANIFEST_FILES:
        _require(manifest in files, f"{manifest} is missing at {commit}")
    return files


def stamp_manifest(data: bytes, version: str, label: str) -> bytes:
    """Insert ``version`` after ``name`` in one versionless canonical manifest."""
    _require(parse_release_version(version) is not None, f"invalid version {version!r}")
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=OrderedDict)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ReleaseError(f"{label} is not valid JSON: {error}") from error
    _require(isinstance(document, OrderedDict), f"{label} must be one JSON object")
    _require("version" not in document, f"{label} on main must not declare a version")
    _require(
        (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8") == data,
        f"{label} is not byte-stable in the canonical two-space JSON form",
    )
    stamped: OrderedDict[str, Any] = OrderedDict()
    for key, value in document.items():
        stamped[key] = value
        if key == "name":
            stamped["version"] = version
    _require("version" in stamped, f"{label} has no name field to stamp after")
    return (json.dumps(stamped, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def stamp_files(files: dict[str, bytes], version: str) -> dict[str, bytes]:
    """Return the release tree: the files with both manifests stamped."""
    stamped = dict(files)
    for manifest in MANIFEST_FILES:
        stamped[manifest] = stamp_manifest(files[manifest], version, manifest)
    return stamped


def blob_sha(data: bytes) -> str:
    """Return the Git blob ID of the bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree_sha(files: dict[str, bytes]) -> str:
    """Return the Git tree ID of regular files at slash-separated paths."""
    root: dict[str, Any] = {}
    for path, data in files.items():
        parts = path.split("/")
        _require(all(parts), f"invalid tree path {path!r}")
        node = root
        for part in parts[:-1]:
            child = node.setdefault(part, {})
            _require(isinstance(child, dict), f"{path} collides with a file")
            node = child
        _require(parts[-1] not in node, f"duplicate tree path {path!r}")
        node[parts[-1]] = data

    def encode(node: dict[str, Any]) -> str:
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                entries.append((name + "/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(encode(value))))
            else:
                entries.append((name, FILE_MODE.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(blob_sha(value))))
        payload = b"".join(entry for _, entry in sorted(entries, key=lambda item: item[0].encode()))
        return hashlib.sha1(b"tree %d\0" % len(payload) + payload).hexdigest()

    return encode(root)


def write_tree(files: dict[str, bytes], directory: Path) -> None:
    for path, data in files.items():
        target = directory / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def zip_name(version: str) -> str:
    return f"axiom-v{version}-plugin.zip"


def build_plugin_zip(files: dict[str, bytes]) -> bytes:
    """Build the deterministic zip of the stamped ``plugin/`` tree.

    Members are relative to the plugin root, sorted, stored without compression,
    with a fixed timestamp and Unix mode 0644, so equal trees give equal bytes.
    """
    members = sorted(
        (path.removeprefix("plugin/"), data)
        for path, data in files.items()
        if path.startswith("plugin/")
    )
    _require(bool(members), "the release tree has no plugin/ files")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for relative, data in members:
            info = zipfile.ZipInfo(relative, date_time=FIXED_ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = (0o100000 | 0o644) << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def runtime_digest(files: dict[str, bytes], input_manifest: dict[str, Any]) -> str:
    """Compute the installed-runtime digest of a release tree."""
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="axiom-release-digest-") as directory:
        write_tree(files, Path(directory))
        contract = compute_runtime_contract(Path(directory), input_manifest, failures)
    _require(
        contract is not None and not failures,
        "the runtime digest could not be computed: " + "; ".join(failures),
    )
    return contract.digest


# Where a tree tagged before the validation package was renamed holds the
# input policy. A published tag is never rewritten, so its tree keeps this path.
INPUT_MANIFEST_EARLIER = (".ci/axiom_validation/runtime-contract-inputs-v4.json",)


def input_manifest_at(root: Path, commit: str) -> dict[str, Any]:
    """Return the runtime input policy that a commit's own tree holds."""
    locations = (INPUT_MANIFEST_RELATIVE, *INPUT_MANIFEST_EARLIER)
    held = git(root, "ls-tree", "-z", "--name-only", commit, "--", *locations)
    present = set(held.decode("utf-8").split("\0"))
    relative = next(
        (location for location in locations if location in present),
        INPUT_MANIFEST_RELATIVE,
    )
    try:
        document = json.loads(git(root, "show", f"{commit}:{relative}"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ReleaseError(f"{relative} at {commit} is not valid JSON") from error
    _require(isinstance(document, dict), f"{relative} at {commit} must be an object")
    return document


def preview_catalog(data: bytes, label: str) -> bytes:
    """Rename one canonical ``main`` catalog to ``axiom-preview`` and select ``preview``."""
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=OrderedDict)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ReleaseError(f"{label} is not valid JSON: {error}") from error
    _require(
        isinstance(document, OrderedDict)
        and (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8") == data,
        f"{label} is not byte-stable in the canonical two-space JSON form",
    )
    plugins = document.get("plugins")
    source = plugins[0].get("source") if isinstance(plugins, list) and len(plugins) == 1 and isinstance(plugins[0], dict) else None
    _require(
        document.get("name") == "axiom"
        and isinstance(source, OrderedDict)
        and source.get("ref") == RELEASE_BRANCH,
        f"{label} must name the marketplace axiom and select the {RELEASE_BRANCH!r} branch",
    )
    document["name"] = PREVIEW_MARKETPLACE
    source["ref"] = PREVIEW_BRANCH
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def channel_files(root: Path, commit: str, version: ReleaseVersion) -> dict[str, bytes]:
    """Return the tree a version's branch commit holds.

    Every tree holds the stamped ``plugin/`` directory and ``LICENSE``; a
    candidate's ``preview`` tree also holds both generated preview catalogs.
    """
    files = stamp_files(read_release_files(root, commit), version.text)
    if version.is_candidate:
        for path in CATALOG_FILES:
            files[path] = preview_catalog(git(root, "show", f"{commit}:{path}"), path)
    return files


def tag_notes(message: str, tag: str) -> str:
    """Return a tag's notes: its message without a signature block, with LF endings."""
    parse_tag(tag)
    text = SIGNATURE_BLOCK.sub("", message.replace("\r\n", "\n").replace("\r", "\n")).strip()
    _require(bool(text), f"the {tag} message is empty; the Release needs notes")
    return text


def _finish_notes(text: str, tag: str, previous_tag: str | None) -> str:
    if previous_tag is not None:
        parse_tag(previous_tag)
        text += f"\n\n{REPOSITORY_URL}/compare/{previous_tag}...{tag}"
    body = text + "\n"
    _require(
        len(body) <= RELEASE_NOTES_MAX_CHARACTERS,
        f"the {tag} notes exceed GitHub's {RELEASE_NOTES_MAX_CHARACTERS}-character limit",
    )
    return body


def release_notes(message: str, tag: str, previous_tag: str | None) -> str:
    """Render a candidate's Release body from its tag or commit message.

    A signature block is removed, line endings become LF, and one final line
    links the comparison with the previous release when there is one.
    """
    return _finish_notes(tag_notes(message, tag), tag, previous_tag)


def stable_notes(sections: list[tuple[str, str]], tag: str, previous_tag: str | None) -> str:
    """Render a promoted version's Release body from its candidates' notes.

    Each candidate's notes appear under a heading that names its tag, in
    version order, and one final line links the comparison with the previous
    stable release.
    """
    parse_tag(tag)
    _require(bool(sections), f"no candidate notes for {tag}")
    text = "\n\n".join(f"## {name}\n\n{tag_notes(message, name)}" for name, message in sections)
    return _finish_notes(text, tag, previous_tag)


def branch_commit_message(
    channel: Channel, tag: str, commit: str, boundary: datetime | None
) -> dict[str, str]:
    body = f"Installed tree of {tag}, built from {commit}."
    if boundary is not None:
        body += f"\n\n{BOUNDARY_TRAILER}: {format_boundary(boundary)}"
    return {"headline": f"{channel.branch}: {tag}", "body": body}


# --- GitHub state -----------------------------------------------------------


@dataclass(frozen=True)
class TagTarget:
    """One release tag ref, its peeled commit, and the message that becomes the notes."""

    object_type: str
    object_sha: str
    commit: str
    message: str


def resolve_tag(api: Api, repository: str, tag: str, *, verify: bool = True) -> TagTarget:
    """Resolve a tag to its commit; ``verify`` requires an annotated tag's signature."""
    reference = api.get(f"/repos/{repository}/git/ref/tags/{_quoted(tag)}", allow_not_found=True)
    _require(isinstance(reference, dict), f"tag {tag} does not exist")
    target = reference.get("object") or {}
    sha = target.get("sha")
    _require(
        reference.get("ref") == f"refs/tags/{tag}" and OID_PATTERN.fullmatch(str(sha)) is not None,
        f"refs/tags/{tag} must resolve exactly",
    )
    if target.get("type") == "commit":
        commit = api.get(f"/repos/{repository}/git/commits/{sha}")
        message = commit.get("message") if isinstance(commit, dict) else None
        _require(isinstance(message, str), f"cannot read the message of {sha}")
        return TagTarget("commit", sha, sha, message)
    _require(target.get("type") == "tag", f"{tag} must point at a commit or one annotated tag")
    annotated = api.get(f"/repos/{repository}/git/tags/{sha}")
    _require(isinstance(annotated, dict), f"cannot read the annotated tag {sha}")
    peeled = annotated.get("object") or {}
    verification = annotated.get("verification") or {}
    _require(annotated.get("tag") == tag, f"the annotated tag object {sha} names another tag")
    _require(
        peeled.get("type") == "commit" and OID_PATTERN.fullmatch(str(peeled.get("sha"))) is not None,
        f"the annotated tag {tag} must point directly at a commit",
    )
    _require(
        not verify or verification.get("verified") is True,
        f"the annotated tag {tag} must carry a verified signature",
    )
    message = annotated.get("message")
    _require(isinstance(message, str), f"cannot read the message of the annotated tag {tag}")
    return TagTarget("tag", sha, peeled["sha"], message)


def require_on_main_history(api: Api, repository: str, commit: str) -> None:
    """Require the commit to be main's head or one of its ancestors."""
    comparison = api.get(f"/repos/{repository}/compare/main...{commit}")
    _require(
        isinstance(comparison, dict) and comparison.get("status") in {"identical", "behind"},
        f"{commit} is not on the main history",
    )


def require_github_signature(api: Api, repository: str, commit: str) -> None:
    owner, name = repository.split("/", 1)
    data = api.graphql(SIGNATURE_QUERY, {"owner": owner, "name": name, "oid": commit})
    target = (((data or {}).get("repository") or {}).get("object")) or {}
    signature = target.get("signature") or {}
    _require(
        target.get("oid") == commit
        and signature.get("isValid") is True
        and signature.get("state") == "VALID"
        and signature.get("wasSignedByGitHub") is True,
        f"{commit} must have a valid signature made with GitHub's signing key",
    )


def list_check_runs(api: Api, repository: str, commit: str) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    page = 1
    while True:
        response = api.get(
            f"/repos/{repository}/commits/{commit}/check-runs"
            f"?filter=latest&per_page=100&page={page}"
        )
        batch = response.get("check_runs") if isinstance(response, dict) else None
        _require(isinstance(batch, list), "the check-runs response must contain a list")
        runs.extend(run for run in batch if isinstance(run, dict))
        if len(batch) < 100:
            return runs
        page += 1


def _actions_check(runs: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    matches = [
        run
        for run in runs
        if run.get("name") == name and (run.get("app") or {}).get("id") == GITHUB_ACTIONS_APP_ID
    ]
    return max(matches, key=lambda run: run.get("id") or 0) if matches else None


def wait_for_checks(
    api: Api,
    repository: str,
    commit: str,
    names: tuple[str, ...],
    clock: Clock,
    label: str,
    *,
    timeout: float = CHECK_TIMEOUT_SECONDS,
) -> dict[str, int]:
    """Wait until each named GitHub Actions check succeeded on the exact commit."""
    deadline = clock.now() + timeout
    while True:
        runs = list_check_runs(api, repository, commit)
        evidence: dict[str, int] = {}
        pending: list[str] = []
        for name in names:
            run = _actions_check(runs, name)
            if run is None or run.get("status") != "completed":
                pending.append(name)
                continue
            _require(
                run.get("conclusion") == "success",
                f"{label}: required check {name!r} concluded {run.get('conclusion')!r} on {commit}",
            )
            evidence[name] = run.get("id")
        if not pending:
            return evidence
        _require(
            clock.now() < deadline,
            f"{label}: timed out waiting for {', '.join(pending)} on {commit}",
        )
        clock.sleep(POLL_SECONDS)


def is_final_release(release: Any, tag: str | None = None, *, prerelease: bool = False) -> bool:
    """Return whether a Release is published, immutable, and of the expected kind."""
    return (
        isinstance(release, dict)
        and (tag is None or release.get("tag_name") == tag)
        and release.get("draft") is False
        and release.get("prerelease") is prerelease
        and release.get("immutable") is True
    )


def list_releases(api: Api, repository: str) -> list[dict[str, Any]]:
    releases: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = api.get(f"/repos/{repository}/releases?per_page=100&page={page}")
        _require(isinstance(batch, list), "the Release collection must be a list")
        releases.extend(release for release in batch if isinstance(release, dict))
        if len(batch) < 100:
            return releases
        page += 1


def _matching_releases(releases: list[dict[str, Any]], tag: str) -> list[dict[str, Any]]:
    matches = [release for release in releases if release.get("tag_name") == tag]
    _require(len(matches) <= 1, f"more than one Release uses {tag}; inspect them before any retry")
    return matches


def find_release(
    api: Api, repository: str, tag: str, releases: list[dict[str, Any]] | None = None
) -> dict[str, Any] | None:
    """Select zero or one Release for the tag from the complete collection."""
    matches = _matching_releases(list_releases(api, repository) if releases is None else releases, tag)
    return matches[0] if matches else None


def previous_published_tag(
    releases: list[dict[str, Any]], version: ReleaseVersion, *, stable_only: bool
) -> str | None:
    """Return the highest published Release tag below the version.

    A candidate compares with the newest published release of either kind; a
    stable version compares with the previous stable release.
    """
    candidates = []
    for release in releases:
        if release.get("draft") is not False:
            continue
        other = parse_release_tag(release.get("tag_name"))
        if other is None or (stable_only and other.is_candidate):
            continue
        if other.is_candidate is not (release.get("prerelease") is True):
            continue
        if other.precedence < version.precedence:
            candidates.append((other.precedence, other.tag))
    return max(candidates)[1] if candidates else None


def list_release_tags(api: Api, repository: str) -> dict[str, ReleaseVersion]:
    """Return every release tag, stable or candidate, by name."""
    references = api.get(f"/repos/{repository}/git/matching-refs/tags/v")
    _require(isinstance(references, list), "the tag listing must be a list")
    tags: dict[str, ReleaseVersion] = {}
    for reference in references:
        name = str((reference or {}).get("ref", "")).removeprefix("refs/tags/")
        version = parse_release_tag(name)
        if version is not None:
            tags[name] = version
    return tags


def require_candidate_order(version: ReleaseVersion, tags: dict[str, ReleaseVersion]) -> None:
    """Require the candidate order over every existing release tag.

    The core is above every stable tag, a failed promotion's tag included. The
    candidate is either the next unused ``rc.N`` of the highest core among all
    release tags, or ``rc.1`` of that core's immediate patch, minor, or major
    successor. A failed candidate tag still uses its number.
    """
    _require(version.is_candidate, f"{version.tag} is not a release candidate")
    others = [other for name, other in tags.items() if name != version.tag]
    for other in others:
        if not other.is_candidate:
            _require(
                version.core_precedence > other.core_precedence,
                f"{version.tag} names core {version.core}, which is at or below the stable tag "
                f"{other.tag}; open a successor core",
            )
    if not others:
        return
    highest = max(others, key=lambda other: other.core_precedence).core
    if version.core == highest:
        used = max(other.candidate or 0 for other in others if other.core == highest)
        _require(
            version.candidate == used + 1,
            f"{version.tag} is not the next unused candidate of {highest}; use "
            f"v{highest}-rc.{used + 1}",
        )
        return
    _require(
        version.core in immediate_successors(highest),
        f"{version.core} is not {highest}, the highest core among the release tags, or its "
        "next patch, minor, or major version",
    )
    _require(
        version.candidate == 1,
        f"{version.tag} opens core {version.core}; its first candidate is v{version.core}-rc.1",
    )


def evidence_asset(release: dict[str, Any]) -> dict[str, Any]:
    tag = release.get("tag_name")
    prefix = f"axiom-{tag}-release-evidence-"
    matches = [
        asset
        for asset in release.get("assets") or []
        if isinstance(asset, dict)
        and str(asset.get("name", "")).startswith(prefix)
        and str(asset.get("name", "")).endswith(".json")
    ]
    _require(len(matches) == 1, f"the {tag} Release must hold exactly one release-evidence asset")
    return matches[0]


def recorded_runtime_digest(api: Api, repository: str, release: dict[str, Any], root: Path) -> str:
    """Return the runtime digest recorded for one published Release.

    The digest comes from the Release's evidence asset. Evidence that records
    no digest gets the digest the generator computes on the Release's tagged
    tree with the input policy at that commit.
    """
    tag = release["tag_name"]
    asset = evidence_asset(release)
    data = api.download(f"/repos/{repository}/releases/assets/{asset['id']}")
    _require(
        hashlib.sha256(data).hexdigest() == str(asset["name"]).removesuffix(".json").rsplit("-", 1)[-1],
        f"the {tag} evidence asset bytes do not match its name",
    )
    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ReleaseError(f"the {tag} evidence asset is not valid JSON") from error
    recorded = (document.get("runtimeContract") or {}).get("digest") if isinstance(document, dict) else None
    if recorded is not None:
        _require(
            isinstance(recorded, str) and DIGEST_PATTERN.fullmatch(recorded) is not None,
            f"the {tag} evidence asset records a malformed runtime digest",
        )
        return recorded
    commit = resolve_tag(api, repository, tag).commit
    return runtime_digest(read_release_files(root, commit), input_manifest_at(root, commit))


latest_runtime_digest = recorded_runtime_digest


def _branch_head(api: Api, repository: str, channel: Channel) -> str | None:
    reference = api.get(f"/repos/{repository}/git/ref/heads/{channel.branch}", allow_not_found=True)
    if reference is None:
        return None
    target = reference.get("object") if isinstance(reference, dict) else None
    _require(
        isinstance(reference, dict)
        and reference.get("ref") == channel.ref
        and isinstance(target, dict)
        and target.get("type") == "commit"
        and OID_PATTERN.fullmatch(str(target.get("sha"))) is not None,
        f"{channel.ref} must resolve to one commit",
    )
    return target["sha"]


def inspect_channel_branch(
    api: Api, repository: str, channel: Channel, version: ReleaseVersion
) -> str | None:
    """Return a branch head after checking its shape, or None when absent.

    The head must descend from the branch root, hold only the channel's paths
    (the root holds only ``LICENSE``), and carry an older version of the
    channel's kind than the one being released.
    """
    head = _branch_head(api, repository, channel)
    if head is None:
        return None
    comparison = api.get(f"/repos/{repository}/compare/{RELEASE_BRANCH_ROOT}...{head}")
    _require(
        isinstance(comparison, dict)
        and (comparison.get("merge_base_commit") or {}).get("sha") == RELEASE_BRANCH_ROOT
        and comparison.get("status") in {"ahead", "identical"},
        f"{channel.ref} head {head} does not descend from {RELEASE_BRANCH_ROOT}",
    )
    commit = api.get(f"/repos/{repository}/git/commits/{head}")
    tree = ((commit or {}).get("tree") or {}).get("sha") if isinstance(commit, dict) else None
    listing = api.get(f"/repos/{repository}/git/trees/{tree}")
    entries = {
        entry.get("path"): entry.get("type")
        for entry in (listing or {}).get("tree") or []
        if isinstance(entry, dict)
    }
    expected = {"LICENSE": "blob"} if head == RELEASE_BRANCH_ROOT else dict(channel.entries)
    _require(
        entries == expected,
        f"{channel.ref} head {head} must hold only {', '.join(sorted(expected))}",
    )
    if head == RELEASE_BRANCH_ROOT:
        return head
    content = api.get(f"/repos/{repository}/contents/{CODEX_MANIFEST}?ref={head}")
    try:
        manifest = json.loads(base64.b64decode(content["content"]).decode("utf-8"))
        head_version = manifest["version"]
    except (KeyError, TypeError, ValueError) as error:
        raise ReleaseError(f"cannot read the version at {channel.ref} head {head}") from error
    parsed = parse_release_version(head_version)
    _require(
        parsed is not None and parsed.is_candidate is channel.candidate,
        f"{channel.ref} head {head} has no {'candidate' if channel.candidate else 'stable'} version",
    )
    _require(
        parsed.precedence < version.precedence,
        f"{channel.ref} already holds version {head_version}; a {channel.branch} commit for "
        f"{version.text} or later exists",
    )
    return head


def inspect_release_branch(api: Api, repository: str, version: str) -> str | None:
    """Inspect the ``release`` branch for one stable version."""
    parsed = parse_release_version(version)
    _require(parsed is not None and not parsed.is_candidate, f"invalid stable version {version!r}")
    return inspect_channel_branch(api, repository, RELEASE_CHANNEL, parsed)


def remote_tree_files(api: Api, repository: str, commit: str) -> dict[str, str]:
    """Return path to blob ID for every file in a commit's tree."""
    document = api.get(f"/repos/{repository}/git/commits/{commit}")
    tree = ((document or {}).get("tree") or {}).get("sha") if isinstance(document, dict) else None
    listing = api.get(f"/repos/{repository}/git/trees/{tree}?recursive=1")
    _require(isinstance(listing, dict) and listing.get("truncated") is False, f"cannot list {commit}'s tree")
    files: dict[str, str] = {}
    for entry in listing.get("tree") or []:
        if entry.get("type") == "tree":
            continue
        _require(
            entry.get("type") == "blob" and entry.get("mode") == FILE_MODE,
            f"{entry.get('path')} at {commit} is not a regular file",
        )
        files[entry["path"]] = entry["sha"]
    return files


def write_branch_commit(
    api: Api,
    repository: str,
    channel: Channel,
    *,
    head: str | None,
    files: dict[str, bytes],
    expected_tree: str,
    tag: str,
    commit: str,
    boundary: datetime | None = None,
) -> str:
    """Fast-forward a channel branch by one GitHub-signed commit of the stamped tree."""
    if head is None:
        api.post(
            f"/repos/{repository}/git/refs",
            {"ref": channel.ref, "sha": RELEASE_BRANCH_ROOT},
        )
        head = RELEASE_BRANCH_ROOT
    current = remote_tree_files(api, repository, head)
    additions = [
        {"path": path, "contents": base64.b64encode(data).decode("ascii")}
        for path, data in sorted(files.items())
        if current.get(path) != blob_sha(data)
    ]
    deletions = [{"path": path} for path in sorted(current) if path not in files]
    data = api.graphql(
        CREATE_COMMIT_MUTATION,
        {
            "input": {
                "branch": {"repositoryNameWithOwner": repository, "branchName": channel.branch},
                "expectedHeadOid": head,
                "message": branch_commit_message(channel, tag, commit, boundary),
                "fileChanges": {"additions": additions, "deletions": deletions},
            }
        },
    )
    created = ((((data or {}).get("createCommitOnBranch") or {}).get("commit")) or {}).get("oid")
    _require(
        isinstance(created, str) and OID_PATTERN.fullmatch(created) is not None,
        f"no {channel.branch} commit",
    )
    document = api.get(f"/repos/{repository}/git/commits/{created}")
    _require(
        isinstance(document, dict)
        and (document.get("tree") or {}).get("sha") == expected_tree
        and [parent.get("sha") for parent in document.get("parents") or []] == [head],
        f"{channel.branch} commit {created} does not hold exactly the stamped tree "
        f"{expected_tree} on {head}",
    )
    require_github_signature(api, repository, created)
    reference = api.get(f"/repos/{repository}/git/ref/heads/{channel.branch}")
    _require(
        ((reference or {}).get("object") or {}).get("sha") == created,
        f"{channel.ref} does not hold {created}",
    )
    return created


# --- The release subject ----------------------------------------------------


@dataclass(frozen=True)
class ReleaseBuild:
    """Everything derived from one tag before its branch moves."""

    tag: str
    version: ReleaseVersion
    channel: Channel
    target: TagTarget
    tree: str
    files: dict[str, bytes]
    branch_tree: str
    zip_bytes: bytes
    runtime_digest: str
    previous_tag: str | None
    notes: str

    def subject(
        self, branch_commit: str, bootstrap: bool, promotion: dict[str, Any] | None
    ) -> dict[str, Any]:
        return {
            "bootstrap": bootstrap,
            "version": self.version.text,
            "tag": self.tag,
            "tagObject": {"type": self.target.object_type, "sha": self.target.object_sha},
            "commit": self.target.commit,
            "tree": self.tree,
            "branch": self.channel.branch,
            "branchCommit": branch_commit,
            "branchTree": self.branch_tree,
            "zip": {
                "name": zip_name(self.version.text),
                "sha256": hashlib.sha256(self.zip_bytes).hexdigest(),
                "size": len(self.zip_bytes),
            },
            "runtimeDigest": self.runtime_digest,
            "previousTag": self.previous_tag,
            "notesSha256": hashlib.sha256(self.notes.encode("utf-8")).hexdigest(),
            "promotion": promotion,
        }


def require_runtime_change(digest: str, recorded: str, *, tag: str, recorded_tag: str) -> None:
    """Require a candidate's runtime digest to differ from the newest published release's."""
    _require(
        digest != recorded,
        f"{tag} changes no installed file: its runtime digest equals {recorded_tag}'s "
        f"({recorded}); a repository-only change publishes no release",
    )


def is_bootstrap(head: str | None) -> bool:
    """Return whether a channel branch holds no release commit yet."""
    return head is None or head == RELEASE_BRANCH_ROOT


def candidate_sections(
    api: Api,
    repository: str,
    tags: dict[str, ReleaseVersion],
    previous_tag: str | None,
    promoted: ReleaseVersion,
) -> list[tuple[str, str]]:
    """Return each candidate tag and message that a promotion's notes include.

    Every candidate tag, published or not, whose core lies above the previous
    stable version and at or below the promoted core, up to the promoted
    candidate itself, in version order.
    """
    lower = parse_release_tag(previous_tag).core_precedence if previous_tag is not None else None
    included = sorted(
        (
            version
            for version in tags.values()
            if version.is_candidate
            and (lower is None or version.core_precedence > lower)
            and version.precedence <= promoted.precedence
        ),
        key=lambda version: version.precedence,
    )
    return [
        (version.tag, resolve_tag(api, repository, version.tag, verify=False).message)
        for version in included
    ]


def build_release(
    root: Path,
    api: Api,
    repository: str,
    tag: str,
    *,
    target: TagTarget | None = None,
    promoted: ReleaseVersion | None = None,
    releases: list[dict[str, Any]] | None = None,
    tags: dict[str, ReleaseVersion] | None = None,
) -> ReleaseBuild:
    """Derive the stamped tree, zip, digest, and notes of one tag.

    A candidate's notes are its tag notes; a promoted stable version's notes
    are the notes of its candidates, so ``promoted`` names its candidate.
    """
    validate_repository(repository)
    version = parse_tag(tag)
    target = target if target is not None else resolve_tag(api, repository, tag)
    tree = git(root, "rev-parse", f"{target.commit}^{{tree}}").decode("ascii").strip()
    files = channel_files(root, target.commit, version)
    releases = list_releases(api, repository) if releases is None else releases
    if version.is_candidate:
        previous = previous_published_tag(releases, version, stable_only=False)
        notes = release_notes(target.message, tag, previous)
    else:
        _require(
            promoted is not None and promoted.is_candidate and promoted.core == version.core,
            f"{tag} is promoted only from a candidate of its core",
        )
        previous = previous_published_tag(releases, version, stable_only=True)
        sections = candidate_sections(
            api, repository, list_release_tags(api, repository) if tags is None else tags,
            previous, promoted,
        )
        notes = stable_notes(sections, tag, previous)
    return ReleaseBuild(
        tag=tag,
        version=version,
        channel=channel_for(version),
        target=target,
        tree=tree,
        files=files,
        branch_tree=tree_sha(files),
        zip_bytes=build_plugin_zip(files),
        runtime_digest=runtime_digest(files, input_manifest_at(root, target.commit)),
        previous_tag=previous,
        notes=notes,
    )


def canonical_json(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")


# --- Checks on the stamped tree ----------------------------------------------


def check_stamped_tree(root: Path, commit: str, version: str) -> None:
    """Run the repository checks on the tagged tree with both manifests stamped."""
    with tempfile.TemporaryDirectory(prefix="axiom-release-check-") as directory:
        tree = Path(directory) / "tree"
        git(root, "worktree", "add", "--detach", str(tree), commit)
        try:
            for manifest in MANIFEST_FILES:
                path = tree / manifest
                path.write_bytes(stamp_manifest(path.read_bytes(), version, manifest))
            result = subprocess.run(
                [sys.executable, "-B", ".ci/check.py", "--release-version", version],
                cwd=tree,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                output = (result.stderr + result.stdout).strip()[-CHECK_OUTPUT_LIMIT:]
                raise ReleaseError(
                    f"the stamped v{version} tree fails `python3 -B .ci/check.py "
                    f"--release-version {version}`:\n{output}"
                )
        finally:
            git(root, "worktree", "remove", "--force", str(tree))


# --- Draft, publisher, observation -------------------------------------------


def dispatch_and_wait(
    api: Api,
    repository: str,
    workflow: str,
    ref: str,
    inputs: dict[str, str],
    expected_commit: str,
    clock: Clock,
    label: str,
) -> dict[str, Any]:
    """Dispatch one workflow run, identify exactly that run, and require success."""
    runs_path = (
        f"/repos/{repository}/actions/workflows/{workflow}/runs"
        f"?event=workflow_dispatch&head_sha={expected_commit}&per_page=100"
    )

    def current_runs() -> list[dict[str, Any]]:
        response = api.get(runs_path)
        runs = response.get("workflow_runs") if isinstance(response, dict) else None
        _require(isinstance(runs, list), f"{label}: the workflow-runs response must contain a list")
        return [run for run in runs if isinstance(run, dict)]

    before = {run.get("id") for run in current_runs()}
    api.post(
        f"/repos/{repository}/actions/workflows/{workflow}/dispatches",
        {"ref": ref, "inputs": inputs},
    )
    deadline = clock.now() + RUN_DISCOVERY_SECONDS
    while True:
        clock.sleep(POLL_SECONDS)
        new_runs = [run for run in current_runs() if run.get("id") not in before]
        _require(
            len(new_runs) <= 1,
            f"{label}: more than one new {workflow} run appeared; inspect them before any retry",
        )
        if new_runs:
            run = new_runs[0]
            break
        _require(clock.now() < deadline, f"{label}: no dispatched {workflow} run appeared")
    run_id = run.get("id")
    _require(type(run_id) is int and run_id > 0, f"{label}: the dispatched run has no ID")
    deadline = clock.now() + RUN_TIMEOUT_SECONDS
    while run.get("status") != "completed":
        _require(clock.now() < deadline, f"{label}: run {run_id} did not complete in time")
        clock.sleep(POLL_SECONDS)
        run = api.get(f"/repos/{repository}/actions/runs/{run_id}")
        _require(isinstance(run, dict), f"{label}: run {run_id} could not be read")
    _require(
        run.get("conclusion") == "success",
        f"{label}: run {run_id} concluded {run.get('conclusion')!r}; inspect it and the "
        f"release state ({run.get('html_url')})",
    )
    return run


def _upload_asset(
    api: Api, repository: str, release_id: int, name: str, data: bytes, content_type: str
) -> None:
    uploaded = api.upload(
        f"https://uploads.github.com/repos/{repository}/releases/{release_id}/assets?name={_quoted(name)}",
        data,
        content_type,
    )
    _require(
        isinstance(uploaded, dict) and uploaded.get("name") == name and uploaded.get("size") == len(data),
        f"the uploaded asset does not match {name}",
    )


def stage_draft(
    api: Api,
    repository: str,
    *,
    tag: str,
    commit: str,
    body: str,
    prerelease: bool,
    assets: tuple[tuple[str, bytes, str], ...],
) -> dict[str, Any]:
    """Create the one exact Draft the immutable publisher requires."""
    release = api.post(
        f"/repos/{repository}/releases",
        {
            "tag_name": tag,
            "target_commitish": commit,
            "name": tag,
            "body": body,
            "draft": True,
            "prerelease": prerelease,
        },
    )
    release_id = release.get("id") if isinstance(release, dict) else None
    _require(type(release_id) is int and release_id > 0, "Draft creation returned no Release")
    _require(
        release.get("draft") is True
        and release.get("prerelease") is prerelease
        and release.get("tag_name") == tag
        and release.get("name") == tag
        and release.get("body") == body,
        f"Release {release_id} is not the exact Draft for {tag}",
    )
    for name, data, content_type in assets:
        _upload_asset(api, repository, release_id, name, data, content_type)
    staged = api.get(f"/repos/{repository}/releases/{release_id}")
    _require(
        isinstance(staged, dict)
        and staged.get("draft") is True
        and sorted((asset.get("name"), asset.get("size")) for asset in staged.get("assets") or [])
        == sorted((name, len(data)) for name, data, _ in assets),
        f"Draft {release_id} does not hold exactly the release assets",
    )
    return staged


def _latest_release_id(api: Api, repository: str) -> int | None:
    latest = api.get(f"/repos/{repository}/releases/latest", allow_not_found=True)
    if latest is None:
        return None
    _require(
        is_final_release(latest) and parse_release_tag(latest.get("tag_name")) is not None
        and not parse_release_tag(latest.get("tag_name")).is_candidate,
        f"GitHub Latest {latest.get('tag_name') if isinstance(latest, dict) else None} must be "
        "one final, immutable stable release",
    )
    return latest["id"]


def _publish_and_observe(
    api: Api,
    repository: str,
    build: ReleaseBuild,
    subject: dict[str, Any],
    clock: Clock,
) -> dict[str, Any]:
    """Stage the Draft, run the publisher, and dispatch both observations."""
    tag = build.tag
    commit = build.target.commit
    release = stage_draft(
        api,
        repository,
        tag=tag,
        commit=commit,
        body=build.notes,
        prerelease=build.version.is_candidate,
        assets=((subject["zip"]["name"], build.zip_bytes, "application/zip"),),
    )
    dispatch_and_wait(
        api, repository, PUBLISHER_WORKFLOW, tag, {"tag": tag}, commit, clock, "immutable publisher"
    )
    release = api.get(f"/repos/{repository}/releases/{release['id']}")
    _require(
        is_final_release(release, tag, prerelease=build.version.is_candidate),
        f"the {tag} Release is not final, immutable, and of its kind",
    )
    # The branches hold no workflow files, so both observations run on the
    # tag and attach to the tagged commit. Dispatch both for this release;
    # a succeeded check on that commit may belong to another tag or attempt.
    for phase, check in (
        ("release-branch", RELEASE_BRANCH_CHECK),
        ("published-release", PUBLISHED_RELEASE_CHECK),
    ):
        dispatch_and_wait(
            api, repository, SIGNATURE_GUARD_WORKFLOW, tag, {"phase": phase}, commit, clock, check
        )
    return release


def _summary(build: ReleaseBuild, release: dict[str, Any], subject: dict[str, Any]) -> str:
    rows = [
        f"| Release | [{release['id']}]({release.get('html_url', '')}) |",
        f"| Tagged commit | `{build.target.commit}` |",
        f"| `{build.channel.branch}` commit | `{subject['branchCommit']}` |",
        f"| Installed tree | `{build.branch_tree}` |",
        f"| Plugin zip sha256 | `{subject['zip']['sha256']}` |",
        f"| Runtime digest | `{build.runtime_digest}` |",
        f"| Prerelease | `{str(build.version.is_candidate).lower()}` |",
        f"| GitHub Latest | `{str(not build.version.is_candidate).lower()}` |",
    ]
    promotion = subject.get("promotion")
    if promotion is not None:
        rows.extend(
            (
                f"| Boundary | `{promotion['boundary']}` |",
                f"| Promoted candidate | `{promotion['candidateTag']}` (Release {promotion['candidateRelease']}) |",
            )
        )
    return f"## Published {build.tag}\n\n| Field | Value |\n| --- | --- |\n" + "\n".join(rows) + "\n"


# --- The candidate run --------------------------------------------------------


STABLE_TAG_REFUSAL = (
    "{tag} is a stable tag. Stable tags come only from the promotion, so the "
    "Release workflow refuses a stable tag pushed by hand before any write. The tag "
    "stays: a later promotion adopts it only when it points at the last candidate "
    "of its core and no Release or Draft uses it; otherwise that core is never "
    "promoted, and work continues on a successor core."
)


def run_release(
    *,
    root: Path,
    api: Api,
    repository: str,
    tag: str,
    reporter: Reporter,
    clock: Clock,
    check_tree: Callable[[Path, str, str], None] = check_stamped_tree,
) -> dict[str, Any]:
    """Gate a pushed candidate tag, then write ``preview``, the Draft, and the prerelease."""
    validate_repository(repository)
    version = parse_tag(tag)
    _require(version.is_candidate, STABLE_TAG_REFUSAL.format(tag=tag))
    releases = list_releases(api, repository)
    build = build_release(root, api, repository, tag, releases=releases)
    commit = build.target.commit

    require_on_main_history(api, repository, commit)
    require_github_signature(api, repository, commit)
    wait_for_checks(api, repository, commit, REQUIRED_CHECKS, clock, "tagged commit")
    wait_for_checks(api, repository, commit, (CREATED_TAG_CHECK,), clock, "created tag")
    require_candidate_order(version, list_release_tags(api, repository))
    head = inspect_channel_branch(api, repository, PREVIEW_CHANNEL, version)
    latest_id = _latest_release_id(api, repository)
    if build.previous_tag is not None:
        previous = find_release(api, repository, build.previous_tag, releases)
        require_runtime_change(
            build.runtime_digest,
            recorded_runtime_digest(api, repository, previous, root),
            tag=tag,
            recorded_tag=build.previous_tag,
        )
    _require(find_release(api, repository, tag) is None, f"a Release already uses {tag}")
    check_tree(root, commit, version.text)

    branch_commit = write_branch_commit(
        api,
        repository,
        PREVIEW_CHANNEL,
        head=head,
        files=build.files,
        expected_tree=build.branch_tree,
        tag=tag,
        commit=commit,
    )
    subject = build.subject(branch_commit, is_bootstrap(head), None)
    release = _publish_and_observe(api, repository, build, subject, clock)
    _require(
        _latest_release_id(api, repository) == latest_id,
        f"publishing the {tag} prerelease changed GitHub Latest",
    )
    reporter.summary(_summary(build, release, subject))
    return subject


# --- The stable promotion ---------------------------------------------------------


def declared_promotion_rule(source: bytes, label: str) -> str | None:
    """Return the string a release module assigns to ``PROMOTION_RULE``, or None.

    The module is parsed, never executed. The declaration is one assignment
    of one string to that name alone, at module level; a module that binds
    the name in any other way, or more than once, is refused. None means the
    module never binds the name, so it carries no declaration.
    """
    try:
        module = ast.parse(source)
    except (SyntaxError, ValueError) as error:
        raise ReleaseError(f"{label} cannot be parsed for its promotion rule: {error}") from error
    bound = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.Name)
        and node.id == "PROMOTION_RULE"
        and isinstance(node.ctx, ast.Store)
    ]
    if not bound:
        return None
    declared = [
        node.value
        for node in module.body
        if (isinstance(node, ast.Assign) and node.targets == bound)
        or (isinstance(node, ast.AnnAssign) and [node.target] == bound)
    ]
    _require(
        len(declared) == 1
        and isinstance(declared[0], ast.Constant)
        and isinstance(declared[0].value, str),
        f"{label} must assign PROMOTION_RULE one string, exactly once, at module level",
    )
    return declared[0].value


def promotion_rule_at(root: Path, commit: str) -> str | None:
    """Return the promotion rule that the release module at a commit declares.

    A stable version is published by the publisher at its own tagged commit,
    so a promotion must satisfy the rule that commit's tree carries. The tree
    declares it as ``PROMOTION_RULE`` in its release module. None means a
    module from before the declaration, whose publisher verifies the weekly
    rule; a declared rule is never read as that one.
    """
    locations = (RELEASE_MODULE_RELATIVE, *RELEASE_MODULE_EARLIER)
    held = git(root, "ls-tree", "-z", "--name-only", commit, "--", *locations)
    present = set(held.decode("utf-8").split("\0"))
    relative = next((location for location in locations if location in present), None)
    _require(
        relative is not None,
        f"{commit} holds no release module, so the rule its publisher verifies is unknown",
    )
    return declared_promotion_rule(
        git(root, "show", f"{commit}:{relative}"), f"{relative} at {commit}"
    )


@dataclass(frozen=True)
class PromotionSelection:
    """The qualifying cores, lowest first, and why the other cores wait.

    Each qualifying entry is a core's last candidate and its published
    prerelease.
    """

    qualified: tuple[tuple[ReleaseVersion, dict[str, Any]], ...]
    waiting: tuple[str, ...]


def select_promotion(
    tags: dict[str, ReleaseVersion],
    releases: list[dict[str, Any]],
    latest_core: tuple[Any, ...] | None,
    boundary: datetime,
) -> PromotionSelection:
    """Select every qualifying core at a boundary, from the lowest to the highest.

    A core qualifies when it is above GitHub Latest's version, its last
    candidate tag has a published prerelease, and that prerelease was
    published at or before the boundary minus the quiet period.
    """
    cutoff = boundary - PROMOTION_QUIET_PERIOD
    last: dict[str, ReleaseVersion] = {}
    for version in tags.values():
        if version.is_candidate and (
            version.core not in last or version.precedence > last[version.core].precedence
        ):
            last[version.core] = version
    qualified: list[tuple[ReleaseVersion, dict[str, Any]]] = []
    waiting: list[str] = []
    for core, candidate in sorted(last.items(), key=lambda item: item[1].core_precedence):
        if latest_core is not None and candidate.core_precedence <= latest_core:
            continue
        matches = _matching_releases(releases, candidate.tag)
        if not matches or not is_final_release(matches[0], candidate.tag, prerelease=True):
            waiting.append(f"{core}: its last candidate {candidate.tag} has no published prerelease")
            continue
        moment = published_at(matches[0])
        if moment > cutoff:
            waiting.append(
                f"{core}: its last candidate {candidate.tag} was published at "
                f"{format_boundary(moment)}, after {format_boundary(cutoff)}"
            )
            continue
        qualified.append((candidate, matches[0]))
    return PromotionSelection(tuple(qualified), tuple(waiting))


class PassedOver(ReleaseError):
    """A core that no run can promote.

    The run reports it, promotes the cores above it, and fails at its end.
    """


@dataclass
class _PromotionRun:
    """What one promotion run did, for its closing job summary."""

    boundary: datetime
    completed: list[dict[str, Any]] = field(default_factory=list)
    set_aside: list[str] = field(default_factory=list)
    passed_over: list[str] = field(default_factory=list)
    waiting: tuple[str, ...] = ()
    current: str | None = None
    not_reached: tuple[str, ...] = ()
    stopped: str | None = None


def _promotion_report(reporter: Reporter, run: _PromotionRun) -> None:
    """Close a run's job summary with what the run knows.

    A promotion is completed when its publication and both observations
    succeeded. A failure names the core the run stopped at: that core's stable
    tag, ``release`` commit, Draft, or Release may exist and is read from
    GitHub, not from this summary.
    """
    completed = [subject["tag"] for subject in run.completed]
    lines = [
        "## Stable promotion\n" if completed else "## No stable promotion\n",
        f"Boundary: `{format_boundary(run.boundary)}`\n",
    ]
    if completed:
        lines.append(
            "Promotions completed, in order: " + ", ".join(f"`{tag}`" for tag in completed) + "\n"
        )
    if run.stopped is not None:
        where = f" at core {run.current}" if run.current is not None else ""
        lines.append(f"The run stopped on a failure{where}: {run.stopped}\n")
    elif run.passed_over:
        lines.append("The run fails: it passed over a core that no run can promote.\n")
    elif not completed and not run.set_aside:
        lines.append("No core qualifies at this boundary.\n")
    for title, items in (
        ("Qualifying cores this run published nothing for:", run.set_aside),
        ("Qualifying cores this run did not reach:", run.not_reached),
        ("Cores still waiting:", run.waiting),
    ):
        if items:
            lines.append(f"{title}\n")
            lines.extend(f"- {line}" for line in items)
            lines.append("")
    reporter.summary("\n".join(lines) + "\n")


def _promotion_branch(
    api: Api, repository: str, stable: ReleaseVersion, build: ReleaseBuild
) -> tuple[str | None, bool]:
    """Return the ``release`` head and whether it already holds this tag's tree.

    A resumed promotion accepts a head that is a GitHub-signed commit holding
    exactly this tag's stamped tree; otherwise the head must pass the shape
    check with an older version.
    """
    head = _branch_head(api, repository, RELEASE_CHANNEL)
    if head is not None and head != RELEASE_BRANCH_ROOT:
        document = api.get(f"/repos/{repository}/git/commits/{head}")
        if isinstance(document, dict) and (document.get("tree") or {}).get("sha") == build.branch_tree:
            require_github_signature(api, repository, head)
            return head, True
    return inspect_channel_branch(api, repository, RELEASE_CHANNEL, stable), False


def _promote_core(
    *,
    root: Path,
    api: Api,
    repository: str,
    reporter: Reporter,
    clock: Clock,
    check_tree: Callable[[Path, str, str], None],
    candidate: ReleaseVersion,
    candidate_release: dict[str, Any],
    candidate_target: TagTarget,
    boundary: datetime,
    latest: dict[str, Any] | None,
    releases: list[dict[str, Any]],
    tags: dict[str, ReleaseVersion],
) -> dict[str, Any] | str:
    """Promote one qualifying core at its boundary.

    Return the published subject, or the reason this run publishes nothing
    for the core. ``PassedOver`` names a core that no run can promote; any
    other failure stops the run.
    """
    stable = parse_tag(f"v{candidate.core}")
    stable_tag = stable.tag
    commit = candidate_target.commit

    existing = api.get(f"/repos/{repository}/git/ref/tags/{_quoted(stable_tag)}", allow_not_found=True)
    if existing is not None:
        target = resolve_tag(api, repository, stable_tag)
        if target.commit != commit:
            raise PassedOver(
                f"{stable_tag} exists and points at {target.commit}, not at {candidate.tag}'s "
                f"commit {commit}; a tag is never moved or deleted"
            )
    else:
        target = TagTarget("commit", commit, commit, candidate_target.message)
    found = find_release(api, repository, stable_tag, releases)
    if found is not None:
        _require(
            found.get("draft") is not True,
            f"a Draft uses {stable_tag}; recover it by dispatching Publish immutable release on "
            f"{stable_tag}",
        )
        raise PassedOver(f"a Release already uses {stable_tag}; a Release is never replaced")
    build = build_release(
        root, api, repository, stable_tag,
        target=target, promoted=candidate, releases=releases, tags=tags,
    )
    if latest is not None:
        recorded = recorded_runtime_digest(api, repository, latest, root)
        if build.runtime_digest == recorded:
            return (
                f"its last candidate {candidate.tag} carries the runtime digest of GitHub "
                f"Latest {latest['tag_name']} ({recorded}), so nothing is published"
            )

    require_on_main_history(api, repository, commit)
    require_github_signature(api, repository, commit)
    wait_for_checks(api, repository, commit, REQUIRED_CHECKS, clock, "candidate commit")
    head, written = _promotion_branch(api, repository, stable, build)
    _require(
        find_release(api, repository, stable_tag) is None, f"a Release already uses {stable_tag}"
    )
    check_tree(root, commit, stable.text)
    # A candidate tag pushed since the selection restarts its core's quiet period, and a
    # stable tag on the earlier candidate could never be taken back: read the tags again.
    newer = sorted(
        version.tag
        for version in list_release_tags(api, repository).values()
        if version.is_candidate
        and version.core == candidate.core
        and version.precedence > candidate.precedence
    )
    if newer:
        return (
            f"{', '.join(newer)} was tagged after this run selected {candidate.tag}, so the "
            "core is no longer quiet and nothing is published"
        )

    # The first write: every gate that does not need the stable tag has passed.
    if existing is None:
        api.post(f"/repos/{repository}/git/refs", {"ref": f"refs/tags/{stable_tag}", "sha": commit})
        created = resolve_tag(api, repository, stable_tag)
        _require(created.commit == commit, f"{stable_tag} does not point at {commit}")
    dispatch_and_wait(
        api, repository, SIGNATURE_GUARD_WORKFLOW, stable_tag, {"phase": "created-tag"},
        commit, clock, CREATED_TAG_CHECK,
    )
    if written:
        branch_commit = head
        document = api.get(f"/repos/{repository}/git/commits/{head}")
        recorded_boundary = boundary_from_message(str((document or {}).get("message", "")))
    else:
        branch_commit = write_branch_commit(
            api,
            repository,
            RELEASE_CHANNEL,
            head=head,
            files=build.files,
            expected_tree=build.branch_tree,
            tag=stable_tag,
            commit=commit,
            boundary=boundary,
        )
        recorded_boundary = boundary
    parents = [
        parent.get("sha")
        for parent in (api.get(f"/repos/{repository}/git/commits/{branch_commit}") or {}).get("parents") or []
    ]
    promotion = {
        "boundary": format_boundary(recorded_boundary),
        "candidateTag": candidate.tag,
        "candidateRelease": candidate_release["id"],
    }
    subject = build.subject(branch_commit, parents == [RELEASE_BRANCH_ROOT], promotion)
    release = _publish_and_observe(api, repository, build, subject, clock)
    _require(
        _latest_release_id(api, repository) == release.get("id"),
        f"GitHub Latest does not identify the {stable_tag} Release",
    )
    reporter.summary(_summary(build, release, subject))
    return subject


def run_promotion(
    *,
    root: Path,
    api: Api,
    repository: str,
    reporter: Reporter,
    clock: Clock,
    check_tree: Callable[[Path, str, str], None] = check_stamped_tree,
) -> list[dict[str, Any]]:
    """Promote every qualifying core, lowest first, and return the published subjects.

    The state is read again before each core, so each promotion sees the
    Latest Release that the one before it published. A core this run publishes
    nothing for is set aside with its reason, and the run goes on to the next.
    A failure stops the run, so no core is promoted past a lower core that a
    later run can still publish. A run that passed over a core no run can
    promote fails after it has promoted the cores above that one. The job
    summary is closed whenever the run ends, failed or not.

    Before the first write for a core, the tags are read once more: after a
    newer candidate tag of that core, pushed since the selection, the run
    publishes nothing for the core and goes on.

    A candidate is promoted under the rule its commit carries. A commit whose
    release module declares no rule is under the weekly rule: the boundary is
    the most recent Monday 00:00 UTC, and the candidate is promoted only when
    its core is the highest qualifying core at that boundary, which is what
    the publisher at its commit verifies.
    """
    validate_repository(repository)
    now = clock.utc_now()
    run = _PromotionRun(promotion_boundary(now))
    visited: set[str] = set()
    try:
        while True:
            run.current, run.not_reached = None, ()
            latest = api.get(f"/repos/{repository}/releases/latest", allow_not_found=True)
            latest_core = None
            if latest is not None:
                _latest_release_id(api, repository)
                latest_core = parse_release_tag(latest["tag_name"]).core_precedence
            releases = list_releases(api, repository)
            tags = list_release_tags(api, repository)
            selection = select_promotion(tags, releases, latest_core, run.boundary)
            run.waiting = selection.waiting
            pending = [item for item in selection.qualified if item[0].core not in visited]
            if not pending:
                break
            candidate, candidate_release = pending[0]
            core = candidate.core
            visited.add(core)
            run.current = core
            run.not_reached = tuple(item[0].core for item in pending[1:])
            candidate_target = resolve_tag(api, repository, candidate.tag)
            rule = promotion_rule_at(root, candidate_target.commit)
            core_boundary = run.boundary
            if rule is None:
                core_boundary = weekly_boundary(now)
                weekly = select_promotion(tags, releases, latest_core, core_boundary).qualified
                if not weekly or weekly[-1][0].core != core:
                    run.set_aside.append(
                        f"{core}: the commit of its last candidate {candidate.tag} carries the "
                        "weekly rule, which promotes only the highest qualifying core; at the "
                        f"weekly boundary {format_boundary(core_boundary)} "
                        + (f"that is {weekly[-1][0].core}" if weekly else "no core qualifies yet")
                    )
                    continue
            else:
                # A rule this promotion cannot read or does not apply stops the run and is
                # not passed over: a later change to the promotion can still promote that
                # candidate, while promoting a higher core first would give it up for good.
                _require(
                    rule == PROMOTION_RULE,
                    f"the commit of {candidate.tag}, {candidate_target.commit}, declares the "
                    f"promotion rule {rule!r}, which this promotion does not apply",
                )
            try:
                outcome = _promote_core(
                    root=root,
                    api=api,
                    repository=repository,
                    reporter=reporter,
                    clock=clock,
                    check_tree=check_tree,
                    candidate=candidate,
                    candidate_release=candidate_release,
                    candidate_target=candidate_target,
                    boundary=core_boundary,
                    latest=latest,
                    releases=releases,
                    tags=tags,
                )
            except PassedOver as error:
                run.passed_over.append(f"{core}: {error}")
                run.set_aside.append(f"{core}: {error}; this core is never promoted")
                continue
            if isinstance(outcome, str):
                run.set_aside.append(f"{core}: {outcome}")
                continue
            run.completed.append(outcome)
    except Exception as error:
        run.stopped = str(error) or type(error).__name__
        try:
            _promotion_report(reporter, run)
        except OSError as unwritten:
            # The summary reports the failure; it must not take its place.
            print(f"release: the job summary could not be closed: {unwritten}", file=sys.stderr)
        raise
    _promotion_report(reporter, run)
    _require(
        not run.passed_over,
        "the promotion passed over cores that no run can promote: " + "; ".join(run.passed_over),
    )
    return run.completed


# --- The publisher's independent subject -----------------------------------------


def subject_for_publisher(
    root: Path,
    api: Api,
    repository: str,
    tag: str,
    output: Path,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Independently derive the subject the publisher verifies a Draft against.

    The tag's branch head must be the GitHub-signed commit whose tree is the
    stamped tree this tag derives. For a stable tag, that ``release`` commit's
    message records the promotion boundary, which must be 00:00 UTC of a day
    not after now. The qualifying cores are derived again at that boundary
    with the previous stable version as the floor: this tag's core must be
    among them, and the tag must point at the commit of that core's last
    candidate.
    """
    validate_repository(repository)
    version = parse_tag(tag)
    channel = channel_for(version)
    releases = list_releases(api, repository)
    head = _branch_head(api, repository, channel)
    _require(head is not None, f"{channel.ref} does not exist")
    document = api.get(f"/repos/{repository}/git/commits/{head}")
    _require(isinstance(document, dict), f"cannot read {channel.ref} head {head}")
    promotion = None
    if version.is_candidate:
        build = build_release(root, api, repository, tag, releases=releases)
    else:
        boundary = boundary_from_message(str(document.get("message", "")))
        now = (clock or Clock()).utc_now()
        _require(boundary <= now, f"the promotion boundary {format_boundary(boundary)} is after now")
        tags = list_release_tags(api, repository)
        # Re-derive the promotion with the promotion's own selection at the
        # recorded boundary. The floor is the previous stable version below
        # this tag, not GitHub Latest: in final-only readback, Latest is this
        # very Release.
        previous = previous_published_tag(releases, version, stable_only=True)
        floor = parse_release_tag(previous).core_precedence if previous is not None else None
        selection = select_promotion(tags, releases, floor, boundary)
        chosen = [item for item in selection.qualified if item[0].core == version.core]
        reason = next(
            (line for line in selection.waiting if line.startswith(f"{version.core}: ")),
            f"{version.core}: it has no candidate above the previous stable version",
        )
        _require(
            len(chosen) == 1,
            f"at the recorded boundary {format_boundary(boundary)}, the core of {tag} does not "
            f"qualify for promotion ({reason})",
        )
        candidate, candidate_release = chosen[0]
        target = resolve_tag(api, repository, tag)
        _require(
            resolve_tag(api, repository, candidate.tag).commit == target.commit,
            f"{tag} does not point at the commit of its promoted candidate {candidate.tag}",
        )
        build = build_release(
            root, api, repository, tag,
            target=target, promoted=candidate, releases=releases, tags=tags,
        )
        promotion = {
            "boundary": format_boundary(boundary),
            "candidateTag": candidate.tag,
            "candidateRelease": candidate_release["id"],
        }
    _require(
        (document.get("tree") or {}).get("sha") == build.branch_tree,
        f"{channel.ref} head {head} does not hold the stamped {tag} tree {build.branch_tree}",
    )
    require_github_signature(api, repository, head)
    parents = [parent.get("sha") for parent in document.get("parents") or []]
    subject = build.subject(head, parents == [RELEASE_BRANCH_ROOT], promotion)
    output.mkdir(parents=True, exist_ok=True)
    (output / "subject.json").write_bytes(canonical_json(subject))
    (output / subject["zip"]["name"]).write_bytes(build.zip_bytes)
    return subject


# --- Workflow contracts -------------------------------------------------------


def _plain(value: Any) -> Any:
    if isinstance(value, CanonicalYamlScalar):
        return value.value
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


CHECKOUT_ACTION = "actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803"
SETUP_PYTHON_ACTION = "actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1"
SETUP_NODE_ACTION = "actions/setup-node@249970729cb0ef3589644e2896645e5dc5ba9c38"
# The Release workflow and the promotion share one group, so every write to
# release, preview, and a release tag is serialized; ``queue: max`` keeps each
# pending run instead of replacing it with a newer one.
RELEASE_CONCURRENCY = {"group": "release", "queue": "max", "cancel-in-progress": "false"}
RELEASE_JOB_PERMISSIONS = {"actions": "write", "checks": "read", "contents": "write"}


def _setup_steps(checkout_name: str) -> list[dict[str, Any]]:
    return [
        {
            "name": checkout_name,
            "uses": CHECKOUT_ACTION,
            "with": {
                "ref": "${{ github.sha }}",
                "persist-credentials": "false",
                "fetch-depth": "0",
            },
        },
        {
            "name": "Set up Python",
            "uses": SETUP_PYTHON_ACTION,
            "with": {"python-version": "3.14.7"},
        },
        # The repository checks on the stamped tree execute the
        # JavaScript release guard with Node.js.
        {
            "name": "Set up Node.js",
            "uses": SETUP_NODE_ACTION,
            "with": {"node-version": "24.19.0", "package-manager-cache": "false"},
        },
    ]


EXPECTED_WORKFLOW = {
    "name": "Release",
    "on": {"push": {"tags": ["v*"]}},
    "permissions": {"contents": "read"},
    "concurrency": RELEASE_CONCURRENCY,
    "jobs": {
        "release": {
            "name": "Release",
            "runs-on": "ubuntu-24.04",
            "timeout-minutes": "120",
            "permissions": RELEASE_JOB_PERMISSIONS,
            "steps": [
                *_setup_steps("Check out the tagged commit"),
                {
                    "name": "Gate, build, and publish the release",
                    "env": {
                        "GITHUB_TOKEN": "${{ github.token }}",
                        "RELEASE_TAG": "${{ github.ref_name }}",
                    },
                    "run": ">-",
                },
            ],
        },
    },
}
REQUIRED_COMMAND_ANCHOR = (
    "python3 -B .ci/scripts/release.py run\n"
    '          --repository "$GITHUB_REPOSITORY"\n'
    '          --tag "$RELEASE_TAG"\n'
)
FORBIDDEN_WORKFLOW_TEXT = (
    "pull_request",
    "workflow_run",
    "workflow_dispatch",
    "schedule:",
    "secrets.",
    "git push",
    "--force",
    "persist-credentials: true",
    "environment:",
)
EXPECTED_PROMOTION_WORKFLOW = {
    "name": "Promote stable release",
    "on": {
        "schedule": [{"cron": "0 0 * * *", "timezone": "UTC"}],
        "workflow_dispatch": "",
    },
    "permissions": {"contents": "read"},
    "concurrency": RELEASE_CONCURRENCY,
    "jobs": {
        "promote": {
            "name": "Promote stable release",
            "if": "github.ref == 'refs/heads/main'",
            "runs-on": "ubuntu-24.04",
            "timeout-minutes": "120",
            "permissions": RELEASE_JOB_PERMISSIONS,
            "steps": [
                *_setup_steps("Check out main"),
                {
                    "name": "Select and promote the stable releases",
                    "env": {"GITHUB_TOKEN": "${{ github.token }}"},
                    "run": ">-",
                },
            ],
        },
    },
}
PROMOTION_COMMAND_ANCHOR = (
    "python3 -B .ci/scripts/release.py promote\n"
    '          --repository "$GITHUB_REPOSITORY"\n'
)
FORBIDDEN_PROMOTION_TEXT = (
    "pull_request",
    "workflow_run",
    "push:",
    "inputs:",
    "secrets.",
    "git push",
    "--force",
    "persist-credentials: true",
    "environment:",
)


def _check_workflow_text(
    text: str,
    failures: list[str],
    *,
    label: str,
    expected: dict[str, Any],
    anchor: str,
    command: str,
    forbidden: tuple[str, ...],
) -> dict[str, Any] | None:
    domain_failures: list[str] = []
    try:
        document = _plain(parse_canonical_yaml_document(text, label))
    except CanonicalYamlError as error:
        failures.append(str(error))
        return None
    for key in sorted(set(document) | set(expected)):
        if document.get(key) != expected.get(key):
            domain_failures.append(f"{label} {key!r} differs from the reviewed {expected['name']} workflow contract")
    if text.count(anchor) != 1:
        domain_failures.append(f"{label} must run exactly one `{command}` command")
    for item in forbidden:
        if item in text:
            domain_failures.append(f"{label} exposes forbidden surface {item!r}")
    failures.extend(domain_failures)
    return document if not domain_failures else None


def check_release_workflow_text(
    text: str, failures: list[str], *, label: str = ".github/workflows/release.yml"
) -> dict[str, Any] | None:
    """Validate the exact Release workflow trigger, job, permissions, and actions."""
    return _check_workflow_text(
        text, failures, label=label, expected=EXPECTED_WORKFLOW, anchor=REQUIRED_COMMAND_ANCHOR,
        command=".ci/scripts/release.py run", forbidden=FORBIDDEN_WORKFLOW_TEXT,
    )


def check_promotion_workflow_text(
    text: str, failures: list[str], *, label: str = ".github/workflows/promote-stable-release.yml"
) -> dict[str, Any] | None:
    """Validate the exact promotion workflow: the daily schedule and the recovery dispatch."""
    return _check_workflow_text(
        text, failures, label=label, expected=EXPECTED_PROMOTION_WORKFLOW,
        anchor=PROMOTION_COMMAND_ANCHOR, command=".ci/scripts/release.py promote",
        forbidden=FORBIDDEN_PROMOTION_TEXT,
    )


def _read_workflow(workflow_path: Path, failures: list[str]) -> str | None:
    try:
        return workflow_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        failures.append(f"cannot read {display_path(workflow_path)}: {error}")
        return None


def check_release_workflow_contract(
    failures: list[str], workflow_path: Path = WORKFLOW_PATH
) -> dict[str, Any] | None:
    """Validate the checked-in Release workflow."""
    text = _read_workflow(workflow_path, failures)
    if text is None:
        return None
    return check_release_workflow_text(text, failures, label=display_path(workflow_path))


def check_promotion_workflow_contract(
    failures: list[str], workflow_path: Path = PROMOTION_WORKFLOW_PATH
) -> dict[str, Any] | None:
    """Validate the checked-in promotion workflow."""
    text = _read_workflow(workflow_path, failures)
    if text is None:
        return None
    return check_promotion_workflow_text(text, failures, label=display_path(workflow_path))


__all__ = (
    "BOUNDARY_TRAILER",
    "CATALOG_FILES",
    "Clock",
    "EXPECTED_PROMOTION_WORKFLOW",
    "EXPECTED_WORKFLOW",
    "GitHubClient",
    "MANIFEST_FILES",
    "PREVIEW_BRANCH",
    "PREVIEW_CHANNEL",
    "PREVIEW_MARKETPLACE",
    "PROMOTION_RULE",
    "PUBLISHED_RELEASE_CHECK",
    "RELEASE_BRANCH",
    "RELEASE_BRANCH_CHECK",
    "RELEASE_BRANCH_ROOT",
    "RELEASE_CHANNEL",
    "REQUIRED_CHECKS",
    "ReleaseBuild",
    "ReleaseError",
    "Reporter",
    "blob_sha",
    "boundary_from_message",
    "build_plugin_zip",
    "build_release",
    "channel_files",
    "check_promotion_workflow_contract",
    "check_promotion_workflow_text",
    "check_release_workflow_contract",
    "check_release_workflow_text",
    "declared_promotion_rule",
    "immediate_successors",
    "inspect_channel_branch",
    "inspect_release_branch",
    "is_bootstrap",
    "latest_runtime_digest",
    "parse_tag",
    "preview_catalog",
    "promotion_boundary",
    "promotion_rule_at",
    "recorded_runtime_digest",
    "release_notes",
    "require_candidate_order",
    "require_runtime_change",
    "resolve_tag",
    "run_promotion",
    "run_release",
    "select_promotion",
    "stable_notes",
    "stamp_files",
    "stamp_manifest",
    "subject_for_publisher",
    "tree_sha",
    "validate_tag",
    "weekly_boundary",
    "write_branch_commit",
    "zip_name",
)
