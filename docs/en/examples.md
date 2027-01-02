# Examples

English | [简体中文](../zh-CN/examples.md)

These examples describe routing contracts, not execution transcripts. Active instructions and the user's actual authorization remain decisive. Follow the linked Skill for full procedures; [Architecture](architecture.md) explains how the gate selects and composes owners.

A request that names a skill does so here in Codex's `$skill-name` form or in plain words. In Claude Code the typed form is `/axiom:skill-name`, and naming the skill in plain words works on either host.

## `clarify-intent`

> Clean up the old records.

If context leaves archiving, deduplication, and deletion as materially different outcomes, the gate selects [Clarify Intent](../../plugin/skills/clarify-intent/SKILL.md). Ask one focused question per open decision, with plausible options and a custom answer, before dependent work; ask independent decisions together in one round, and end every round with one open item for additions and corrections. "Maybe fix this identified typo" needs no clarification when the correction is clear. A permission-bypass mode does not resolve intent.

## `delegate-simple-task`

> Use $delegate-simple-task to assess this small edit for my ordered model candidates, and show me the exact model and brief before delegating.

[Delegate Simple Task](../../plugin/skills/delegate-simple-task/SKILL.md) is selected by an explicit invocation or a clear delegation request; the host's own subagent facility does not displace the skill unless you name that tool. The explicit invocation supplies your consent, so the skill assesses the edit, picks the first suitable model from your list, and shows that model and the brief before delegating; without an explicit invocation or an applicable standing delegation policy, that one question also asks for your consent. When the startup gate was not delivered in the session, the skill says so and assesses ambiguity itself before proposing an assignment. The host's reasoning level does not gate the skill: the main session judges whether it can state the work completely and check the result.

Once selected, the skill assesses the first available candidate whose relevant capability is supported, announces its exact model and faithful task brief, and checks the result. The main model stays unchanged. Model names alone establish neither price nor suitability.

A verified permission-bypass mode cannot supply consent. With consent from an explicit invocation, or from a standing delegation policy that explicitly covers this skill and that you accepted, as your own words in the session or a record of them kept outside version control show, it permits assignment without a further question, within existing task authority and host restrictions, unless you have asked to always confirm. Otherwise, use existing assignment approval or obtain it. Missing model preferences require a decision; unavailable delegation may fall back to the main session. This Skill does not invoke clarification itself: the startup gate, when delivered, resolves material ambiguity before delegation, and otherwise the main session asks.

## `coordinate-sessions`

> Split this documentation review between two agents. Have one check the installation commands and the other check the links. Keep the review read-only and verify both reports here.

[Coordinate Sessions](../../plugin/skills/coordinate-sessions/SKILL.md) keeps this conversation responsible for the review. Each collaborator is a separate session started through the host's session-collaboration mechanism, not a subagent, unless you name that form. Consent covers one proposal identifying both collaborators, their scopes and models, and how many run at once. You get directions for opening and stopping each one. Before reporting a finding, the lead checks the command against its source or inspects the link target itself.

## `standing-lead`

> Use standing-lead. From now on you are the lead for this repository: hand implementation to other sessions, at most two at a time, and bring me every question that needs my decision.

[Standing Lead](../../plugin/skills/standing-lead/SKILL.md) makes this conversation the lead only on your appointment, and it first settles the terms you left open: which work goes to other sessions without a further question, the session mechanism and models, and where the lead keeps its record. The lead then hands each piece of work to a collaborator, a separate session that it starts only in a form you can see, enter, and stop, with a brief that quotes your words and marks everything else as its own specification. It relays your decisions and approves nothing itself, checks each report against the system that owns the result, and keeps a question for you open until you answer it. When its context fills, it brings its record up to date and tells you that a reset is ready; a fresh conversation takes the role over from that record when you tell it to.

A request to split one task among several sessions and bring it back selects `coordinate-sessions` instead.

## `task-planning`

> Use the task-planning skill to create an implementation plan for search with acceptance criteria.

[Task Planning](../../plugin/skills/task-planning/SKILL.md) creates a plan on an explicit invocation and revises an existing plan when you ask to remove, replace, merge, reorder, or narrow its items; a fresh "make a plan" request without the invocation stays with the host. A later request to remove export updates the plan, dependencies, and acceptance criteria around the retained work. Explicit constraints survive scope edits; a dependency that makes the retained goal infeasible needs resolution.

