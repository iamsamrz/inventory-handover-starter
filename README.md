# Inventory Handover Starter

Try the Network Inventory Handover Check with fictional inventory snapshots and a reviewed approval file. The workflow compares the two CSVs and uploads a JSON report whether the approval check passes or fails.

[Marketplace action](https://github.com/marketplace/actions/network-inventory-handover-check) · [Open the live handover comparison](https://www.samzemeer.com/#handover-demo)

The demo opens in the Network Inventory Validator section of the portfolio with both fictional snapshots loaded. Select **Compare** to see the changes.

## What the ownership check covers

The starter compares baseline and proposed inventory CSVs by `site_id`. The `owner` column records the team responsible for each site in the inventory. For example, the sample transfers `demo-01` from Network Operations to Field Engineering. The workflow checks that the transfer, along with any site additions or removals, exactly matches the reviewed approval file.

The owner field represents ongoing responsibility. Temporary coverage, expiry dates, and device-level ownership are outside the sample's scope. The workflow validates the inventory records and produces a report.

## Try an unapproved owner change

1. Select **Use this template** to create your own repository. In **Actions**, run **Check inventory handover** on `main`. The supplied snapshots match the approval file, so the check passes.
2. On a new branch in your copy, edit [inventory/proposed.csv](inventory/proposed.csv). Change the owner of `demo-01` from `Field Engineering` to `Security Operations`. Keep [the reviewed approval file](inventory/expected-changes.json) as it is and open a pull request.
3. Open the failed workflow run. The approval check exits with code `3`. The summary shows **2 expected, 1 unexpected, and 1 missing** change.
4. Under **Artifacts**, download **handover-report** and open `handover-report.json`. The unexpected change is the transfer to Security Operations. The missing change is the approved transfer to Field Engineering.

The [workflow](.github/workflows/handover.yml) pins the action to the v1.9.0 release commit.

## Require the approval check in your copy

The public starter requires the `compare` job before a pull request can merge into `main`. Set up the same gate in your own repository after the workflow has run at least once.

1. Open **Settings → Rules → Rulesets** and create a **New branch ruleset**.
2. Set enforcement to **Active** and target `main`.
3. Enable **Require a pull request before merging** and **Require status checks to pass**. Add `compare` as a required check and save the ruleset.
4. Try the unapproved owner change above. GitHub blocks the merge while `compare` fails. Restore the approved owner and push again to see the check pass.

For availability and configuration details, see [GitHub's ruleset documentation](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository).

## Check a PR against base-branch approvals

Apply the `base-approved-handover` label to opt a pull request into the
**Check base-approved handover** workflow. It reads the baseline CSV,
expected changes, and approval scope from the exact base commit recorded
in the PR event and reads `inventory/proposed.csv` from the PR head.

Open a policy-only PR that changes just the approval JSON, the scope JSON,
or both. The regular handover check validates the policy files on that PR. Its Actions
summary lists added and removed exact approvals and scope permissions. It also lists any exact
approval missing its site and change type in the scope, and fails validation
until the approval and scope agree. Newly added scope permissions without an
exact approval appear as least-privilege warnings in the summary. These
warnings allow the policy check to pass.

Apply the `strict-handover-scope` label to a policy-only PR, or set the
repository Actions variable `HANDOVER_STRICT_SCOPE` to `true` to opt in for
every policy-only PR. In strict mode, newly granted permissions without a
matching exact approval fail the check and appear as least-privilege
violations. A missing scope permission for an exact approval fails in
either mode.
Any PR that also changes inventory runs the full comparison. Merge the
policy changes first, then open and label the proposed inventory PR. The included scope allows only
the three fictional changes already approved on the starter's default branch.
Find the uploaded JSON in the `base-approved-handover-report` artifact.

The check skips PRs without the label. Review changes to this workflow
separately and protect workflow changes with repository review rules if you
rely on it as a merge gate.
