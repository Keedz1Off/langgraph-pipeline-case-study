"""Inventory real Python source and require decisions for changed source units.

This is an admission check, not a vulnerability detector. An unchanged baseline
is not a claim that every source unit has security-test coverage.
"""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile


def sha(value):
    return hashlib.sha256(value).hexdigest()


def units(path, raw):
    tree = ast.parse(raw.decode("utf-8-sig"), filename=path)
    found = {}

    def visit(body, prefix=""):
        declarations = []
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbol = prefix + node.name
                # The full AST includes decorators, defaults and nested code.
                key = path + "::" + symbol
                raw_node = ast.dump(node, include_attributes=False).encode()
                # Repeated @overload declarations share a symbol. Hash all of
                # them in order instead of silently retaining only the last.
                found[key] = sha(found.get(key, "").encode() + raw_node)
                if isinstance(node, ast.ClassDef):
                    visit(node.body, symbol + ".")
            else:
                declarations.append(node)
        found[path + "::" + prefix + "<module>"] = sha(
            ast.dump(ast.Module(body=declarations, type_ignores=[]), include_attributes=False).encode()
        )

    visit(tree.body)
    # Definition order and decorator side effects can be meaningful even when
    # individual function bodies did not change. Preserve the whole module AST.
    found[path + "::<module>"] = sha(ast.dump(tree, include_attributes=False).encode())
    return found


def inventory(files):
    result, errors, digests = {}, [], {}
    for path, raw in sorted(files.items()):
        digests[path] = sha(raw)
        try:
            result.update(units(path, raw))
        except (UnicodeError, SyntaxError) as error:
            errors.append({"path": path, "error": str(error)})
    return {"units": result, "files": digests, "parse_errors": errors}


def tracked_python(root, roots):
    names = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z", "--", *roots]
    ).decode().split("\0")
    paths = {name for name in names if name.endswith(".py")}
    # New untracked production code also needs a decision; ignored caches do not.
    added = subprocess.check_output([
        "git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "-z", "--", *roots
    ]).decode().split("\0")
    paths.update(name for name in added if name.endswith(".py"))
    # A new module must not evade review by adding it to .gitignore.
    for prefix in roots:
        directory = root / prefix
        for path in directory.rglob("*.py"):
            if "__pycache__" in path.parts:
                continue
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise ValueError(f"Source path escapes the target: {path}")
            paths.add(path.relative_to(root).as_posix())
    return {name: (root / name).read_bytes() for name in sorted(paths) if (root / name).is_file()}


def baseline_python(root, revision, roots):
    existing = subprocess.check_output([
        "git", "-C", str(root), "ls-tree", "--name-only", revision, "--", *roots
    ], text=True).splitlines()
    if not existing:
        return {}
    archive = subprocess.check_output([
        "git", "-C", str(root), "archive", "--format=zip", revision, "--", *existing
    ])
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        return {name: files.read(name) for name in files.namelist() if name.endswith(".py")}


def review(before, after, decisions, scenarios, previous_scenarios=None,
           matrices=None, previous_matrices=None):
    errors = list(before["parse_errors"]) + list(after["parse_errors"])
    changes = []
    old, new = before["units"], after["units"]
    changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    # This is an append-only versioned journal. Historical records for
    # unchanged code do not approve anything and do not break later CI runs.
    by_unit = {}
    for item in decisions:
        by_unit.setdefault(item["unit"], []).append(item)
    for key in sorted(changed):
        entry = {"unit": key, "before": old.get(key), "after": new.get(key)}
        candidates=by_unit.get(key, [])
        matches=[item for item in candidates if item.get("before")==entry["before"] and item.get("after")==entry["after"]]
        decision=matches[0] if len(matches)==1 else None
        reason = None
        if len(matches)>1:
            reason = "Duplicate decisions for the current before/after source hashes"
        elif not candidates:
            reason = "No coverage decision for the changed source unit"
        elif not matches:
            reason = "Decision does not match the current before/after source hashes"
        elif not decision.get("reason", "").strip():
            reason = "A substantive decision reason is required"
        elif decision.get("decision") not in {"existing_rule", "add_variant", "new_matrix", "not_security"}:
            reason = "Unknown coverage decision"
        elif decision["decision"] != "not_security":
            refs = decision.get("scenarios", [])
            if not refs or not set(refs) <= set(scenarios):
                reason = "Missing or unknown executable scenario references"
            elif decision["decision"] in {"add_variant", "new_matrix"}:
                if previous_scenarios is None:
                    reason = "A previous catalog is required to verify a new scenario"
                elif not set(refs) - set(previous_scenarios):
                    reason = "New-coverage decisions must reference a new scenario, not rename an old decision"
                elif decision["decision"] == "new_matrix":
                    matrix = decision.get("matrix")
                    if matrices is None or previous_matrices is None or matrix not in matrices or matrix in previous_matrices:
                        reason = "new_matrix must identify an actually new matrix relative to the base catalog"
        entry.update(status="REVIEW_REQUIRED" if reason else "ACCOUNTED", reason=reason,
                     decision=decision)
        changes.append(entry)
    return {
        "status": "REVIEW_REQUIRED" if errors or any(c["status"] == "REVIEW_REQUIRED" for c in changes) else "ACCOUNTED",
        "meaning": "Changed-source admission only; ACCOUNTED is not a behavior PASS or complete audit",
        "file_count": len(after["files"]), "unit_count": len(new),
        "changes": changes, "errors": errors,
        "inventory": after,
        "historical_records_not_used": sum(item["unit"] not in changed for item in decisions),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--base", required=True, help="Trusted baseline commit of the target repository")
    parser.add_argument("--roots", nargs="+", required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--base-catalog", type=Path)
    parser.add_argument("--decisions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    scenarios = {s["id"] for m in catalog["matrices"] for s in m["scenarios"]}
    result = review(
        inventory(baseline_python(args.target, args.base, args.roots)),
        inventory(tracked_python(args.target, args.roots)),
        json.loads(args.decisions.read_text(encoding="utf-8"))["decisions"], scenarios,
        {s["id"] for m in json.loads(args.base_catalog.read_text(encoding="utf-8"))["matrices"] for s in m["scenarios"]}
        if args.base_catalog else None,
        {m["id"] for m in catalog["matrices"]},
        {m["id"] for m in json.loads(args.base_catalog.read_text(encoding="utf-8"))["matrices"]}
        if args.base_catalog else None,
    )
    result["baseline_commit"] = args.base
    result["target_commit"] = subprocess.check_output(
        ["git", "-C", str(args.target), "rev-parse", "HEAD"], text=True
    ).strip()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['status']}: {result['file_count']} files, {result['unit_count']} units, {len(result['changes'])} changed")
    return 0 if result["status"] == "ACCOUNTED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
