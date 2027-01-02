# Contributor Validation

This guide owns contributor check commands, validation-tool structure, and the limits of each result. Start with [CONTRIBUTING.md](../../../CONTRIBUTING.md) for scope, change classification, and the pull-request checklist.

Repository checks use Python's standard library. They are contributor tooling, not dependencies of the installed Axiom plugin. Use a disposable repository copy for any check that may write files; keep caches, temporary fixtures, and tool output out of the contribution.

## Required Checks

Provide Python 3, Node.js available as `node` on `PATH`, and Git. The [canonical CI environment](../repository-governance.md#repository-guards-canonical-environment) owns their current selections. The publication aggregate invokes Node.js to validate the exact JavaScript release-workflow guard.

The publication aggregate and the unit tests read a copy's files on disk and none of its Git metadata, so a disposable copy must hold exactly the candidate's files: an untracked or ignored file in it is read like any other and can change the result.

Run these checks from the repository root and record exact commands and outcomes:

```bash
python3 -B .ci/check.py
git diff --check
```

`.ci/check.py` runs the publication aggregate and then the unit and integration tests, the same two commands CI runs; `python3 -B .ci/check.py publication` or `python3 -B .ci/check.py tests` runs one of them. Use the host's equivalent Python 3 launcher when it has a different name. The publication aggregate owns distribution agreement, the runtime-digest input classification, the routing gate's byte ceiling, documentation, and publication checks. Use focused scripts to diagnose a failing domain; a passing aggregate does not require repeating those checks. On `main` the checks require both plugin manifests to declare no version. `python3 -B .ci/check.py --release-version X.Y.Z`, or `--release-version X.Y.Z-rc.N` for a release candidate, instead checks a tree whose manifests carry that stamped version; the [Release and promotion workflows](release-documentation.md#what-ci-does) run it on the stamped tagged tree before their first write.

Run additional checks required by the changed surface, read the final diff, confirm that neither plugin manifest declares a version, and inspect `git status --short` for unrelated paths. Classify every changed path under [Runtime Identity](../runtime-identity.md#classify-a-change) before calling the result repository-only.

| Changed surface | Additional acceptance owner |
| --- | --- |
| Skills, routing, or always-loaded context | [Runtime Changes](runtime-changes.md) |
| Hooks or Hook workflows | [Hook runtime integration](#hook-runtime-integration) |
| Documentation or navigation | [Documentation Policy](documentation-policy.md#validation-expectations) |
| Compatibility observations | [Compatibility](../compatibility.md#report-a-compatibility-result) |
| Release documents or provenance | [Release Documentation And Evidence](release-documentation.md) and [Repository Governance](../repository-governance.md) |

## Code Security Scanning

The [CodeQL workflow](../../../.github/workflows/codeql.yml) analyzes Python and GitHub Actions with the `security-extended` query suite on pull requests to `main`, pushes to `main`, and manual dispatch. Actions use full commit pins; checkout credentials are not persisted. The analysis job can read source and upload security findings, but cannot push repository content.

Review findings in the repository's [code scanning results](https://github.com/wheakerd/axiom/security/code-scanning). A successful analysis run does not mean there are no findings. The README badge reports workflow status; code-scanning alerts and repository rules own any merge-blocking decision. This workflow does not scan Markdown instructions for prompt injection or establish installed-host behavior.

Configuration follows GitHub's [CodeQL workflow reference](https://docs.github.com/en/code-security/reference/code-scanning/workflow-configuration-options). Remote execution and alert results require an actual GitHub Actions run; local publication checks validate the workflow's repository policy, not the CodeQL analysis itself.

## Hook Runtime Integration

Hook or Hook-workflow changes require the dedicated native integration module on at least one supported operating system:

```bash
python3 -B .ci/check.py hook-runtime
```

Run the module from a disposable repository copy. One local operating system is sufficient: the host tool owns hook triggering, and the required CI matrix runs the same module on Linux, Windows, and macOS, which covers each system's command variant. Static inspection, emulation, and a successful package read cannot replace a native result.

The native matrix and its stable `hook-runtime-gate` aggregate are described in [Repository Governance](../repository-governance.md#hook-runtime-gate). That page describes the gate's workflow conditions and the weekly scheduled run, which only reports drift.

## Validation Tooling

[.ci/check.py](../../../.ci/check.py) is the entrypoint CI and contributors share. Thin wrappers in [.ci/scripts/](../../../.ci/scripts) call production parsers and policy gates in [.ci/validation/](../../../.ci/validation); `.ci/scripts/check-publication.py` is the publication aggregate. Reusable negative cases and mutation fixtures used by the aggregate live in [.ci/validation/cases/](../../../.ci/validation/cases); the aggregate must remain usable without importing the test package.

Focused `unittest` modules under [.ci/tests/](../../../.ci/tests) own domain-local assertions.

Tests pin fixture totals and invariants. A total that grows with every release, such as the required public files, the Markdown files, or the installed-runtime inputs, comes from the same production owner the aggregate reports, so a release that touches none of the values below needs no test edit; a lost fixture still fails. A few tests state a live value, and a change to it edits the test in the same change: [.ci/tests/test_documentation.py](../../../.ci/tests/test_documentation.py) holds the numbers of current, indexed, and translated documents and of language directories with the list of twins, and [.ci/tests/test_action_graph.py](../../../.ci/tests/test_action_graph.py) the total of immutable external action and image pins, which [.ci/tests/test_validator_isolation.py](../../../.ci/tests/test_validator_isolation.py) also states in the aggregate's whole summary line, beside the number of critical-path CODEOWNERS entries. Three tests in [.ci/tests/test_readme_facts.py](../../../.ci/tests/test_readme_facts.py) also build their fixture from the words `Create and revise plans` in the short description of `task-planning`, so a change to those words fails them on a tree that the aggregate accepts.

The validators check structure, not prose: a skill's frontmatter, that each of its reference files is named in its `SKILL.md`, its size, the manifests' fields, the Hook declarations, and the documentation links. They pin no sentence of a skill or a document and model no routing or gate decision, because each host's model decides how to act within the binding rules a skill states. They do pin, character for character, the texts a host runs or shows outside a skill: [.ci/validation/hooks.py](../../../.ci/validation/hooks.py) holds each Hook command with its static text and both packaged wrappers, and [.ci/validation/manifests.py](../../../.ci/validation/manifests.py) the tagline and the Codex listing fields with the three starter prompts, so an edit to one of those texts fails the aggregate until its pin changes in the same reviewed change.

The fixture tests in [.ci/tests/test_git_contracts.py](../../../.ci/tests/test_git_contracts.py) run part of what `traceable-git-submit` documents against disposable repositories: the commit, consolidation, tag, and push procedures, the prepared-release atomic push without the `--no-follow-tags` option its reference gives it, the leased force push with its backup, restore, and history checks, the listing of push destinations, and the direct-push configuration rules. One of those commands that stops working fails a test; a documented command that the file does not run, such as the staging of a frozen path set, its read-back, the complete baseline preflight, or the reads of the task record, has no such guard.

Keep fixture names in failure messages, and let the aggregate reporter add the policy domain. Keep fixture payloads separate from production policy modules, and do not add a third-party test or runtime dependency. Prefer focused validation using Python's standard library, without third-party Python packages; the host executable prerequisites above still apply.

The aggregate summary's `immutable external action and image pins` total adds one for each validated full-SHA GitHub Action, digest-pinned `docker://` action, workflow job or service image, and digest-pinned remote Dockerfile source. Its parenthetical breakdown reports remote `FROM` sources as `Dockerfile base-image pins` and digest-pinned `COPY --from` or `RUN --mount=from` sources as `other Dockerfile input pins`. `FROM scratch`, references to an already validated local build stage, and validated action-local `COPY` or `ADD` sources are accepted but do not increase either Dockerfile count.

A fixture is test data, never a host observation.

## Optional Native Package Inspection

A host-provided package validator or package read is an additional parsing signal. Its absence does not turn the repository aggregate into a host observation. Inspect the installed CLI's help before choosing a command; do not assume that a `codex plugin validate` subcommand exists.

If a native validator is available, run it against a disposable copy when it may write files. A bounded app-server `plugin/read` can check local package discovery, but it is not a strict schema validator or an installed-session test. Report the exact host version and only the components actually returned. See [Compatibility](../compatibility.md#codex-package-format-and-validation) for the supported package contract.

When Claude Code is installed, insert a placeholder `version` such as `"version": "0.0.0"` into `plugin/.claude-plugin/plugin.json` in a disposable repository copy, then run its strict validator from that copy's `plugin/` root (`.`):

```bash
claude plugin validate --strict .
```

It checks the Claude Code manifest and shared Skill metadata against the installed Claude Code version; record that version with the result. An unstamped `main` copy always reports the missing-version diagnostic, which `--strict` treats as a failure. It does not install the plugin or run its Hook. See [Compatibility](../compatibility.md#claude-code-package-format-and-validation).

The repository aggregate owns Axiom's strict package checks. A missing tool is `unavailable`, not `passed`. Do not install, update, or patch system tooling merely to satisfy a contribution check.

## Host Observations And Publication

Static validation and native parsing check structure; they do not establish how a host's model behaves, and the repository measures no host model behavior for a release. Use [Report A Compatibility Result](../compatibility.md#report-a-compatibility-result) to report an observation of an installed host. Never relabel earlier evidence as a new host, lifecycle, version, or date.

A Release's evidence asset binds its version to its installed-file digest and records no host observation; the Release workflow requires no observation record. Passing contributor checks does not authorize tag creation or publication; only a maintainer's release candidate tag starts the Release workflow, only the promotion workflow makes a stable version, and their actions and evidence follow [Repository Governance](../repository-governance.md) and [Release Documentation And Evidence](release-documentation.md).
