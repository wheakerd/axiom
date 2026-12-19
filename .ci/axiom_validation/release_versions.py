"""Canonical release version grammar, precedence, and regression corpus.

A release version is a stable ``MAJOR.MINOR.PATCH`` or a release candidate
``MAJOR.MINOR.PATCH-rc.N``. Each core component is ``0`` or a nonzero decimal
digit followed by decimal digits; ``N`` is a positive integer without leading
zeros. ``rc`` is the only prerelease stage, and build metadata is rejected.
The core ``MAJOR.MINOR.PATCH`` of a candidate is the stable version it proposes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


RELEASE_NUMBER_PATTERN = r"0|[1-9][0-9]*"
CANDIDATE_NUMBER_PATTERN = r"[1-9][0-9]*"
STABLE_VERSION_PATTERN = (
    rf"(?:{RELEASE_NUMBER_PATTERN})\."
    rf"(?:{RELEASE_NUMBER_PATTERN})\."
    rf"(?:{RELEASE_NUMBER_PATTERN})"
)
RELEASE_VERSION_PATTERN = rf"{STABLE_VERSION_PATTERN}(?:-rc\.(?:{CANDIDATE_NUMBER_PATTERN}))?"
STABLE_VERSION = re.compile(STABLE_VERSION_PATTERN)
RELEASE_VERSION = re.compile(RELEASE_VERSION_PATTERN)
RELEASE_TAG_ERE_PATTERN = (
    rf"^v({RELEASE_NUMBER_PATTERN})\."
    rf"({RELEASE_NUMBER_PATTERN})\."
    rf"({RELEASE_NUMBER_PATTERN})"
    rf"(-rc\.({CANDIDATE_NUMBER_PATTERN}))?$"
)

# The Python gates, the JavaScript signed-target guard, the Bash publication
# gate, the manifests, and the release evidence are all checked against this
# same corpus.
RELEASE_VERSION_CASES: tuple[tuple[str, str, bool], ...] = (
    ("zero-major", "0.8.18", True),
    ("one-zero-zero", "1.0.0", True),
    ("multi-digit", "12.34.56", True),
    ("arbitrary-precision", f"{'9' * 5000}.0.0", True),
    ("release-candidate", "1.0.0-rc.1", True),
    ("multi-digit-candidate", "0.34.0-rc.12", True),
    ("candidate-zero", "1.0.0-rc.0", False),
    ("candidate-leading-zero", "1.0.0-rc.01", False),
    ("candidate-without-number", "1.0.0-rc", False),
    ("candidate-without-dot", "1.0.0-rc1", False),
    ("candidate-uppercase", "1.0.0-RC.1", False),
    ("candidate-extra-identifier", "1.0.0-rc.1.2", False),
    ("other-prerelease-stage", "1.0.0-beta.1", False),
    ("build-metadata", "1.0.0+build.7", False),
    ("prerelease-build", "1.0.0-rc.1+build.7", False),
    ("leading-zero-major", "01.0.0", False),
    ("leading-zero-minor", "1.00.0", False),
    ("manifest-tag-prefix", "v1.0.0", False),
    ("missing-patch", "1.0", False),
    ("extra-component", "1.0.0.0", False),
)


Component = tuple[int, str]
CorePrecedence = tuple[Component, Component, Component]


def _number(value: str) -> Component:
    # Length first, then digits: numeric order for arbitrary precision.
    return (len(value), value)


@dataclass(frozen=True)
class ReleaseVersion:
    """One parsed release version with its SemVer precedence."""

    text: str
    core: str
    candidate: int | None

    @property
    def is_candidate(self) -> bool:
        return self.candidate is not None

    @property
    def tag(self) -> str:
        return f"v{self.text}"

    @property
    def core_precedence(self) -> CorePrecedence:
        major, minor, patch = self.core.split(".")
        return (_number(major), _number(minor), _number(patch))

    @property
    def precedence(self) -> tuple[CorePrecedence, tuple[Any, ...]]:
        # A candidate precedes the stable version of its core.
        if self.candidate is None:
            return (self.core_precedence, (1,))
        number = str(self.candidate)
        return (self.core_precedence, (0, _number(number)))


def parse_release_version(value: object) -> ReleaseVersion | None:
    """Return one stable or release-candidate version, or None."""
    if not isinstance(value, str) or RELEASE_VERSION.fullmatch(value) is None:
        return None
    core, _, suffix = value.partition("-rc.")
    return ReleaseVersion(value, core, int(suffix) if suffix else None)


def parse_release_tag(value: object) -> ReleaseVersion | None:
    """Return the version one exact ``v<release-version>`` tag names, or None."""
    if not isinstance(value, str) or not value.startswith("v"):
        return None
    return parse_release_version(value[1:])


def parse_stable_version(value: object) -> CorePrecedence | None:
    """Return numeric precedence for one stable ``MAJOR.MINOR.PATCH`` version."""
    if not isinstance(value, str) or STABLE_VERSION.fullmatch(value) is None:
        return None
    return ReleaseVersion(value, value, None).core_precedence


__all__ = (
    "RELEASE_TAG_ERE_PATTERN",
    "RELEASE_VERSION_CASES",
    "RELEASE_VERSION_PATTERN",
    "ReleaseVersion",
    "STABLE_VERSION_PATTERN",
    "parse_release_tag",
    "parse_release_version",
    "parse_stable_version",
)