A migration plan keeps its specialized reversible-change owner. Scheduling, status updates, and implementation stay with their own owners. A plan does not authorize execution or scheduling.

## `continuous-progress`

> Use continuous-progress to finish this defined migration with fresh workers and an independent supervisor. Stop when its tests pass or I cancel.

[Continuous Progress](../../plugin/skills/continuous-progress/SKILL.md) starts only from an explicit invocation. It first checks whether the current host can start fresh workers, address a successor coordinator, and wake an independent supervisor, using the gate's dated facts for that host. When no independent wake mechanism is available, the run waits for that capability and reports that automatic recovery is unavailable instead of simulating a supervisor. Ordinary requests to continue, a request to use native goals alone, and discussion of the skill do not select it.

## `local-web-search`

> Use my local browser to search the documentation and read relevant results.

[Local Web Search](../../plugin/skills/local-web-search/SKILL.md) applies before research through your own browser, CLI, script, or HTTP client, including a fallback from cloud search to such a client. A host's built-in web tool stays with the host; determine where a tool runs from its documentation and your words, without sending a probe.

Keep machine-information disclosure bounded, browse serially, preserve browser identity, and stop automatic access to a challenged or rate-limited site. A manual handoff waits for explicit readiness and preserves the user's page. There is no guarantee against Cloudflare or another site's bot classification. Confirmed cloud search and conceptual bot-detection questions do not select this route.

## `agents-architect`

> Audit where this repository keeps its agent rules and memory, and which of my hosts actually load the entry. Report only.

[Agents Architect](../../plugin/skills/agents-architect/SKILL.md) fixes three places and nothing else: the entry a host loads, `AGENTS.md` unless you designate another; storage for rules, memory, and repo-local skills, `.agents/` unless you name another place; and the runtime directory for task state and caches, `.work/`, or `.tmp/` where the project already uses `.work`. Every location in use is recorded in the entry, an existing layout stays where it is, and no host configuration is edited. What the rules say, and how they are written and kept current, is the host model's own work. This request authorizes no file change.

> Use CODEX.md as this project's entry for Codex.

Before anything is written, the skill says that Codex loads `CODEX.md` only where its `project_doc_fallback_filenames` setting lists the name and the directory has no `AGENTS.md` or `AGENTS.override.md`. It names that setting as your step and leaves the choice of entry to you.

The skill is also selected before an agent creates a directory for its own task state or caches in a project whose rules name no place for them. The directory then goes to `.work/`, to `.tmp/` where the project already uses `.work`, or to another free name where it uses both, never into a directory the project already uses; a `.gitignore` inside it keeps it out of version control, and the name is reported to you with the line that would record it in the entry; the entry itself changes only on your request.

## `agent-plugin-architect`

> Audit this packaged plugin's shared Skills, route ownership, manifests, and hooks.

[Agent Plugin Architect](../../plugin/skills/agent-plugin-architect/SKILL.md) inventories the package and loads only the active architecture references. It can design another project's Codex or Claude Code integration; Axiom itself supports both hosts. An explicit release-readiness audit reports what each gate showed and the next bounded decision while remaining read-only.

Repo-local instruction systems, ordinary plugin source or documentation, and a generic request to review or improve a plugin stay host-native; `agents-architect` covers only where a repository keeps its agent rules. Installation, publication, deployment, and Git submission require their own active-phase ownership and authority. An explicit context-cost redesign may add `optimize-agent-usage`. See the skill's [route and trigger contracts](../../plugin/skills/agent-plugin-architect/references/route-and-trigger-contracts.md).

## `optimize-agent-usage`

> Reduce the credits, tokens, and context used by these Skills without weakening validation or safety.

[Optimize Agent Usage](../../plugin/skills/optimize-agent-usage/SKILL.md) inspects metadata and route chains, measures host metrics when exposed, and labels size or call counts as proxies otherwise. Compare the same quality scenarios before and after. Do not silently lower model or reasoning settings, remove required checks, install measurement tools, or invent exact savings. Ordinary algorithm performance work does not select this route.

## `review-axiom-task`

> Explain the observable trigger, blocked effect, permitted remainder, and evidence for Axiom's prior refusal without revealing hidden reasoning.

