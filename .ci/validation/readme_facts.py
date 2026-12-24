"""Deterministic README facts rendered from the packaged skill metadata."""

from __future__ import annotations

from pathlib import Path

from .context import REPOSITORY_ROOT
from .repository_policy import BUNDLED_SKILL_ORDER
from .runtime_identity import load_json_document
from .yaml_subset import CanonicalYamlError, parse_agent_metadata_document

README_RELATIVE = "README.md"
# Each translation of the README, with the catalog that translates its skill
# index. A catalog is one JSON object keyed by the English text it translates:
# the two header cells and every short description. A new or changed short
# description therefore has no translation until one is written there.
README_TRANSLATIONS = {"README.zh-CN.md": "docs/zh-CN/skill-index.json"}
SKILLS_RELATIVE = "plugin/skills"
README_BADGES_START = "<!-- readme:badges:start -->"
README_BADGES_END = "<!-- readme:badges:end -->"
README_SKILL_INDEX_MARKER = "readme:skill-index"
README_SKILL_INDEX_START = f"<!-- {README_SKILL_INDEX_MARKER}:start -->"
README_SKILL_INDEX_END = f"<!-- {README_SKILL_INDEX_MARKER}:end -->"
SKILL_INDEX_HEADER = ("Skill", "What it does")
RELEASE_BADGE = (
    "[![Latest release](https://img.shields.io/github/v/release/wheakerd/axiom"
    "?sort=semver&style=for-the-badge&label=release&color=0f766e)]"
    "(https://github.com/wheakerd/axiom/releases/latest)"
)
HOSTS_BADGE = (
    "[![Hosts: Codex and Claude Code](https://img.shields.io/badge/hosts-"
    "Codex%20%7C%20Claude%20Code-6d28d9?style=for-the-badge)](docs/en/compatibility.md)"
)
LICENSE_BADGE = (
    "[![License: MIT](https://img.shields.io/badge/license-MIT-b45309"
    "?style=for-the-badge)](LICENSE)"
)


def _breaks_cell(text: str) -> bool:
    """Return whether text cannot be the whole content of one generated table cell.

    A cell is one line of plain prose. A table or code delimiter breaks the
    row, and an HTML comment could carry a marker that closes a managed region
    before its end.
    """
    return not text.strip() or any(mark in text for mark in ("|", "`", "\n", "\r", "<!--"))


def load_skill_summaries(
    failures: list[str], *, root: Path = REPOSITORY_ROOT
) -> tuple[tuple[str, str], ...] | None:
    """Read each bundled skill's short description in Skill Reference order."""
    summaries: list[tuple[str, str]] = []
    for name in BUNDLED_SKILL_ORDER:
        relative = f"plugin/skills/{name}/agents/openai.yaml"
        try:
            text = (root / relative).read_text(encoding="utf-8")
            interface = parse_agent_metadata_document(text, relative)["interface"]
        except (OSError, UnicodeError) as error:
            failures.append(f"cannot read {relative}: {error}")
            continue
        except CanonicalYamlError as error:
            failures.append(str(error))
            continue
        summary = interface["short_description"]
        if _breaks_cell(summary):
            failures.append(
                f"{relative} short_description must be non-empty on one line without "
                "table or code delimiters or an HTML comment"
            )
            continue
        summaries.append((name, summary))
    if len(summaries) != len(BUNDLED_SKILL_ORDER):
        return None
    return tuple(summaries)


def load_index_catalog(
    relative: str,
    summaries: tuple[tuple[str, str], ...],
    failures: list[str],
    *,
    root: Path = REPOSITORY_ROOT,
) -> dict[str, str] | None:
    """Read the catalog that translates one README's skill index.

    The catalog is one JSON object without duplicate keys. It must translate
    exactly the text the index renders: a missing entry is a short description
    without a translation, and an extra one translates text that no skill
    declares any more.
    """
    catalog = load_json_document(root / relative, failures, root=root)
    if catalog is None:
        return None
    if not all(isinstance(value, str) for value in catalog.values()):
        failures.append(f"{relative} must map each English text to one string, its translation")
        return None
    rendered = dict.fromkeys((*SKILL_INDEX_HEADER, *(summary for _, summary in summaries)))
    known = len(failures)
    for text in rendered:
        if text not in catalog:
            failures.append(f"{relative} has no translation for {text!r}")
        elif _breaks_cell(catalog[text]):
            failures.append(
                f"{relative} translation of {text!r} must be non-empty on one line without "
                "table or code delimiters or an HTML comment"
            )
    for text in catalog:
        if text not in rendered:
            failures.append(
                f"{relative} translates {text!r}, which the skill index no longer renders"
            )
    return catalog if len(failures) == known else None


