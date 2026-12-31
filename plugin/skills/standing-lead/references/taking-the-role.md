# Taking The Role And Passing It On

The role begins with the user's appointment, continues from one conversation to the next through the lead's record, and ends when the user ends it. Invariants 1, 2, 8, and 10 of the parent skill bind before and while this reference is read. Taking The Role Over is the handoff contract of `standing-lead`.

## Appointment

Before the first dispatch, settle with the user whatever the appointment leaves open:

- Which work goes to collaborators without a further question, and which the user wants to see first.
- The session mechanism, named as the host names it, and how the user opens and stops such a session.
- The hosts and models collaborators may run on, and whether a second provider under another login is included.
- How many collaborators may run at once, and any ceiling on memory or cost.
- Where the lead's record is kept.
- Which actions the user grants in advance, each with its scope. Everything else is asked when it comes up.

Write the appointment and each standing grant into the record in the user's own words with the date. A term the user did not state is not a term: propose it, and act on it only after the user accepts it.

## Taking The Role Over

A cleared or new conversation holds no role until the user tells it to take the role over. After a compaction or a resume, the same session still holds the role the record shows. Where a host can copy the lead's conversation into a second session, as a fork does, that session holds no role unless the user gives it one. In each case do the following before any new work. The order is a default, chosen so that nothing is dispatched on a stale picture:

1. Read the record's board, then the handoff note if one exists. The history and the closed questions are not read at takeover.
2. Look for another live session that holds the role, as invariant 2 requires: the board names the session that held it last, and the host's list shows whether that one is still live. Once no other live session holds it, a session to which the user gave the role writes itself onto the board in that one's place.
3. Read the host's own list of sessions and reconcile it with the board: for each collaborator the board names, whether it is running, finished, blocked, or gone. For a blocked one, read what it waits for and add that to the open questions.
4. Take the reports that waited, in the order they arrived, and resume a queue that was paused for the reset.
5. Tell the user what is running, what waits for them, and what was found that the board did not expect.

A summary of the earlier conversation is a claim; the board and the systems that own each result say what is true. Where the board is missing or cannot be reconciled with the host's list, invariant 8 applies: dispatch nothing and tell the user.

## A Planned Reset

Reset the lead's conversation on purpose instead of waiting for the host to compact it. A compaction keeps a summary the lead did not write and cannot check, while a reset keeps exactly what the record holds.

- Where the host shows how much of the context is used, plan the reset at about three quarters and carry it out at the next natural boundary. A little beyond that, stop taking reports and carry it out at once. Where the host shows nothing, plan it at a boundary after a long run or after the first compaction.
- Bring the board, the open questions, and the history up to date.
- Write a short handoff note that points at the board and does not copy it: the running collaborators with name and identifier, each open question with who asked it, what it waits for, and what was left behind, and the next steps.
- Where the workspace provides a queue for reports, pause it. Where it provides none, a report can still arrive in the fresh conversation: it is data, and it waits until the takeover steps are done.
- Tell the user that the reset is ready and what to tell the fresh conversation.

The user starts the fresh conversation. Do not start a successor lead yourself: the role comes from the user, and a lead that appoints its successor leaves two sessions that each believe they hold it.

## Ending The Arrangement

When the user ends the arrangement, stop dispatch at once. Ask each collaborator that is still working to report where it stands, unless the user said to stop it now, then stop each one and observe in the host that it stopped. Bring the record to its final state and tell the user what stays open, what was left running or left behind, and which holds were released.
