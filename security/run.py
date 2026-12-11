"""Portable case runner: real source inventory, real pytest, fresh evidence.

Source review is incremental against the immutable case base. Bootstrap pins
are historical source identities, not an assertion that all code was audited.
No historical measurement is used to decide a test result.
"""
import argparse
from datetime import datetime, timezone
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
import signal
import platform
import importlib.metadata

from source_review import baseline_python, inventory, review, tracked_python

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = {
    "browser-use": "aa093a843da5edbf323c0b4145c9b6a0db3ecde8",
    "langgraph": "4c52e129eb1ab69a3da58b799f67929f77d81149",
    "genai": "8372d4a58becafa9e7d1e5263c7f064b42da9026",
    "fastapi": "f4bcfaba7c85be3c6332cc74a20819f586dcdbc6",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, stderr=subprocess.PIPE).strip()


def base_config(revision, current):
    if not revision:
        revision = git(ROOT, "rev-parse", "HEAD")
    try:
        return json.loads(git(ROOT, "show", revision + ":security/live.json")), revision, "previous case Git commit"
    except subprocess.CalledProcessError:
        # Reject invalid/missing Git bases rather than using mutable PR pins.
        git(ROOT, "cat-file", "-e", revision + "^{commit}")
        historical = {"subjects": [], "matrices": []}
        for item in current["subjects"]:
            old = dict(item)
            if item["id"] != "case":
                old["commit"] = BOOTSTRAP[item["id"]]
            historical["subjects"].append(old)
        return historical, revision, "first migration from explicit historical source pins; incomplete audit coverage stays visible"


def verdicts(catalog, cases, known):
    results, issues, mapped = [], [], set()
    for matrix in catalog:
        rows = []
        for scenario in matrix["scenarios"]:
            matches = [key for key, case in cases.items()
                       if any(fnmatch.fnmatchcase(key, p) or fnmatch.fnmatchcase(case["name"], p) for p in scenario["tests"])]
            mapped.update(matches)
            rows.append({"id": scenario["id"], "kind": scenario["kind"], "executed_tests": matches,
                         "status": "REVIEW" if not matches else "FAIL" if any(cases[k]["status"] == "FAIL" and not cases[k].get("accepted") for k in matches)
                         else "REVIEW" if any(cases[k]["status"] == "REVIEW" for k in matches)
                         else "KNOWN_FAIL" if any(cases[k].get("accepted") for k in matches) else "PASS"})
        if {s["kind"] for s in rows} != {"positive", "negative"}:
            issues.append("Missing positive/negative scenario: " + matrix["id"])
        status = next((value for value in ("FAIL", "REVIEW", "KNOWN_FAIL") if any(s["status"] == value for s in rows)), "PASS")
        if status in {"FAIL", "REVIEW"}:
            issues.append(matrix["id"] + ": " + status)
        results.append({"id": matrix["id"], "obligation": matrix["obligation"], "scope": matrix["scope"],
                        "status": status, "scenarios": rows})
    if set(cases) - mapped:
        issues.append("Executed tests not assigned to a scenario: " + ", ".join(sorted(set(cases) - mapped)))
    for key, case in cases.items():
        policy = next((k for k in known if fnmatch.fnmatchcase(case["name"], k["test"])), None)
        if policy and case["status"] == "PASS":
            # A reviewed intermittent observation need not fail every run.
            # The strict product assertion is unchanged; failing observations
            # still require the exact failure signature and fresh witness.
            intermittent = policy.get("passing_requires_review", True) is False
            if not intermittent or not (policy.get("review_reason") and policy.get("observation")):
                issues.append("Stale known failure is now passing: " + key)
        if case["status"] == "FAIL" and not case.get("accepted"):
            issues.append("New/changed raw failure: " + key)
        if case["status"] == "REVIEW":
            issues.append("Skipped/missing/error is not PASS: " + key)
    return results, issues


def accepts_observation(policy, run):
    witness = policy.get("observation")
    if not witness:
        return True
    def field(value, key):
        for part in key.split("."):
            value = value[int(part)] if isinstance(value, list) else value[part]
        return value
    for path in (run / "observations").glob(witness["glob"]):
        try:
            value=load(path)
            if witness.get("test_contains") and witness["test_contains"] not in value.get("test_id", ""):
                continue
            if all(field(value,k)==v for k,v in witness["fields"].items()):
                return True
        except (OSError,KeyError,IndexError,ValueError,TypeError):
            continue
    return False


def harness_snapshot():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for directory in ("runtime", "security", "lab", "regression") if (ROOT / directory).exists()
            for p in (ROOT / directory).rglob("*") if p.is_file()
            and p.suffix in {".py", ".json", ".patch", ".txt"} and "__pycache__" not in p.parts}