def render_badges(summaries: tuple[tuple[str, str], ...]) -> str:
    """Render the identity badge row on one line, counting the bundled skills."""
    count = len(summaries)
    skills_badge = (
        f"[![Skills: {count}](https://img.shields.io/badge/skills-{count}-0369a1"
        f"?style=for-the-badge)]({SKILLS_RELATIVE})"
    )
    return " ".join((RELEASE_BADGE, skills_badge, HOSTS_BADGE, LICENSE_BADGE))


def render_skill_index(
    summaries: tuple[tuple[str, str], ...], catalog: dict[str, str] | None = None
) -> str:
    """Render one table row per bundled skill, linked to its SKILL.md.

    With a catalog, the header and each short description appear in its
    translation; the skill names and links are the same in every language.
    """

    def text(english: str) -> str:
        return english if catalog is None else catalog[english]

    rows = [f"| {' | '.join(text(cell) for cell in SKILL_INDEX_HEADER)} |", "| --- | --- |"]
    rows.extend(
        f"| [`{name}`]({SKILLS_RELATIVE}/{name}/SKILL.md) | {text(summary)} |"
        for name, summary in summaries
    )
    return "\n".join(rows)


def _replace_block(text: str, start_marker: str, end_marker: str, body: str) -> str:
    if text.count(start_marker) != 1 or text.count(end_marker) != 1:
        raise ValueError(f"{start_marker} and {end_marker} must each appear exactly once")
    start = text.index(start_marker) + len(start_marker)
    end = text.find(end_marker, start)
    if end < 0:
        raise ValueError(f"{end_marker} must follow {start_marker}")
    return text[:start] + "\n" + body + "\n" + text[end:]


def replace_readme_blocks(
    text: str,
    summaries: tuple[tuple[str, str], ...],
    catalog: dict[str, str] | None = None,
) -> str:
    """Replace both managed README regions with their current rendering."""
    text = _replace_block(
        text, README_BADGES_START, README_BADGES_END, render_badges(summaries)
    )
    return _replace_block(
        text,
        README_SKILL_INDEX_START,
        README_SKILL_INDEX_END,
        render_skill_index(summaries, catalog),
    )


def readme_surfaces(root: Path = REPOSITORY_ROOT) -> tuple[str, ...]:
    """Return the README and each existing translation that carries its generated regions."""
    return (
        README_RELATIVE,
        *(relative for relative in README_TRANSLATIONS if (root / relative).is_file()),
    )


def render_readme(
    relative: str,
    text: str,
    summaries: tuple[tuple[str, str], ...],
    failures: list[str],
    *,
    root: Path = REPOSITORY_ROOT,
) -> str | None:
    """Return one README surface with its managed regions rendered in its own language.

    A translation is rendered through its catalog; None means the catalog
    cannot translate the index, and the reasons are in ``failures``.
    """
    catalog = None
    if relative in README_TRANSLATIONS:
        catalog = load_index_catalog(
            README_TRANSLATIONS[relative], summaries, failures, root=root
        )
        if catalog is None:
            return None
    return replace_readme_blocks(text, summaries, catalog)


def check_readme_facts(failures: list[str], *, root: Path = REPOSITORY_ROOT) -> int:
    """Require the README badge row and skill index to match the skill metadata."""
    summaries = load_skill_summaries(failures, root=root)
    if summaries is None:
        return 0
    for relative in readme_surfaces(root):
        try:
            text = (root / relative).read_text(encoding="utf-8")
            expected = render_readme(relative, text, summaries, failures, root=root)
        except (OSError, UnicodeError, ValueError) as error:
            failures.append(f"cannot validate {relative} generated skill facts: {error}")
            return 0
        if expected is not None and text != expected:
            failures.append(
                f"{relative} generated skill facts are stale; run "
                "python3 .ci/scripts/render-release-facts.py --render"
            )
    return len(summaries)


__all__ = (
    "README_BADGES_END",
    "README_BADGES_START",
    "README_RELATIVE",
    "README_SKILL_INDEX_END",
    "README_SKILL_INDEX_MARKER",
    "README_SKILL_INDEX_START",
    "README_TRANSLATIONS",
    "SKILL_INDEX_HEADER",
    "check_readme_facts",
    "load_index_catalog",
    "load_skill_summaries",
    "readme_surfaces",
    "render_badges",
    "render_readme",
    "render_skill_index",
    "replace_readme_blocks",
)
