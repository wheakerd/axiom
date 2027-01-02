# Release Documentation And Evidence

A maintainer releases a change by pushing a release candidate tag. CI checks the tagged commit, builds the versioned installed tree on the `preview` branch, and publishes an immutable GitHub prerelease with its notes and evidence; GitHub Latest does not change. Every day at 00:00 UTC, the promotion workflow makes stable each version whose last candidate has had no newer candidate of that version for seven days, with the exceptions that [Stable Promotion](#stable-promotion) lists: it tags that candidate's commit, builds the stable installed tree on the `release` branch, and publishes the immutable Release that becomes GitHub Latest. This page describes the procedure, what CI does, the notes and assets a Release carries, and recovery. Existing tags, Releases, assets, and attestations remain unchanged.

## Responsibility Map

| Surface | Audience | It answers | Source |
| --- | --- | --- | --- |
| Release candidate tag `vX.Y.Z-rc.N` | Everyone | Which `main` commit is that candidate | Pushed by a maintainer; the candidate's only source |
| Stable tag `vX.Y.Z` | Everyone | Which `main` commit is that stable version | Created only by the promotion, on the commit of the promoted candidate |
| GitHub Release body | Users and integrators | What changed, behavioral impact, required action | A candidate's tag message; for a stable version, the messages of its candidates |
| `preview` branch | Hosts that install the preview channel | The installed tree of every published candidate | One GitHub-signed commit per candidate, made by the Release workflow |
| `release` branch | Hosts that install the default channel | The installed tree of every stable version | One GitHub-signed commit per stable version, made by the promotion workflow |
| Release assets | Auditors | The exact installed files, the release subject, and what was verified | Built and attached by the workflows and the publisher |

No surface grants commit, tag, Release, asset-upload, publication, or Latest authority.

## Cut A Release

1. Merge the change to `main` through the normal signed pull request, and wait until `repository-guards`, `unit-and-integration-tests`, `hook-runtime-gate`, and `Verify signed main history` have passed on the merge commit.
2. Classify the change with [Runtime Identity](../runtime-identity.md#classify-a-change). A repository-only change creates no tag.
3. Choose the candidate tag. A change that fixes or completes the unreleased content of the highest core takes that core's next unused `rc.N`; any other change, including an independent one, opens the immediate patch, minor, or major successor of the highest core, chosen by the [Version Increment](../runtime-identity.md#version-increment) table, with `rc.1`. The highest core is the highest `X.Y.Z` among all release tags, stable and candidate; a core that already has a stable tag takes no further candidate.
4. Write the release notes to `notes.md`, use that file as the message of a signed annotated tag on that commit, and push the tag:

   ```bash
   git tag -s --cleanup=whitespace vX.Y.Z-rc.N -F notes.md <commit>
   git push origin vX.Y.Z-rc.N
   ```

   `--cleanup=whitespace` is what lets the notes arrive whole: without it Git reads a line that begins with `#`, such as a Markdown heading or a leading Issue number, as a comment and leaves it out of the tag, and a pushed tag is never replaced. A lightweight tag on a GitHub-signed commit also releases; its notes are then the commit's full message.

The [Release workflow](../../../.github/workflows/release.yml) starts on the tag push. Watch its run; its job summary names the prerelease, the tagged commit, the `preview` commit, the installed tree, the zip digest, and the runtime digest.

Do not push a stable tag `vX.Y.Z`. The Release workflow refuses one before any write, because stable tags come only from the promotion. The refused tag stays: a later promotion adopts it only when it points at the last candidate of its core and no Release or Draft uses it; otherwise that core is never promoted, and work continues on a successor core.

Write the notes for users: what changed, its behavioral impact, and the required action, saying `None` when users need do nothing. Name the startup gate and every skill or Hook whose installed text the release changes, and say when the gate is unchanged: a stable Release shows its candidates' notes together, and a reader takes silence in one of them for no change. Inside the notes use headings of level three or lower, or none: a stable Release body places each candidate's notes under a level-two heading that names its tag. When a release retires a feature, command, configuration, or procedure, say so and name the replacement, and remove the retired active entry points, configuration, and instructions in the same change; a notice alone does not complete a removal. Case-level results, commit and tree IDs, timing, and workflow internals belong in the pull request or its Issue.

## What CI Does

### Release Candidates

The Release workflow runs [`.ci/scripts/release.py run`](../../../.ci/scripts/release.py) on the tag. Before any write, it requires every gate that [Repository Governance](../repository-governance.md#release-workflow) lists: the tag name, the commit's place on `main` and its GitHub-made signature, the required checks, the candidate order, a runtime digest that differs from the newest published release of either kind, an absent Release, a `preview` branch of the expected shape with an older version, and the repository checks on the stamped tree. A candidate's core must be above every stable tag, so a core that a promotion has tagged takes no further candidate. A candidate tag whose release failed still uses its number.

It then writes, in order:

1. one commit on `preview`, made with the GraphQL `createCommitOnBranch` mutation and `GITHUB_TOKEN`, so GitHub signs it. Its tree is exactly the tagged `plugin/` directory with `"version": "X.Y.Z-rc.N"` inserted after `name` in both plugin manifests, `LICENSE`, and the two catalogs generated from the tagged commit's catalogs, which name the marketplace `axiom-preview` and select `ref` `preview`. Its parent is the previous `preview` commit. When the branch does not exist, the workflow first creates it at `main`'s root commit `fb86eb61e8161642c627bcce84c214730634b570`, whose tree holds only `LICENSE`;
2. the Draft of a prerelease at the tag, with the notes and the plugin zip;
3. the [immutable publisher](../../../.github/workflows/publish-immutable-release.yml) run, which derives the release subject on its own from the tag, checks the Draft's zip against the zip it rebuilds, adds the evidence asset, and publishes the Draft as an immutable prerelease with `make_latest=false`, checking that the Latest Release ID is the same before and after; and
4. the `Verify release branch commit` check, which for a candidate tag verifies the `preview` head, and the `Observe published immutable release` check.

### Stable Promotion

The [promotion workflow](../../../.github/workflows/promote-stable-release.yml) runs [`.ci/scripts/release.py promote`](../../../.ci/scripts/release.py) every day at 00:00 UTC. Its boundary is the most recent 00:00 UTC at or before the run starts, so a run that GitHub delays keeps its day's boundary. A core qualifies when it is above GitHub Latest's version, its last candidate tag has a published prerelease, and that prerelease was published at or before the boundary minus seven days. The run promotes every qualifying core, from the lowest to the highest, and reads the state again before each one, so each becomes a stable Release in turn and GitHub Latest ends at the highest. When no core qualifies, which includes the case where the newest candidate is already stable, it publishes nothing and says why in its job summary. When a qualifying candidate's runtime digest equals Latest's, the run creates no tag for that core, publishes nothing for it, says so in its job summary, and goes on to the next core.

For each core, every gate that does not need the stable tag runs before the first write: the candidate's published prerelease, the rule its commit carries, the runtime digest against Latest, the commit's place on `main` and its signature, the required checks, an absent Release, a `release` branch of the expected shape with an older version, and the repository checks on the stamped tree. Last, it reads the tags once more: a candidate tag of that core newer than the selected one, pushed since the selection, restarts the quiet period, so the run publishes nothing for that core and goes on to the next. It then writes, in order:

1. the lightweight stable tag `vX.Y.Z` on the candidate's commit, created with `GITHUB_TOKEN`. Such a tag starts no workflow, so the promotion runs the stable gates itself;
2. a `Verify created release tag` dispatch on the stable tag;
3. one GitHub-signed `createCommitOnBranch` commit on `release` whose tree is the tagged `plugin/` directory with `"version": "X.Y.Z"` stamped into both plugin manifests, plus `LICENSE`, and whose message ends with the line `Promotion-Boundary: <boundary>`, for example `Promotion-Boundary: 2027-01-12T00:00:00Z`;
4. the Draft at the stable tag, with the notes and the plugin zip;
5. the immutable publisher run, which reads the boundary from that `release` commit, checks that it is 00:00 UTC of a day not after the run, derives the qualifying cores again at that boundary with the same rule, taking the previous stable version as its floor, and requires this tag's core to be among them and the tag to point at the commit of that core's last candidate, without checking the order among qualifying cores, which is the promotion run's, then adds the evidence asset and publishes the Draft as the immutable Latest Release with `make_latest=true`; and
6. the `Verify release branch commit` and `Observe published immutable release` checks.

A failure stops the run. The cores above the failed one wait until a later run has published it, so no version is promoted past a lower one that can still be published. A core can never be promoted when its stable tag points at another commit or a Release already uses that tag: the run reports it in its job summary, promotes the cores above it, and then fails, and every run does so while that core is above GitHub Latest. The job summary closes whenever a run ends, failed or not, and not when the runner cancels the job, as at its time limit. It holds the promotions the run completed, the qualifying cores it published nothing for and why, and the cores that still wait; after a failure it also names the failure, the core the run stopped at, and the qualifying cores it did not reach. A promotion is completed when its publication and both observations succeeded, so the state of a core the run stopped at is read from GitHub, not from the summary.

The publisher of a stable version runs at that version's tagged commit, so a candidate is promoted under the rule its commit carries. A tree declares its rule as `PROMOTION_RULE` in [`.ci/validation/release.py`](../../../.ci/validation/release.py), and the promotion reads it from the candidate's commit before any write; a rule it cannot read or does not apply stops the run. A candidate whose commit carries no declaration is under the earlier weekly rule: it is promoted at the most recent Monday 00:00 UTC boundary at or before the run, and only when its core is the highest qualifying core at that boundary. When the daily rule was introduced, the published candidates on such commits were `v0.34.0-rc.1` and `v0.35.0-rc.1`.

A core therefore gets no stable version of its own in four cases: its last candidate tag never gets a published prerelease; its last candidate carries the runtime digest of GitHub Latest; it can never be promoted; or its candidate carries the weekly rule and a higher core qualifies at the same weekly boundary. The next stable version carries its changes and its notes, as [Release Notes](#release-notes) describes.

The promotion never changes `preview`, so a host on the preview channel keeps its candidate until the next candidate.

Neither branch carries `.github/workflows/`, because `GITHUB_TOKEN` cannot be granted the `workflows` permission and GitHub refuses a token write that creates, changes, or deletes a file under `.github/workflows/`.

Check a stamped tree locally with `python3 -B .ci/check.py --release-version X.Y.Z` or `--release-version X.Y.Z-rc.N`; without the option the checks validate `main`, whose manifests declare no version.

## Release Notes

A candidate's Release body is the annotated tag's message when the tag is annotated, otherwise the tagged commit's full message. A trailing PGP or SSH signature block is removed, line endings become LF, and one final line links the comparison with the newest published release of either kind below it, `https://github.com/wheakerd/axiom/compare/vPREV...vX.Y.Z-rc.N`; the line is omitted when there is no previous release.

A stable version's Release body holds the notes of every candidate tag whose core lies above the previous stable version and at or below the promoted core, up to the promoted candidate, published or not, because a failed candidate's changes are in the stable tree. Each candidate's notes follow the candidate rule above without its comparison line, under a heading that names its tag, in version order. One final line links the comparison with the previous stable release, `https://github.com/wheakerd/axiom/compare/vPREV...vX.Y.Z`. Candidates of newer, unpromoted cores are left out, because their changes are not in the stable tree.

The workflows check only structure: the notes must be non-empty and within GitHub's 125,000-character limit.

## Release Assets And Evidence

Each Release carries two assets and GitHub's own release attestation:

- `axiom-<tag>-plugin.zip`, for example `axiom-vX.Y.Z-plugin.zip` or `axiom-vX.Y.Z-rc.N-plugin.zip`: the stamped `plugin/` tree, members relative to the plugin root, sorted, stored without compression, with the fixed timestamp 1980-01-01 00:00 and Unix mode 0644. Equal trees give byte-identical zips; the publisher rebuilds it from the tag and compares bytes.
- `axiom-<tag>-release-evidence-<sha256>.json`: written by the publisher after it validates the Draft, and the one record of the release's facts, each stated once. Evidence schema `4` holds in `subject` the version, tag, tag object, tagged commit and tree, the branch (`preview` for a candidate, which is published as a prerelease, or `release` for a stable version) with its commit and stamped tree, the zip name, SHA-256, and size, the previous release tag, the notes SHA-256, whether the commit was the first on its branch, and for a stable version the promotion boundary, the promoted candidate tag, and its candidate Release ID. `runtimeContract.digest` holds the runtime digest, `verification` names the four required checks and the validator, and `evidenceScope` states what the record covers. The evidence also uses the live branch commit, its parent, and the previous published release; the same subject and evidence format give the same bytes. Later releases read the digest from here; when an evidence asset records no digest, the workflows compute it with the same generator on that Release's tagged tree.

Verify a published Release and each downloaded asset with GitHub's attestation:

```bash
gh release verify vX.Y.Z --repo wheakerd/axiom
gh release verify-asset vX.Y.Z axiom-vX.Y.Z-plugin.zip --repo wheakerd/axiom
gh release verify-asset vX.Y.Z axiom-vX.Y.Z-release-evidence-<sha256>.json --repo wheakerd/axiom
```

The same commands verify a candidate with its tag `vX.Y.Z-rc.N`. The evidence asset describes the verification policy and artifact integrity; check results remain bound to their GitHub Actions runs.

## Marketplace Distribution

The default [marketplace](../../../.agents/plugins/marketplace.json) and the [Claude Code catalog](../../../.claude-plugin/marketplace.json) select the `release` branch of the same repository through a `git-subdir` source whose `path` is the installed plugin root, `./plugin` for Codex and `plugin` for Claude Code, so hosts install only that subtree. They therefore install stable versions only. Releases never edit these catalogs. A host sees a new version when it refreshes the marketplace; the client and user own refresh and automatic-update policy.

The `preview` tree carries its own two catalogs, generated from the tagged commit's catalogs, which name the marketplace `axiom-preview` and select `ref` `preview`. A host that registers the marketplace at the `preview` ref installs candidates; [Managing an Installation](../guides/managing-installation.md#preview-channel) gives the commands for both hosts.

To install one fixed version, select its commit on `release` or `preview` by `sha` in a catalog of your own; each commit names its tag in its message.

The Codex catalog format follows the official [marketplace source specification](https://developers.openai.com/plugins/build/plugins#marketplace-metadata), whose `git-subdir` plugin source takes `url`, `path`, and `ref` or `sha`. The Claude Code catalog format follows the official [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources), whose `git-subdir` plugin source takes `url`, `path`, `ref`, and `sha` and checks out only that subdirectory. Use each format's native fields; do not add an Axiom update channel or schedule to either plugin manifest.

## Recovery

Tags are never moved or deleted.

- **A candidate gate fails.** Nothing was written except the tag. Fix the cause on `main` if needed, then tag the next unused `rc.N`, or `rc.1` of a successor core; the failed tag stays without a Release and still uses its number.
- **The Release workflow fails after the `preview` commit.** The branch then holds that candidate without a Release, and preview hosts that refresh may install it. Tag the next candidate promptly; its `preview` commit supersedes the unreleased one.
- **The Release workflow fails after the prerelease is published.** The immutable prerelease stays published, and the promotion treats it like any other candidate. The failure can lie in the publisher's own checks after publication, in the check that the Release is final and immutable, in either observation, where a failed first observation leaves the second undispatched, or in the final check that GitHub Latest is unchanged. Read the failed run: when the publisher's checks did not finish, dispatch `Publish immutable release` on the tag, which performs final-only readback while `preview` still holds the tag's stamped tree; dispatch `Release signature guard` on the tag with `phase=release-branch` and with `phase=published-release` for each observation that did not run or did not finish; and tag the next candidate when the failure shows a defect in the release.
- **A scheduled promotion did not run or failed before its tag.** GitHub can delay a scheduled run, drop it under load, or disable a public repository's schedules after 60 days without activity. The next day's run applies the same rule; to promote sooner, dispatch `Promote stable release` on `main`. The dispatch computes the boundary the same way and applies the identical rule, so it promotes no candidate before the day on which the scheduled run would.
- **A promotion failed after its stable tag.** The next scheduled run or dispatch takes the lowest qualifying core first, which is this core, and promotes no higher core before it. It resumes only when the tag points at the candidate's commit, no Release or Draft uses the tag, and the `release` head is either the pre-promotion head or a GitHub-signed commit that holds exactly this tag's stamped tree; a resumed promotion that still has to write the `release` commit records its own run's boundary, and one that finds the commit written keeps the boundary that commit records. A Draft for the tag stops every run until it is recovered, as the next item describes. A stable tag that points at another commit, or a Release that already uses the tag, is never recovered: that core is passed over as [Stable Promotion](#stable-promotion) describes. Any other state stops the run without writing. A candidate under the weekly rule is not resumed once a higher core is the highest qualifying core at its weekly boundary: the run promotes that core instead, the earlier stable tag stays without a Release, and a `release` commit already written for it is superseded, although hosts that refreshed may have installed it.
- **The publisher fails while the Draft exists.** Dispatch `Publish immutable release` on the same tag after inspecting its run. It resumes the exact Draft or performs final-only readback, and it requires the tag's branch head, `preview` for a candidate and `release` for a stable version, to still hold that tag's tree; for a stable tag it reads the boundary from that `release` commit. If that is impossible, delete the Draft; for a candidate, tag the next candidate, and for a stable version the next promotion run stages the Draft again. A publisher run that a maintainer dispatches publishes the Release and nothing else: no workflow dispatches the failed run's two observations again, so dispatch `Release signature guard` on the same tag with `phase=release-branch` and with `phase=published-release` when those checks are wanted for that release.
- **GitHub publishes the Release without immutability.** The publisher deletes that exact mutable Release and fails; for a candidate, tag the next candidate.

A failure, unavailable result, or unexecuted check stays as it happened and is never relabeled by a later publication.

## Fix-Forward Boundary

Do not edit an immutable Release, move or recreate its tag, replace its assets, or rewrite historical evidence. If a published body or evidence design needs correction, document the discrepancy and apply the new contract to the next version.