def collection_issues(cases, expected):
    actual = [c["name"] for c in cases.values()]
    if not expected or len(expected) != len(set(expected)):
        return ["Missing or duplicate reviewed test collection"]
    issues = []
    if len(actual) != len(set(actual)):
        issues.append("Duplicate collected test name")
    if set(expected) - set(actual):
        issues.append("Reviewed tests missing: " + ", ".join(sorted(set(expected) - set(actual))))
    if set(actual) - set(expected):
        issues.append("Test collection changed; review new tests: " + ", ".join(sorted(set(actual) - set(expected))))
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", action="append", default=[], help="id=complete checkout path")
    parser.add_argument("--review-base")
    parser.add_argument("--variant", default="current")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    harness_before = harness_snapshot()
    config = load(ROOT / "security/live.json")
    if args.variant=="current" and args.variant not in config.get("variants",["current"]):
        args.variant=config["default_variant"]
    if args.variant not in config.get("variants", ["current"]):
        raise SystemExit("Unknown variant")
    targets = {"case": ROOT}
    targets.update({key: Path(value).resolve() for key, value in (x.split("=", 1) for x in args.target)})
    run = args.output.resolve() / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    problems, sources, snapshots = [], {}, {}
    try:
        old, base_sha, base_kind = base_config(args.review_base, config)
    except Exception as error:
        old, base_sha, base_kind = {"subjects": [], "matrices": []}, args.review_base, "UNAVAILABLE"
        problems.append("Immutable source baseline unavailable: " + str(error))
    old_subjects = {s["id"]: s for s in old["subjects"]}
    scenarios = {s["id"] for m in config["matrices"] for s in m["scenarios"]}
    before_scenarios = {s["id"] for m in old["matrices"] for s in m["scenarios"]}
    decisions = load(ROOT / "security/decisions.json").get(args.variant, {})
    for subject in config["subjects"]:
        key = subject["id"]
        try:
            target, previous = targets[key], old_subjects[key]
            roots = sorted(set(subject["roots"]) | set(previous["roots"]))
            previous_revision = base_sha if key == "case" else previous["commit"]
            current = inventory(tracked_python(target, roots))
            snapshots[key] = current
            data = review(inventory(baseline_python(target, previous_revision, roots)), current,
                          decisions.get(key, []), scenarios, before_scenarios,
                          {m["id"] for m in config["matrices"]}, {m["id"] for m in old["matrices"]})
            data.update(commit=git(target, "rev-parse", "HEAD"), baseline=previous_revision,
                        unbound_notice="Unchanged/inventoried code is not automatically reviewed or tested. Read measured coverage and source bindings.")
            if key != "case" and data["commit"] != subject["commit"]:
                problems.append("Unexpected target commit: " + key)
            if not set(previous["roots"]) <= set(subject["roots"]):
                problems.append("Source scope narrowed: " + key)
            if key != "case" and subject["repository"].rstrip("/") != previous["repository"].rstrip("/"):
                problems.append("Target repository changed; explicit separate review required: " + key)
            if data["status"] != "ACCOUNTED":
                problems.append("Source decisions required: " + key)
            sources[key] = data
        except Exception as error:
            problems.append("Source review error: " + key + ": " + str(error))
    for matrix in config["matrices"]:
        for ref in matrix.get("source_refs",[]):
            key,unit=ref.split(":",1)
            if key not in sources or unit not in sources[key]["inventory"]["units"]:
                problems.append("Missing matrix/source binding: " + ref)
    for key,data in sources.items():
        bound={ref.split(":",1)[1] for matrix in config["matrices"] for ref in matrix.get("source_refs",[]) if ref.startswith(key+":")}
        data["matrix_bound_units"]=sorted(bound)
        data["unbound_units"]=sorted(set(data["inventory"]["units"])-bound)
    save(run / "source-review.json", sources)
    values = {**{k: str(v) for k, v in targets.items()}, "results": str(run), "root": str(ROOT)}
    env = os.environ.copy()
    env.update({k: v.format_map(values) for k, v in config.get("environment", {}).items()})
    env.update(MATRIX_RESULTS=str(run / "observations"), PYTHONDONTWRITEBYTECODE="1",
               LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false", COVERAGE_FILE=str(run / ".coverage"),
               PYTHONUTF8="1",PYTHONIOENCODING="utf-8",PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    for key, value in targets.items():
        env["MATRIX_TARGET_" + key.upper().replace("-", "_")] = str(value)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "security"), str(ROOT),
        *[p.format_map(values) for p in config.get("python_paths", [])], env.get("PYTHONPATH", "")])
    coverage_sources = [x.format_map(values) for x in config["coverage_sources"]]
    command = [sys.executable, "-m", "coverage", "run", "--branch", "--source=" + ",".join(coverage_sources),
               "-m", "pytest", "-p", "no:cacheprovider", *config.get("pytest_args", []),
               *config["tests"], "-q", "--tb=short", "--junitxml=" + str(run / "junit.xml")]
    process=subprocess.Popen(command,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             start_new_session=os.name!="nt")
    try:
        stdout,stderr=process.communicate(timeout=config.get("timeout",360))
        code=process.returncode
    except subprocess.TimeoutExpired:
        # Stop only this runner's newly created process tree, including owned
        # browser/MCP children. Never enumerate or kill unrelated user apps.
        if os.name=="nt":
            subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],capture_output=True,check=False)
        else:
            os.killpg(process.pid,signal.SIGKILL)
        stdout,stderr=process.communicate(timeout=10)
        code=124
    (run / "checks.log").write_bytes(stdout+stderr)
    cases = {}
    known = config.get("known_failures", {}).get(args.variant, [])
    try:
        document = ET.parse(run / "junit.xml")
        for entry in document.iter("testcase"):
            key = entry.attrib.get("classname", "") + "::" + entry.attrib["name"]
            fail, error, skip = entry.find("failure"), entry.find("error"), entry.find("skipped")
            message = fail.attrib.get("message", "") if fail is not None else error.attrib.get("message", "") if error is not None else ""
            status = "REVIEW" if error is not None or skip is not None else "FAIL" if fail is not None else "PASS"
            if key in cases:
                problems.append("Duplicate result: " + key)
            policy = next((p for p in known if fnmatch.fnmatchcase(entry.attrib["name"], p["test"])), None)
            cases[key] = {"name": entry.attrib["name"], "status": status, "message": message,
                          "accepted": status == "FAIL" and bool(policy) and policy["message"] in message and accepts_observation(policy,run)}
        if not cases:
            problems.append("Zero executed tests")
    except (OSError, ET.ParseError, KeyError) as error:
        problems.append("No valid fresh JUnit: " + str(error))
    if code not in {0, 1} or (code == 1 and not any(c["status"] in {"FAIL", "REVIEW"} for c in cases.values())):
        problems.append("Runner/collection failed, exit " + str(code))
    matrices, issues = verdicts(config["matrices"], cases, known)
    problems.extend(issues)
    problems.extend(collection_issues(cases, config.get("expected_test_names", [])))
    for subject in config["subjects"]:
        key = subject["id"]
        if key in snapshots and inventory(tracked_python(targets[key], subject["roots"])) != snapshots[key]:
            problems.append("Sources changed during run: " + key)
    coverage = {}
    try:
        covered = subprocess.run([sys.executable, "-m", "coverage", "json", "-o", str(run / "coverage.json")], cwd=ROOT,
                                 env=env, capture_output=True, timeout=120)
        if covered.returncode:
            problems.append("Coverage report unavailable")
        else:
            totals = load(run / "coverage.json")["totals"]
            coverage = {"line_percent": round(100 * totals["covered_lines"] / max(1, totals["num_statements"]), 2),
                        "branch_percent": round(100 * totals["covered_branches"] / max(1, totals["num_branches"]), 2)}
    except subprocess.TimeoutExpired:
        problems.append("Coverage report timed out")
    if args.strict and any(c["accepted"] for c in cases.values()):
        problems.append("Strict policy rejects known failures too")
    if harness_snapshot() != harness_before:
        problems.append("Harness or policy changed during execution")
    report = {"status": "REVIEW_OR_FAIL" if problems else "KNOWN_FAIL" if any(c["accepted"] for c in cases.values()) else "PASS",
              "variant": args.variant, "gate_exit": int(bool(problems)), "problems": sorted(set(problems)),
              "created_utc": datetime.now(timezone.utc).isoformat(), "executed_tests": len(cases),
              "raw_failed": sum(c["status"] == "FAIL" for c in cases.values()), "tests": cases, "matrices": matrices,
              "known_failure_policy": known,
              "baseline_origin": base_kind, "base_sha": base_sha,
              "source_files": sum(s["file_count"] for s in sources.values()), "scope": config["scope"],
              "coverage": coverage,
              "environment": {"python": sys.version, "platform": platform.platform(),
                              "packages": {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()}},
              "coverage_notice": "A complete source inventory is not complete test or security coverage. Unexecuted paths remain unproven.",
              "harness_sha256": harness_before}
    save(run / "report.json", report)
    save(args.output.resolve() / "latest.json", {"run": str(run), "status": report["status"], "gate_exit": report["gate_exit"]})
    lines = ["# Fresh " + config["name"] + " run", "", report["status"], "",
             f"{len(cases)} executed tests; {report['raw_failed']} raw failures. {report['source_files']} inventoried source files.", "",
             f"Measured line/branch coverage: {coverage}.", "", config["scope"], ""]
    lines += [f"- {m['id']}: **{m['status']}** — {m['scope']}" for m in matrices]
    lines += ["", report["coverage_notice"], ""] + ["- " + p for p in report["problems"]]
    (run / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{report['status']}: {len(cases)} tests / {report['raw_failed']} raw failures. {run / 'report.md'}", flush=True)
    for problem in report["problems"]:
        print(problem, flush=True)
    return report["gate_exit"]


if __name__ == "__main__":
    raise SystemExit(main())
