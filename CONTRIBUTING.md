# Contributing to Axiom

Keep contributions focused, evidence-based, and easy to review. Axiom's public repository contains the installed Codex and Claude Code plugins, their documentation, and the tooling used to validate a proposed change.

Ask questions and discuss early ideas in [GitHub Discussions](https://github.com/wheakerd/axiom/discussions). Use the [GitHub Issues](https://github.com/wheakerd/axiom/issues/new/choose) forms for actionable bug reports, feature requests, routing cases, and compatibility reports. Follow [SECURITY.md](SECURITY.md) for potentially sensitive findings; do not disclose vulnerability details in a public report. Participation follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Repository layout

| Path | Ownership |
| --- | --- |
| [plugin/](plugin) | Installed plugin root that both hosts copy |
| [plugin/skills/](plugin/skills) | Skill source shared by both hosts, with supporting resources loaded on demand |
| [plugin/.codex-plugin/plugin.json](plugin/.codex-plugin/plugin.json) | Codex plugin manifest |
| [plugin/.claude-plugin/plugin.json](plugin/.claude-plugin/plugin.json) | Claude Code plugin manifest |
| [plugin/hooks/](plugin/hooks) | Codex and Claude Code `SessionStart` and `UserPromptSubmit` Hook declarations and packaged wrappers |
| [plugin/assets/](plugin/assets) | Codex plugin interface artwork and the Claude Code manifest's listing icon |
| [.agents/plugins/marketplace.json](.agents/plugins/marketplace.json) | Codex marketplace wrapper |
| [.claude-plugin/marketplace.json](.claude-plugin/marketplace.json) | Claude Code marketplace catalog |
| [README.md](README.md) | Product landing page and safe-start entry point |
| [SECURITY.md](SECURITY.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Private vulnerability reporting and community conduct |
| [LICENSE](LICENSE) | MIT license; `plugin/LICENSE` is a byte-identical copy that installs with the plugin |
| [docs/](docs/en/README.md) | Task navigation, user guides, concepts, references, and maintainer policy |
| [.ci/](.ci) | Repository checks: `check.py` runs them as CI does; `validation/` holds the standard-library policy and parsers, `tests/` the unit and integration tests, `scripts/` the validation and release entrypoints |
| [.github/](.github) | CI workflows, Issue forms, pull-request template, and code owners |

Hosts install only `plugin/`; the rest of the repository supports development, validation, and release. Top-level Skills include the `using-axiom` startup gate and the workflows it selects. A Skill's supporting references and agent resources are not separate public routes. Repository validators, tests, and CI are contributor tooling; they are not installed plugin dependencies or proof of host behavior.

## Before making a change

1. Inspect the worktree and preserve edits you did not create. Do not reset, stash, clean, stage, or rewrite unrelated work to make your change appear clean.
2. Identify the intended outcome and the owning surface: installed Skills and Hooks, a host package, documentation, or repository tooling.
3. Classify the change against [Runtime Identity](docs/en/runtime-identity.md#classify-a-change). An included runtime change alters the runtime digest and ships in the next release; a repository-only change retains the digest and ships in no release. The same section owns the version increment and bundling standard.
4. Separate route selection from action authorization. Loading a Skill never grants permission to commit, push, deploy, delete, promote, read a secret, or mutate a remote system.
5. Keep the change within its stated scope and identify any routing or authorization impact before implementation.

## Choose the owning guidance

| Change | Read before editing |
| --- | --- |
| Skills, routing, always-loaded context, or Hooks | [Runtime Changes](docs/en/maintainers/runtime-changes.md) |
| Documentation, navigation, or public claims | [Documentation Policy](docs/en/maintainers/documentation-policy.md) |
| Repository validators, tests, or validation results | [Contributor Validation](docs/en/maintainers/validation.md) |
| Compatibility observations | [Compatibility](docs/en/compatibility.md#report-a-compatibility-result) |
| Repository controls or release provenance | [Repository Governance](docs/en/repository-governance.md) |
| Releases, release notes, or release evidence | [Release Documentation And Evidence](docs/en/maintainers/release-documentation.md) |

English documentation is canonical and lives in `docs/en/`. A document may have a Simplified Chinese twin at the same path under `docs/zh-CN/` (the root `README.zh-CN.md` is the twin of `README.md`) that translates prose and table headers only, keeps the same heading structure, code blocks, generated regions, and link targets, and changes in the same change as its source; the documentation validator rejects drift in those four and does not read the translated prose. The one translated generated region is the skill index of `README.zh-CN.md`, rendered from `docs/zh-CN/skill-index.json`: when you add a skill or change its short description, add the translated summary there and render again. Keep each skill's own description, examples, commands, and trigger definitions in English, and publish no localized aliases. Use `Axiom` for the brand and `axiom` for plugin, marketplace, route, path, and command identifiers. Link to the canonical owner of a fact instead of maintaining a second copy. The [documentation index](docs/en/README.md) provides task-oriented navigation across these references.

Write current guides and references for the implementation in the same source snapshot, and update them with the code or contract they explain. Put change narratives in the release notes. Preserve exact versions for schemas and compatibility requirements; source support alone does not establish a published release or host observation. Follow the [source and version rules](docs/en/maintainers/documentation-policy.md#source-and-version-scope) when deciding whether a version belongs in current guidance.

## Required local checks

Run the publication aggregate, full unit suite, and whitespace check listed in [Contributor Validation](docs/en/maintainers/validation.md#required-checks), plus any checks required for the changed surface. Record exact commands and outcomes, review the final diff, and inspect the worktree for unrelated paths. A missing tool or an unobserved host result is not a passing result. Static checks do not establish installed-session behavior.

## Pull requests

Use the [pull-request template](.github/pull_request_template.md) and include:

- the intended outcome and exact affected files;
- the runtime-identity class of the final diff, installed runtime or repository only;
- which files are shared and which are specific to Codex or Claude Code;
- route-selection and action-authorization impact, including an explicit `none` when there is no impact, and any changed stop conditions;
- documentation changes or a reason none are needed;
- every validation command and its exact result, including unavailable optional host checks;
- confirmation that unrelated work was not reset, hidden, staged, or rewritten.

Do not mix opportunistic cleanup with the requested change. Do not commit generated caches, disposable validation copies, local maintenance notes, or tool output.

## Pull-request validation and release provenance

Contributor checks validate the proposed merge tree. They do not require a GitHub-signed contributor commit or a same-repository head, establish release provenance, or authorize publication. Review the separate [pull-request and release trust boundaries](docs/en/repository-governance.md#pull-request-validation-and-release-provenance) when a change affects CI or release controls.

Pull requests never carry a version: the plugin manifests on `main` declare none. A maintainer publishes a release candidate by pushing its tag, as [Cut A Release](docs/en/maintainers/release-documentation.md#cut-a-release) describes; stable versions come only from the promotion workflow.
