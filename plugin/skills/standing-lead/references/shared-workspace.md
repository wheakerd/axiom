# Sharing One Workspace

What every session observes when several work in one checkout or on one machine, the lead and the collaborators alike. Invariants 6 and 8 of the parent skill bind before and while this reference is read; the rest are defaults.

## Write Surfaces

Choose the unit so that one session holds a whole checkout or a whole worktree: a repository root, a worktree, or a directory that nothing else writes. A path that does not exist yet belongs to the unit of its parent.

Where the workspace enforces holds with its own tooling, use it: take the hold before the first write, and treat a refusal as the stop invariant 6 describes. Where it enforces nothing, the boundary rests on the briefs alone. Name each exact write set, give parallel work inside one repository a worktree and a branch for each session, and compare every root's status with the write sets before accepting a report. Tell the user that nothing enforces the boundary.

## A Shared Root

- Commit by path. Other sessions keep uncommitted files in the same root, and a commit holds no file that is not this session's.
- Dirty, staged, ignored, or untracked content outside a session's write set is not its business: it is not read, managed, or reported merely because it exists, and it is named only when it conflicts with the assigned action. Changes that no running collaborator owns are the lead's exception, and `briefs-reports-and-record.md` says how it takes them up.
- A read-only command wrote nothing, and any other command wrote only what it names or its tool documents. A changed file outside that is another writer's. If a session's own command did write outside its set, the session stops and reports.

## Heavy Steps

A step that loads the machine, such as a build, a full test run, an install, or a test stack, is admitted a few at a time in order of arrival, and a measurement of time or performance runs alone. Where the workspace provides a lock for this, go through it. When the lock is held, wait or coordinate, and never remove a lock another session holds.

- Tell the lead before a step that is expected to hold the machine long, with its expected end.
- Tear down what a step served, such as a preview server or a container, when its run ends.
- Two steps that run together share no work tree, port, or container name.
- By default run such steps at lower priority than the user's own programs: the machine is the user's.

## Waits And Stops

Every wait a session starts is bounded: before it starts, the session states its limit and how the wait ends, and at the limit it stops waiting and reports. An unbounded wait holds a session, its memory, and its surface while nobody decides. The lead's one standing wait, for the next report, is the exception.

A session stops only what it started, as invariant 8 requires. Record the identifier of every process you start, so that you can end it yourself and nobody has to guess.

## Shared Notes

Where sessions share a memory or notes store, write durable facts only, and read its index before adding an entry another session may already have written.