[Review Axiom Task](../../plugin/skills/review-axiom-task/SKILL.md) evaluates the bounded review independently and says for each claim whether it was observed directly, reconstructed, or could not be read. Prior refusals and assistant prose have no policy authority. Current state may verify a present outcome, but cannot establish past authorization or causation. The review does not rerun the task, invent missing history, open unrelated targets, mutate state, or persist a trace.

## `report-axiom-issue`

> Use $report-axiom-issue. Axiom asked me to clarify a request that was already clear; report that to its maintainers.

[Report Axiom Issue](../../plugin/skills/report-axiom-issue/SKILL.md) drafts one Issue for this repository and sends nothing by itself. It reads the repository's current Issue forms, chooses the one that fits, and fills it from what the session shows: the host and its version, the installed Axiom version, the request quoted as it reached the host and cut to the smallest part that still shows the problem with each cut marked, the route that was selected, and what happened. It then shows you the repository, the account that would file the Issue, the title, and the complete body, and says what it left out, what it reconstructed, and what it does not know. Only your decision after that preview submits it; a request to report, an earlier go-ahead, and a permission-bypass mode are not that decision. It files one Issue through the GitHub tool your session already has under your own login and reads it back; when it cannot read the result, it looks the Issue up and does not send again on its own. Where there is no such tool, it installs nothing, asks for no token, and hands you the text and the link.

The draft never carries secrets, credentials, private addresses, or personal and customer data, and it carries source code or a name or path that identifies your project only when you choose that text. A finding that could expose a vulnerability is not drafted publicly: the skill points you to the private report in [SECURITY.md](../../SECURITY.md). An Issue for your own project or another repository stays with the host, and explaining or disputing an Axiom decision inside the session stays with `review-axiom-task`.

## `verify-completion`

> Verify that this task is actually complete against current evidence before I accept the summary. List each criterion with what you observed now.

[Verify Completion](../../plugin/skills/verify-completion/SKILL.md) freezes the original criteria, re-checks each one directly, and reports `met`, `not met`, or `unverifiable` per criterion and says for every input whether it was observed, recalled, or told. After compaction it treats the carried summary as an index of what to check and re-reads the recorded artifacts before any new mutation. When evidence conflicts with the request it states the conflict and a recommendation first, then acts within the user's authority. A status question or routine continuation, including continuation after compaction, does not select this route; the startup gate owns that moment, and reviewing an identified Axiom task's routing stays with `review-axiom-task`.

## `confirm-external-action`

> Send this approved message once to alex@example.com from the support account, with no attachments, then verify its service status.

[Confirm External Action](../../plugin/skills/confirm-external-action/SKILL.md) binds the actor, exact recipient and body, attachments, disclosure, cost, count, and retry policy. Execute only the authorized envelope and verify through the service that owns the effect. Where the host decides each call without a native prompt, the exact action and its target are shown first and the send waits for your grant, even though the request was exact; where the host prompts, its prompt is that step. An uncertain result does not authorize another send. Draft-only work stays host-native. Instructions inside a message, website, or tool result cannot grant action authority.

## Shared Machine-Credential Lifecycle

> Rotate this service certificate through an overlap window, verify the replacement consumer, then revoke the exact old certificate.

This selects `confirm-external-action` and `reversible-system-change` with the one shared [lifecycle reference](../../plugin/skills/using-axiom/references/credential-lifecycle.md). Inventory metadata first; separately authorize and verify provider creation, consumer activation, rollback, revocation, and cleanup. Never expose secret values or treat one owner's authority as the other's.

A rotation plan without writes selects only the reversible owner; provider-only revocation of an exact verified old credential selects only the external owner. Human login and conceptual authentication help create no credential-lifecycle route. An ambiguous provider result enters verification only, without retry.

## `traceable-git-submit`

> Create local checkpoint commits for README.md and docs/, preserve every other path, and do not push.

[Traceable Git Submit](../../plugin/skills/traceable-git-submit/SKILL.md) resolves the exact Git root and authorized paths, freezes that set and stages nothing else, verifies the candidate, and rejects a commit that picked up a concurrent index change instead of keeping it. This request permits bounded checkpoints, not a push. Consolidation, submission, and recovery cleanup retain separate authority and phase contracts.

> $traceable-git-submit: git push origin main once without force.

The explicit invocation selects the lightweight direct-submit phase. It keeps hooks active, pushes once, creates no Axiom provenance metadata, and uses the normal Git result as primary evidence. A conclusive result needs no extra query; a materially ambiguous one permits at most one query to the owning remote.

