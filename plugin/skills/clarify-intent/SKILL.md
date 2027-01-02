---
name: clarify-intent
description: Clarify a request whose wording supports materially different outcomes that context cannot resolve, including alternatives offered across sentences or without the word either; offer the plausible options and accept a custom answer before dependent work. Use on an explicit invocation or when using-axiom selects this boundary; not for tentative wording, routine implementation choices, or inspectable facts.
---

# Clarify Intent

Turn one material ambiguity into a user decision while keeping the requested outcome, the constraints, and the existing authorization intact.

## Invariants

These invariants bind in every phase. Everything else in this skill, except a stated prohibition, is a default you may adapt, saying so when you depart.

1. **Need, not caution.** Ask only for a material decision the user left open; never ask for reassurance, as a defensive pause, or to reopen a settled decision.
2. **Facts first.** The request, the conversation, the user's environment, and read-only inspection settle factual gaps; a question settles only what they cannot.
3. **The user chooses.** When options differ in result, scope, target, write surface, or authorization, the user decides. A choice the user explicitly delegates is yours only when every alternative is reversible and already authorized, as the startup gate states; then choose the one that fits the user's environment and goal, and say which and why before acting. A permission-bypass mode resolves nothing. Offered options are a proposal, never the whole answer space: an option the user amends is the user's own answer.
4. **Answers are narrow.** A selected or custom answer resolves only the open decision and grants no authority for edits, delegation, external actions, or persistent changes.
5. **Ask once, then wait.** Work that depends on the choice waits for the answer; do not poll, repeat the question, or add interview rounds.

## Terms

- **Material ambiguity**: wording that supports two or more outcomes with different results, scope, targets, write surfaces, or authorization boundaries.

## Entry

- `using-axiom` selects this skill before an action route when a request carries a material ambiguity; an explicit invocation selects it directly.
- Read the request and the relevant conversation first. Inspect readily available task evidence when it can settle a factual gap without making the choice.
- Tentative phrases such as "maybe" do not alone call for a question. Keep working when the intended result is clear and an ordinary reversible implementation choice fits the user's constraints.

## Ask

Open with the scope as you understand it, in a sentence or two: what is settled and what you are asking. The user can then correct the understanding itself, not only pick among options.

1. Ask one concise, self-contained question per unresolved decision. Ask independent decisions together, in one call when the host's question tool supports several; never split one decision into several questions.
2. Offer the plausible interpretations, usually two to four and within the host tool's limits, grounded in the user's words and the current context. State the outcome or trade-off of each; do not invent unrelated requirements to fill the list.
3. Let the user enter a custom answer. Use the host's native question tool when the current mode offers it and follow its option and free-text conventions; otherwise ask in ordinary conversation. End every round, a single question included, with one open item for additions and corrections, and never present the questions or the options as exhaustive. The open item is room, not a question: an empty one means nothing to add, and it never delays work that the answered decision unblocks. When the host's tool holds fewer decisions than are open, say which remain.
4. Recommend an option only when known user priorities support it and the host's question format calls for a recommendation. A default, a recommendation, silence, or elapsed time is not a decision.
5. Continue authorized independent work while waiting. If only one interpretation is plausible but a required value is missing, ask for that value directly; that round carries the open item too.

If the host requires progress while a question is unanswered, the decision stays with the user: proceed only with authorized independent work, and say which decision is still open.

## Resume

Read the open item first. Fold additions and amended options into the request before acting on any other answer. A correction that itself settles another decision needs no new question; ask again only for a decision that the addition leaves materially unresolved.

Use the answer to resolve the open decision and preserve the unaffected instructions and acceptance criteria. Return the clarified request to `using-axiom` for normal route selection. Do not run a downstream workflow merely because its option was displayed. When the answer introduces a new material ambiguity, ask only the necessary follow-up; otherwise resume without restating a questionnaire.

## Acceptance Examples

| Request and context | Expected behavior |
| --- | --- |
| "Clean up the old records" without a target or retention meaning | Ask whether the user means archive, remove duplicates, or another cleanup; accept custom details before changes |
| "Maybe fix this typo" with one identified typo | Continue with the clear correction; tentative wording alone is not a trigger |
| The project's files settle a factual point, such as the build output folder | Use that fact, say so, and continue; do not ask for reassurance |
| "Export the report" with the destination and the file format both unresolved | Ask both independent decisions together, one question each, in one round |
| "Use either deployment destination" with different authority boundaries | Ask one destination question; do not pick an action route first |
| The user supplies a custom answer or corrects an option | Preserve that answer and reroute the resolved request |
| A permission-bypass mode with an unresolved target | Ask; execution permissions do not identify the intended target |
| One open decision | State the understood scope, ask the one question, and end with the open item; an empty open item means nothing to add |
| Three open decisions asked together | State the understood scope, ask the three, and end with one open item for additions and corrections in the same round |
| The user picks an option and changes one detail of it | Treat the amended option as a custom answer; do not fold it into the nearest listed option |
| The open item corrects another answer outright, such as naming a different format than the one selected | Apply the correction; it settles that decision, so ask nothing more |
| The open item adds a requirement that leaves another answered decision materially unresolved | Fold the addition in first, then ask again only for that decision |
