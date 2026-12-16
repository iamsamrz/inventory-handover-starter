"""Validate proposed handover policies and summarize their changes from the PR base."""

import os
import subprocess
from html import escape
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


def read_base_policy(base, path, validate):
    entry = subprocess.check_output(["git", "ls-tree", base, "--", str(path)])
    if not entry:
        return {}
    content = subprocess.check_output(["git", "show", f"{base}:{path}"])
    with TemporaryDirectory() as directory:
        snapshot = Path(directory) / path.name
        snapshot.write_bytes(content)
        return validate(snapshot)


def approval_rows(policy):
    return {
        (entry["site_id"], kind, entry.get("previous_owner", ""), entry.get("owner", ""))
        for kind, entries in policy.items()
        for entry in entries
    }


def scope_rows(policy):
    return {(site, kind) for site, kinds in policy.items() for kind in kinds}


def markdown_cell(value):
    special = str.maketrans({char: f"&#{ord(char)};" for char in "|[]*_~`\\#"})
    return escape(" ".join(value.splitlines())).translate(special)


def summarize_changes(summary, columns, previous, proposed):
    added = proposed - previous
    removed = previous - proposed
    if not (added or removed):
        summary.append("No changes.")
        return
    summary.extend([
        "| " + " | ".join(("Change", *columns)) + " |",
        "| " + " | ".join(["---"] * (len(columns) + 1)) + " |",
    ])
    for change, rows in (("Added", added), ("Removed", removed)):
        for row in sorted(rows):
            cells = [change, *(markdown_cell(value) or "—" for value in row)]
            summary.append("| " + " | ".join(cells) + " |")


def main():
    validator = run_path(".handover-validator/validate_inventory.py")
    base = os.environ["BASE_SHA"]
    strict_scope = os.environ.get("STRICT_SCOPE") == "true"
    mode = "Strict" if strict_scope else "Warn"
    summary = ["## Handover policy changes", "", f"Scope mode: **{mode}**", ""]
    policies = (
        ("expected-changes.json", "read_expected_changes", "Exact approvals", approval_rows,
         ("Site ID", "Change type", "Previous owner", "Proposed owner")),
        ("approval-scope.json", "read_approval_scope", "Scope permissions", scope_rows,
         ("Site ID", "Change type")),
    )
    proposed_policies = {}
    base_policies = {}
    for filename, reader, title, rows, columns in policies:
        path = Path("inventory") / filename
        validate = validator[reader]
        if not path.is_file() or path.is_symlink() or path.parent.is_symlink():
            raise SystemExit(f"{path}: expected a regular policy file")
        try:
            proposed = validate(path)
        except (OSError, ValueError) as error:
            raise SystemExit(f"{path}: {error}") from None
        print(f"{path}: valid")
        proposed_policies[filename] = proposed

        summary.extend([f"### {title}", ""])
        try:
            previous = read_base_policy(base, path, validate)
        except (OSError, ValueError):
            summary.append("The base policy is invalid, so a change summary is unavailable.")
        else:
            base_policies[filename] = previous
            summarize_changes(summary, columns, rows(previous), rows(proposed))
        summary.append("")

    approvals = approval_rows(proposed_policies["expected-changes.json"])
    scope = scope_rows(proposed_policies["approval-scope.json"])
    approved_permissions = {(site, kind) for site, kind, _, _ in approvals}
    mismatches = sorted(approved_permissions - scope)
    summary.extend(["### Policy consistency", ""])
    if mismatches:
        summary.extend([
            "These exact approvals need a corresponding scope permission.",
            "",
            "| Site ID | Change type missing from scope |",
            "| --- | --- |",
        ])
        for site, kind in mismatches:
            summary.append(f"| {markdown_cell(site)} | {markdown_cell(kind)} |")
    else:
        summary.append("Every exact approval is covered by the scope.")

    extra_permissions = []
    if "approval-scope.json" in base_policies or strict_scope:
        base_scope = scope_rows(base_policies.get("approval-scope.json", {}))
        extra_permissions = sorted(scope - base_scope - approved_permissions)
        if extra_permissions:
            if not strict_scope:
                print("::warning title=Handover least privilege::New scope permissions have no matching exact approval. See the policy summary.")
            heading = "Least-privilege violation" if strict_scope else "Least-privilege warning"
            summary.extend([
                "",
                f"### {heading}",
                "",
                "These newly allowed change types have no matching exact approval.",
                "",
                "| Site ID | Newly allowed change type |",
                "| --- | --- |",
            ])
            for site, kind in extra_permissions:
                summary.append(f"| {markdown_cell(site)} | {markdown_cell(kind)} |")
    else:
        summary.extend(["", "Least-privilege comparison skipped because the base scope is invalid."])

    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as destination:
        destination.write("\n".join(summary) + "\n")
    if mismatches:
        raise SystemExit("Policy consistency check failed: exact approvals are missing scope permissions.")
    if strict_scope and extra_permissions:
        raise SystemExit("Strict scope check failed: new scope permissions are missing exact approvals.")


if __name__ == "__main__":
    main()
