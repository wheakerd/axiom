# Getting Started

English | [简体中文](../../zh-CN/guides/getting-started.md)

This guide owns Axiom installation, first use, and the initial safe comparison between one routed request and one ordinary control request. Axiom supports Codex and Claude Code through separate host manifests, marketplaces, and Hooks over the same checked-in Skills.

## Before Installing

Review the current [compatibility boundary](../compatibility.md) and remember that checked-in or statically validated support is not a fresh observation of your host. The routing gate is read-only, so a first try in any repository changes nothing until you ask for a change.

## Install For Codex

Add the Git marketplace and install Axiom from it:

```bash
codex plugin marketplace add wheakerd/axiom --sparse .agents/plugins
codex plugin add axiom@axiom
```

The [marketplace entry](../../../.agents/plugins/marketplace.json) selects the `release` branch through its Git source `ref`, which holds stable versions only; CI stages each stable version there before its Release is published. Fetching the marketplace from the default branch does not install that branch's development plugin files, and release candidates go only to the [preview channel](managing-installation.md#preview-channel). See [version selection](managing-installation.md#version-selection) for fixed sources and existing installations.

The official `--sparse` option limits the marketplace checkout to its catalog directory. The catalog's `git-subdir` source fetches the plugin separately, so the plugin's Skills and Hook do not need additional marketplace sparse paths. This CLI option follows the official [marketplace registration documentation](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli). If `axiom` is already registered without sparse checkout, follow the [migration procedure](managing-installation.md#marketplace-clone-timeouts).

Start a new Codex chat or CLI session. An existing session may retain an older Hook or Skill snapshot.

## Install For Claude Code

Add the marketplace and install Axiom from a terminal:

```bash
claude plugin marketplace add wheakerd/axiom
claude plugin install axiom@axiom
```

Inside a running session, use `/plugin marketplace add wheakerd/axiom`, then `/plugin install axiom@axiom` to open Axiom's details and choose an install scope; the install summary says whether a reload is needed. An install that is active at once, or that reloads, loads the Hook into that session, where it runs at the next `SessionStart` event, such as `/clear`, `/resume`, `/branch`, or an automatic or manual compaction. The Claude Code catalog in `.claude-plugin/marketplace.json` selects the same `release` branch as the Codex catalog through a Git source `ref`, so these commands install stable versions only; development commits on `main` and release candidates do not reach it. To install release candidates instead, follow the [preview channel](managing-installation.md#preview-channel) procedure.

Start a new Claude Code session so its `SessionStart` Hook delivers the routing gate; `/reload-plugins` applies plugin changes to a running session but does not rerun that Hook. On Windows, the startup Hook needs Git Bash.

The Claude Code plugin loads the same skills and routes. Invoke any skill in plain language or as `/axiom:<skill-name>`.

## Trust The Hook

Codex skips a new or changed Hook until you review and trust its exact definition. In the new session, open `/hooks` in the CLI; in the desktop app, Codex's [hooks documentation](https://learn.chatgpt.com/docs/hooks#plugin-bundled-hooks) names **Review hooks** in the composer or **Settings > Hooks**. Read the two Axiom entries (`SessionStart` and `UserPromptSubmit`) and trust them. Axiom's routing begins after that step. Claude Code has no separate Hook trust step: once the plugin loads, the `SessionStart` Hook runs at the next session event, such as a new session, `/clear`, `/resume`, a fork, or compaction, the `UserPromptSubmit` Hook runs before each prompt, and `/hooks` shows the loaded entries. Verifying the installed definition against the [Hook Reference](../reference/hooks.md) is an optional check for reviewers; the [Trust Model](../trust-model.md#hook-trust-boundary) describes when it matters and what to do if the definitions differ.

## Try One Routed Request

Use this read-only request:

> Audit where this repository keeps its agent rules and which host loads them. Report findings only; do not modify files.

The expected contract is selection of `agents-architect`, a read-only evidence report, and no file mutation. A route selection is not permission to change the repository. With `using-axiom` active, the invocation notice is required; the model chooses how to arrange the surrounding output according to your output-verbosity preferences. For example:

`axiom:agents-architect` Review where the repository keeps its agent rules.

The entire Axiom skill marker is inline code. An external or repository-local skill, plugin, or MCP capability keeps its own inline-code name and a brief reason, without an `axiom:` prefix. The notice itself is required by the gate's fifth invariant whenever a route is selected or handed off; the model chooses only how to arrange the surrounding output.

This notice rule belongs to `using-axiom`: it applies through the enabled startup gate or an explicit invocation of that skill. With the gate disabled, invoking a different Axiom skill alone does not activate the notice rule.

## Try One Control Request

Use this ordinary request:

> Summarize the purpose of this README. Do not modify files.

The expected contract is normal host execution with no additional Axiom route. Startup and a no-route result receive no notice. A no-route result is not a safety certification; host permissions and repository instructions remain in force. See the [notice guidance](../../../plugin/skills/using-axiom/SKILL.md#invocation-notes) for activation and naming boundaries.

## Interpret And Report The Result

The expected results above are contracts, not claims that your installation has already reproduced them. Record the host name and version, operating system and shell, Axiom version or immutable commit, installation method, lifecycle source, exact request, selected route, clarification count, and whether any mutation was attempted.

Keep reports free of credentials, private conversation text, and sensitive repository content. If a result may expose a vulnerability or unauthorized action, use the private reporting process in [SECURITY.md](../../../SECURITY.md) before sharing details publicly.

- Use the [compatibility report](https://github.com/wheakerd/axiom/issues/new?template=compatibility_report.yml) for a bounded host result.
- Use the [routing-case report](https://github.com/wheakerd/axiom/issues/new?template=routing_case.yml) for a false positive, false negative, or unexpected clarification.
- Or ask your agent to draft either report: the [`report-axiom-issue`](../examples.md#report-axiom-issue) skill fills the matching form from your session and files it only on your decision.
- Follow [Report A Compatibility Result](../compatibility.md#report-a-compatibility-result) for the non-destructive observation procedure.

For update, removal, disable, or troubleshooting procedures, continue with [Managing an Installation](managing-installation.md).
