---
name: agents-architect
description: Decide and record where a repository keeps what its agents rely on. The entry is the file a host loads, AGENTS.md unless the user designates another such as CLAUDE.md or CODEX.md; storage for rules, memory, and repo-local skills is .agents/ unless the user names another place; agent runtime state and caches go to .work, or to .tmp where the project already uses .work. Use when setting up, moving, or auditing where a project's agent rules and memory live, when the user designates an entry or a location, or before an agent creates a directory for its task state or caches in a project whose rules name none. It fixes locations only; what the rules say and how they are written and kept current is the host model's judgment. Not for packaged plugin Skills or plain documentation.
---

# AGENTS Architect

Give a project's agent material three fixed places, so that every host and every session finds it where the last one left it: the **entry**, the file a host loads on its own; **storage**, the directory for the rules, memory, and repo-local skills the entry leads to; and the **runtime directory**, for what an agent needs only while it works. Axiom decides only where these are. What the rules say, how they are divided, and when they are written, revised, or retired is the judgment of the host's model for the project in front of it, under the user's direction; this skill adds no shape, count, or procedure to that judgment.

## Invariants

These invariants bind in every phase. Everything else in this skill, except a stated prohibition, is a default you may adapt, saying so when you depart.

1. **The user's choice governs.** An entry or a location the user named replaces the default and stays until the user changes it. What already exists stays where it is: move, rename, merge, or delete agent material only on the user's request, never to match a default.
2. **A location authorizes nothing.** This skill says where a file goes, never that it may be written. Creating or changing an entry, rules, or memory needs the same request and the same host permission as any other edit. Where the host protects a location, the write needs the user's approval through the host; where that approval is unavailable or the host refuses the write, report the file as unwritten and write it nowhere else.
3. **An occupied name is left alone.** Where a default name already holds something of the project's that is not agent material, take the next name. Never mix into it, overwrite it, or clear it.
4. **An entry is what a host loads.** Say that a host reads a file only when the session shows it or the host's own documentation says so; a file that merely exists is a candidate. Before writing rules into an entry the current host does not load, say so, name the file or setting that keeps it from loading, and let the user decide which entry holds them. Where an entry depends on a host setting, name that setting as the user's step; never edit a host's configuration.
5. **The entry holds the record.** Every location in use, and every name that stands in for a default, is written in the entry: it is the one file a session is sure to have read, and a session that cannot find a location makes a second one. A name that is in use and not yet recorded is reported to the user together with the line that would record it.
6. **Runtime is local, storage is shared.** Nothing under the runtime directory is committed. Rules and memory are read by everyone who clones the project, so no secret, credential, or personal data is written there: name where such a value is kept, never the value.

## Locations

Each default holds until the user names another, or until the project turns out to use the name for something else.

- **Entry: `AGENTS.md` at the project root.** A session starts from the entry and reaches everything else through it. The user may designate another entry, a project may keep one for each host it uses, and a directory below the root may carry its own where a host loads one there. Codex and Claude Code both load `AGENTS.md`, Codex unless an `AGENTS.override.md` sits beside it. `CLAUDE.md` is Claude Code's own entry: while a `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` sits in the working directory or above it, Claude Code loads that and not `AGENTS.md`, unless the user's Project instructions setting asks for both. `CODEX.md` is an entry for Codex only where its `project_doc_fallback_filenames` setting lists the name, and only in a directory that has no `AGENTS.md` or `AGENTS.override.md`, because Codex takes one file from each directory.
- **Storage: `.agents/` at the project root.** It holds what agents keep for the project beyond the entry, which therefore goes neither into a host's private memory nor under an installed plugin, where another host or another clone would not find it. It is versioned with the project unless the user decides otherwise, and how it is divided inside is the model's choice for the project. No host loads rules or memory from it on its own, so a rule or memory file there is read only because the entry, or a file the entry leads to, says where it is.
- **Runtime directory: `.work/` at the project root.** It holds what can be rebuilt or matters only to the work in progress: the state of a task, notes for the next session, scratch copies, downloads, caches. Where the project already uses `.work`, take `.tmp/`; where it uses both, choose a free name. It is local to the clone, and the way to keep it out of version control without touching a project file is a `.gitignore` inside it whose only line is `*`.

Host mechanics that decide where a file can go are each host's own facts and change with its versions. The dated ones are in `../using-axiom/references/codex-host.md` and `../using-axiom/references/claude-code-host.md`, and they never replace the host's documentation or what the session shows. Two of them matter for storage. Codex discovers repo-local skills under `.agents/skills/` and Claude Code under `.claude/skills/`, so a skill kept in one place is discovered by the other host only through a link under that host's own path. Under Codex's default `workspace-write` policy the sandbox refuses a write to `.agents`, existing or not, so a write there needs the user's approval through the host, while the runtime directory stays writable.

## The Record

The record names the storage directory, the runtime directory, and every further entry with the host it serves, and beside each name that stands in for a default, the default it replaced. How it is written is the model's choice, as long as a session that has read the entry finds every location without searching. Where a project has more than one entry, each carries the record or names the entry that does. A location needs no mention until it first holds something.

## Audit

Asked to audit, change nothing and answer three questions for each location: where it is, whether the entry records it, and whether each host the project uses actually reaches it. Name whatever keeps a host from its entry, such as a `CLAUDE.md` in or above the working directory, an `AGENTS.override.md` beside an `AGENTS.md`, or a `CODEX.md` that no setting lists.

## What Already Exists

A project that keeps its agent material in another shape keeps it, a layout from an earlier version of this skill included: a registry at `.agents/index.md`, memory under `.agents/memory/`, local state under `.agents/local/`. The record names what is there, as it is. Propose a move only when the user asks for one, and name every file that would move and where it would go before anything is moved.
