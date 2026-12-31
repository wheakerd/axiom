# Dispatch And Session Lifecycle

How the lead starts, steers, stops, and replaces collaborators. Invariants 3, 5, 6, 8, and 9 of the parent skill bind before and while this reference is read; the steps and counts below are defaults.

## One Assignment, One Session

Give each collaborator one assignment and a name that says its scope. A follow-up on that assignment goes to the same session, and new work gets a new one. A session carries its assignment's context, and a second task in it blurs the first one's report. Whichever way this is decided, invariant 5 binds: a session's authority stays the one its assignment opened with.

Where the user's terms allow a second level, a collaborator may lead helpers on one large assignment. It proposes the split and each helper's file list to the lead before opening any helper, keeps the parts that more than one helper depends on, gives each helper its own worktree and branch, merges their work itself, and runs the full check on the merged result. A helper commits only on its own branch and asks its leader for anything outside its list. The lead approves the split, since only it sees what other collaborators are changing. The leader gives the lead each helper's identifier as the host returned it, so that the record and the user have it as they have every other session's.

## Starting

- Start a collaborator where the workspace's instructions load, normally the workspace root, so that it reads the rules the lead reads.
- Observe capacity first, as invariant 9 requires.
- Choose its model and effort as below, and give the launch the values you chose, never a guessed default.
- Send the opening brief; `briefs-reports-and-record.md` gives its contents.
- Record its name, the identifier the host returned, its assignment, and its write surface before doing anything else.

After a launch or a resume, observe in the host that the session is running before relying on it. A launch command that returned is not a running session.

## Steering

A session whose process still runs gets a message. Resume only a session that the host no longer shows as running, and by its full identifier: resuming a running session can start a second copy on the same surface, and a shortened identifier can match none or several. Keep a resumed session on the model it started on: a host can resume on another one, by a flag or by its own rules, and a change of model is a new session, as Model And Effort says. Its effort may change where the host allows that.

A message that the receiving host holds for approval has not arrived. Observe that it was delivered before relying on it.

A collaborator whose context is nearly full is asked to report at the next boundary and is replaced by a fresh session briefed from its report file. Whether to compact, clear, or replace it is the lead's decision, not the collaborator's.

## Stopping

Stop a collaborator once its report is verified, and also while it only waits: for the user, for another session, or for a later step. Resume it when its work continues. An idle session holds memory and a write surface that other work needs, and the host's own idle timeout is a backstop, not the rule.

Do not stop a session that is still working or that holds an operation in progress, such as a rollout or a lock. After a stop, observe in the host that the session stopped, and look for background processes it left running. Those are ended only by the identifiers the session recorded, with a bounded wait; any other leftover is reported to the user.

## Handing A Surface On

A new session cannot take a surface its predecessor still holds, and invariant 6 says how long that is. Prefer giving the follow-up to the same session. Otherwise stop it, observe that it stopped, release its hold, and only then open the next one, and say in the new brief what the predecessor left.

## Model And Effort

Choose within the models and effort levels the user's terms allow.

- A first dispatch runs on the model that fits the task as you assess it, at moderate effort, and at higher effort where a wrong result is costly to undo: a release, the diagnosis of a fault, or a contract that several parts build on.
- A problem has come back when the user reports it again, a fix does not hold, or the same check fails twice. Dispatch it again on the same model at higher effort, never on the same model and effort.
- Move to a stronger model only when the higher effort also failed or the effort was already at its highest. That is a new session, briefed from the earlier session's report files and not from its conversation.
- Name the earlier attempt, with its session, model, and effort, in the new brief and in the record.

Repeating a model and effort on a problem they already failed mostly repeats the failure, and starting with the strongest model spends the user's quota where more effort would have served.

## A Second Host

A session on another agent host is a collaborator on the same terms, and it is within the user's terms only as invariant 1 says. Tell the user what would cross to that provider before sending it. Its approvals come from its own settings under its own login and are separate from approvals in the lead's session.

That host may run none of the guards this workspace relies on, such as hooks that hold write surfaces or refuse a read. The brief then carries what the guards would have enforced: hold the surface before the first write, stop on a refusal, release at the end. Put this line into every opening brief there, in these or equivalent words: you are the session that does this work; do it yourself; start, resume, stop, or message no other session; change no configuration, memory, or session file under the user's home directory; your final message is your report.

Before accepting such a run's result, review every command and file change of the run that may have crossed that line.
