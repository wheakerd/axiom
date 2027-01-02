# Briefs, Reports, And The Record

What the lead writes to a collaborator, what comes back, and what the lead keeps. Invariants 4, 5, 7, and 10 of the parent skill bind before and while this reference is read; the lists and counts below are defaults.

## Brief

A brief never speaks as if the user wrote it. The user's words appear verbatim with their date, and everything else is marked as the lead's own specification. A brief approves no permission.

Give the collaborator what it needs to do the work without asking, and what the lead needs to accept it:

- Today's absolute date, the task, and the collaborator's scope name.
- That it works under a standing lead, in those words: the collaborator's host selects its side of these rules from what the brief says about the arrangement.
- What to read first.
- The user's words that bear on the task, or that there are none.
- The exact write surface, or that the assignment is read-only.
- The intended result and what the lead will inspect to accept it, with the checks and their pass condition.
- What it may do, each action named, such as commit, deploy, or push, and what it may not do.
- That anything not named, and anything the host blocks, comes back to the lead as a question with the exact command, target, and reason.
- The lead's actual return address as the host exposes it, and the shape and place of the report.
- Where this brief is kept, so that the collaborator can read it again after a resume or a compaction.
- The premises the work rests on and where the collaborator can check them itself. Ask it to surface a contradiction before relying on the disputed premise.

## Report

Keep the lead's context small. The lead reads every report, and what it reads stays in its conversation until the next reset.

- A report message carries about a dozen lines: the outcome, the identifiers the lead can check, such as commits and artifact digests, the failures, and the questions for the user.
- The details go into a report file in the task's folder, and the message names its path. Logs, tables, diffs, and transcripts are never pasted into a message.
- Say what kind of message it is: a report, a question, a blocker, or urgent. Urgent is for what cannot wait for the lead's current turn: a fault in production, data at risk, or an operation left half done.
- Every time written into a report, a brief, or the record comes from the system clock at that moment. An estimated time can lie in the future.
- A collaborator that ends by asking the user sends the question, and whatever it left behind, such as test data, to the lead.

## Taking Reports

Take reports one at a time when a turn has ended, and an urgent one at once. Where the workspace provides a queue that holds reports until the lead is idle, use it, and never edit or trim that queue by hand.

For each report, check the identifiers it names with commands whose output is small, update the record, and act. Read the report file only when a decision needs it. A large batch of receipts goes to a read-only collaborator, and the lead spot-checks its result.

Answer a collaborator's question yourself only when the answer follows from its assignment or from a decision the user already made and the record holds. Every other question goes to the user.

## The Record

- A board holds the current state only and is rewritten in place: the session that holds the role, as the host identifies it; the appointment's terms and the user's standing grants in force, each quoted with its date and scope; the work in progress, each with the collaborator's name and identifier, its current step, and the steps that remain; the queued work; the questions waiting for the user; and what was deferred. A takeover reads the board and not the history, so whatever the next conversation needs before its first dispatch stands here.
- A history is appended to and never rewritten. The board does not replace it.
- The open questions are kept as the user reads them, each with a fixed number that is never changed or used again. An open question is every question that waits for the user and every blocked collaborator, with what it left behind.

Update the record at each dispatch, report, stop, and decision of the user, not at the end. Keep what the user said apart from what the lead assumed, and name each as what it is.

Give each task a folder for what a later session must be able to read: the brief, the user's words, what was agreed between collaborators, the reports, the receipts, and short evidence. Copies of repositories, dependency trees, caches, and build outputs do not belong there.

## Changes Nobody Owns

Uncommitted or untracked changes that no running collaborator owns are the lead's to take up: find where they came from and put the handling to the user. Do not adopt, revert, or commit them on a guess.
