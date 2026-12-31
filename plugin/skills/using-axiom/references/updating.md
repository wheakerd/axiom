# Updating Axiom

Use only after the user explicitly asks to update or refresh Axiom. The host
marketplace owns discovery and installation; do not probe for an available
update first.

The commands below name the default channel: the marketplace `axiom` and the plugin `axiom@axiom`. An installation from the preview channel is `axiom@axiom-preview` from the marketplace `axiom-preview`, so name those instead; the host's plugin list shows which one is installed.

Codex CLI:

```bash
codex plugin marketplace upgrade axiom
```

In a supported Codex workspace plugin UI, use **Refresh**. Then start a new
Codex session; Codex skips the changed Hook until it is reviewed and trusted
in `/hooks`.

Claude Code CLI:

```bash
claude plugin marketplace update axiom
claude plugin update axiom@axiom
```

Claude Code runs an updated Hook without a separate trust step, at the next
`SessionStart` event after the plugin loads. A new session's startup Hook
delivers the updated routing gate; `/reload-plugins` applies the update to a
running session but does not rerun that Hook.

Do not claim an update exists unless the host reports one, and do not turn
this reference into an automatic network or installation step.