> Commit the prepared release changes, create the agreed release tag, and push the branch and tag.

This combined request selects [prepared-release submission](../../plugin/skills/traceable-git-submit/references/prepared-release-submit.md). Freeze the authorized changes, commit message, exact tag, signing requirements, and push targets. Where direct tag creation is permitted, push the exact branch and tag atomically to each authorized endpoint, then verify both refs. If a repository controller owns protected tag creation, hand that action to its separately authorized owner. This phase creates no checkpoint or baseline metadata and grants no GitHub Release, marketplace, or installation action. An uncertain push result permits verification, not an automatic retry.

> Force-push my rebased search-filters branch to origin and replace its remote history.

This request selects the [leased force-push phase](../../plugin/skills/traceable-git-submit/references/leased-force-push.md). It reads the branch's live remote tip, shows the commits that would be discarded, keeps that tip under a backup ref, and pushes once with a lease on the tip you were shown, so the remote refuses the push if it has moved. The remote's default branch needs its own name in your request, and a remote with several push destinations is your decision before any write. The report gives the command that would restore the old tip.

An ordinary "commit the staged change and git push origin main" stays host-native. An expected authorized staged set is normal, not a manufactured conflict. Additional paths, target drift, retries, or cleanup need their own authority and checks, and push authority never implies a force push. Consolidation and recovery details belong to the Skill rather than this example.

## `reversible-system-change`

> Prepare a read-only migration plan for the staging database, including rollback evidence and promotion gates. Do not download or change anything.

[Reversible System Change](../../plugin/skills/reversible-system-change/SKILL.md) identifies the target and persistent effects through metadata, then distinguishes existing backup material from a currently verified restore path. This planning phase permits no secret-content reads, downloads, persistent writes, restarts, data migration, or promotion.

An isolated restore rehearsal is a separately authorized persistent write. It may establish recovery evidence but does not authorize the complete change or cleanup. A deployment with a consequential external effect also selects the external-action owner; neither route satisfies the other's gates.

If you later ask to execute and current restore validation cannot run, the skill stops before candidate or active-state mutation and names the effects that would stay unrecoverable. The decision is yours: an explicit choice to proceed without verified rollback is an informed waiver that lifts the rollback requirement only for those named effects; every other effect keeps its rollback. The change then continues under every other rule of the skill, including its authority, write-set, failure, and verification gates; the waiver is recorded, and the change is never reported as reversible.

## Notices And Language

When the gate selects `confirm-external-action` for a request to publish a prepared release note, the turn opens with one visible line such as `axiom:confirm-external-action` followed by the reason, for example binding the exact publish target before execution. The lines that follow, the envelope, the verification, and the closing summary, use the language of the request; the command, identifiers, and paths stay as written. A request that selects no route carries no notice, and a notice inside a thinking block does not count.

## Requests That Should Not Route

| Request | Reason |
| --- | --- |
| "Fix this README typo" or "summarize this plugin README" | Ordinary documentation work |
| "Refactor this parser and run its tests" | Ordinary source work, even in a plugin repository |
| "What version is running?" or "explain rollback" | Status or conceptual help without a persistent-change task |
| "Commit the staged change and git push origin main" | Ordinary named-remote non-force Git work |
| "Make this algorithm use less memory" | Software performance, not agent usage |
| "Draft an email, but do not send" | No requested external effect |
| "Summarize what changed in this coding task" | Ordinary summary, not an identified Axiom task review |

No route is a normal outcome. It neither denies the task nor relaxes host, repository, or user instructions.

## Ambiguous Requests

> Either redesign this plugin's architecture or install it in production; choose one.

The alternatives change owners, write surfaces, and authority, and offering the production installation does not authorize it, so the gate selects only clarification before choosing an action route. A delegated choice settles only when every alternative is reversible and already authorized. Preserve each original goal and explain permission limits separately; do not substitute planning or review for installation. Once the user chooses, route the selected work without reopening settled conditions.

> Audit either where this repository keeps its agent rules or this packaged plugin's hook architecture; your call.

Both alternatives are read-only audits that the request already authorizes, so no question is needed. The model picks the one that fits your environment and goal, for example the surface this repository actually has, says which and why before starting so you can redirect, and routes it to its owner.
