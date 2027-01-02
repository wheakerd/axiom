# Compatibility

Axiom's compatibility claims are bounded by what the repository checks. It checks structure: for each release, the manifests, marketplace catalogs, Hooks, wrappers, Skills, and documentation parse and agree with each other. It does not measure how a host's model behaves with the plugin installed.

## Support Levels

| Level | Meaning |
| --- | --- |
| Checked in | The repository contains the named manifest, Hook, wrapper, Skill, or contract. |
| Statically validated | Deterministic repository checks passed for an identified tree. This is not host execution. |
| Observed | Someone observed the behavior in a named host version and lifecycle against an immutable release and reported it. |

A passing static check is not an observation. See [Report A Compatibility Result](#report-a-compatibility-result) for how to report one.

## Supported Hosts

The release tree provides one integration per host over the same Skills:

| Host | Checked-in integration | Lifecycle contract |
| --- | --- | --- |
| Codex | `.agents/plugins/marketplace.json`, `plugin/.codex-plugin/plugin.json`, `plugin/hooks/codex-hooks.json`, the `plugin/hooks/*.cmd` wrappers, and `plugin/skills/` | `SessionStart` on `startup`, `resume`, `clear`, `compact`, and `fork`; `UserPromptSubmit` on every prompt; POSIX and Windows command variants are declared for each |
| Claude Code | `.claude-plugin/marketplace.json`, `plugin/.claude-plugin/plugin.json`, `plugin/hooks/claude-hooks.json`, and `plugin/skills/` | `SessionStart` on `startup`, `resume`, `clear`, `compact`, and `fork`; `UserPromptSubmit` on every prompt; POSIX shell commands, which need Git Bash on Windows |

Both manifests point to `./skills/` inside the installed plugin root `plugin/`, and each catalog installs only that subtree through a `git-subdir` source. Codex and Claude Code are supported installation and runtime hosts, and both receive every bundled route. The hosts differ in the facts that `agents-architect` states about locations. Codex gives a directory's `AGENTS.override.md` precedence over its `AGENTS.md` and reads another name, such as `CODEX.md`, only where its `project_doc_fallback_filenames` setting lists it and the directory holds neither of those files; Claude Code by default discovers `AGENTS.md` only when the working directory and its ancestors hold no project `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md`, while a user setting loads both. Codex discovers repo-local skills under `.agents/skills/` and Claude Code under `.claude/skills/`. Under Codex's default `workspace-write` policy, sandboxed commands can neither write below `.agents` at a writable root nor create it; the skill's instructions leave such a write to your approval through the host and call for reporting the path as unwritten when the write cannot proceed. `continuous-progress` reads each host's scheduling and session facts from the dated host references in `plugin/skills/using-axiom/references/`, and `delegate-simple-task` leaves the judgment of host settings to the host model. This is repository support, not proof of execution on every host release, operating system, shell, installation method, or policy configuration.

Codex holds a new or changed Hook until you trust it in `/hooks`; Claude Code runs each Hook at its next event once the plugin loads. The [Hook Reference](reference/hooks.md) renders the exact checked-in commands and scripts for an optional comparison with an installed copy.

`coordinate-sessions` requires each collaborator to run as a separate session through the host's session-collaboration mechanism, in a form you can see, enter, and stop, under permissions no broader than the lead's; where the current host offers no such form within your terms, the lead says which term prevents dispatch and leaves the part undispatched. It starts a subagent as a collaborator only when you name that form. The available mechanism and approval channel depend on the current host. On Codex, whether you can open a session that `codex exec` started is not observed, as the dated host facts say. When you authorize another provider under a separate login, its session applies its own permission settings. Treat its action approvals as separate from approvals in the lead session. Consult the dated [Codex host facts](../../plugin/skills/using-axiom/references/codex-host.md) and [Claude Code host facts](../../plugin/skills/using-axiom/references/claude-code-host.md) for the respective controls.

`standing-lead` rests on the same session mechanism and the same limits. It requires each collaborator to run as a separate session in a form you can see, enter, and stop, under permissions no broader than the lead's, and it uses a second provider only when you name it; where the current host offers no such form within your terms, the lead says which term prevents dispatch and leaves the work undispatched. The skill ships instructions only. It adds no hook, queue, lock, or enforcement of write boundaries, so where a workspace provides none of its own, the boundary between sessions rests on the briefs, and the lead tells you so. How a session observes its own context use, and whether a message between sessions can be held for approval, depend on the current host.

`report-axiom-issue` files through a tool for GitHub that the session already has under your own login, such as the GitHub CLI or a GitHub connector; Axiom bundles none, and the skill installs none. Where the session has no such tool or login, the skill hands you the text and the link and files nothing. Whether the host prompts for the creation request depends on the current host and your permission settings. The skill ships instructions only: it adds no hook, sends no report by itself, and keeps no copy of the Issue forms, which it reads from this repository when it drafts.

## Claude Code Package Format And Validation

`claude plugin validate --strict` validates the Claude Code manifest and each Skill's metadata; it does not prove installation or execution. The manifest declares only fields that strict validation accepts.

## Codex Package Format And Validation

OpenAI still supports `.codex-plugin/plugin.json` as a compatibility manifest. Its newer portable format uses root `plugin.json` and `extensions.com.openai`. An inline OpenAI extension replaces the compatibility overlay rather than merging with it. Axiom keeps its supported Codex layout and explicit hook path; adding a second manifest is not required for compatibility. See the official [packaging specification](https://developers.openai.com/plugins/build/plugins#plugin-structure).

The `hooks` declaration is supported in this layout. The listing schema also supports `interface.brandColorDark` and `interface.supportURL`; their value, contrast, and HTTPS requirements still apply. See the official [hook specification](https://learn.chatgpt.com/docs/hooks#plugin-bundled-hooks) and [interface requirements](https://developers.openai.com/plugins/deploy/submission-errors#listing-and-interface-errors).

Current package checks use the repository's publication aggregate. A native package read is a separate parsing check; it does not prove strict schema validation, installation, hook trust, or execution. The response may omit listing fields, so it cannot establish whether those fields render in the UI. Contributor check ownership is in [CONTRIBUTING.md](../../CONTRIBUTING.md#required-local-checks).

## Current Bounded Status

Each Release's evidence asset binds a published version to its installed-file digest, as [Runtime Identity](runtime-identity.md) describes. The tag, the GitHub Release, and the `release` branch, or the `preview` branch for a release candidate, are the publication state.

| Host | What the repository checks for each release |
| --- | --- |
| Codex | The package and Hook are checked in and pass the deterministic package and contract checks. |
| Claude Code | The package and Hook are checked in and pass the deterministic package and contract checks; strict `claude plugin validate` is available as a native check. |

The repository records no observation of an installed host for the current release. The cross-platform CI job runs the checked-in Hook commands on a Windows runner, the Codex wrapper under `cmd.exe` and the Claude Code command under Git Bash; Claude Code without Git Bash falls back to PowerShell, which does not run the command.

A source candidate cannot establish a future signed merge, immutable tag, final workflow result, or post-publication host observation.

## Known Limitations

Unless a current immutable result states otherwise, do not assume:

- compatibility with every earlier or later Codex or Claude Code version;
- execution across every POSIX shell, Windows configuration, operating system, installation method, or host policy;
- successful marketplace fetch, update, cache refresh, or remote release availability from repository presence alone;
- end-to-end routing in a session that was not freshly started;
- recovery of task history or tool output that the host no longer exposes;
- exact tokens, credits, reasoning work, cache hits, or latency that the host does not expose for the scoped run; or
- a missing optional native validator, command error, or unavailable host is a pass.

Static workflow execution on native runners is useful process-boundary evidence for the exact checked-in commands, but it is not an installed-plugin or model-session observation.

Route selection also depends on the host's skill list. Axiom routes are selected from their descriptions, and the routing gate carries no route catalog: it takes a description from that list, or from the skill's frontmatter where the list names the skill without one. From Codex CLI 0.176.0 the model's initial list carries each skill's name and location without its description unless `omit_skill_descriptions = false` is set under `[features]` in `~/.codex/config.toml`, as the documentation read on 2026-12-31 says, so on Codex's default the gate reads a description from the file the list locates. Each host also budgets the list. With many skills installed, Claude Code keeps every skill name and drops descriptions, starting with the skills invoked least; Codex shortens the descriptions it lists first and may omit skills from its initial list. A shortened description may lose the conditions that bound a route, and a skill omitted from the list has no name to find. Where a list gives a skill's name and no location, as Claude Code's list did when observed on 2.1.352 on 2026-12-31, the frontmatter is within the model's reach only if the session knows the plugin's directory. An explicit invocation names the skill and does not rely on the listed description. Axiom does not detect an over-budget list. Each host documents this behavior and the setting that raises the budget: [Claude Code](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short) and [Codex](https://learn.chatgpt.com/docs/build-skills#how-chatgpt-and-codex-use-skills).

## Report A Compatibility Result

Report what you observed in a host session. Report a pass, a failure, an unknown result, and a case you did not run as different outcomes.

1. Use a disposable, non-sensitive workspace and a read-only request. Place the workspace in a directory with no `AGENTS.md` or `CLAUDE.md` in itself or in any ancestor and no enclosing Git repository, so the host loads no project instruction file beside Axiom.
2. Record the exact host version, operating system and shell, immutable Axiom tag and commit, installation method, and lifecycle source.
3. Compare the installed Hook with the [Hook Reference](reference/hooks.md).
4. Follow the routed example and no-route control in [Getting Started](guides/getting-started.md). A fresh session does not prove manual or automatic compaction behavior; say which cases you did not observe.
5. Retain only minimal sanitized facts. Never include credentials, private paths, raw transcripts, session identifiers, or external-service content.
6. Use the [compatibility report](https://github.com/wheakerd/axiom/issues/new?template=compatibility_report.yml) or the [routing-case report](https://github.com/wheakerd/axiom/issues/new?template=routing_case.yml). The `report-axiom-issue` skill can draft either from the session, and it files the report only on your decision.

A report lives in its issue; the repository checks in no observation records.

## Earlier Records

Version notes, routing evaluations, host observation records, runtime digest histories, and the index of earlier experiment archives are not part of the current tree. They remain in the tree at tag [`v0.27.2`](https://github.com/wheakerd/axiom/tree/v0.27.2), under `docs/releases/`, `evals/`, `evidence/`, and `docs/field-validation.md`. Each record keeps its original host, version, date, and outcome and says nothing about the current release.

## Version Interpretation

Use the release tag, or the version that the plugin manifests on the `release` branch, or on the `preview` branch for a release candidate, declare, to identify a published release. A working-tree checkout, floating tag, or marketplace cache does not establish publication or the installed version. An installed marketplace snapshot may lag the source, so compare its behavior with documentation and Hook declarations from the same release or commit. Current observations include an explicit version and Hook review.

User-visible release history belongs in the notes of each [GitHub Release](https://github.com/wheakerd/axiom/releases). Contributor requirements for compatibility claims and optional native validation are in [CONTRIBUTING.md](../../CONTRIBUTING.md).
