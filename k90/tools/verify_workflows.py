#!/usr/bin/env python3
"""Static verifier for GKI_FinaSU GitHub Actions workflows.

Checks (no network, no Actions):
  1. every .github/workflows/*.yml parses as YAML;
  2. every job step `run:` script passes `bash -n`;
  3. workflow_call inputs referenced as `inputs.<name>` in build.yml exist;
  4. every `uses: ./.github/workflows/<x>.yml` target exists and the `with:`
     keys are declared in that reusable workflow's workflow_call inputs;
  5. jobs that call a reusable workflow declare the needed inputs
     (required: true without default) in `with:`;
  6. workflow_dispatch inputs referenced as `inputs.<name>` exist;
  7. all steps with a `run:` block using ${{ ... }} have no obvious typos of
     `steps.<id>` (id must exist in the same job).
Exit code 0 = all checks pass.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "/root/workspace/GKI_FinaSU")
WF_DIR = ROOT / ".github" / "workflows"
errors = []
warnings = []


def err(msg):
    errors.append(msg)
    print(f"ERROR: {msg}")


def warn(msg):
    warnings.append(msg)
    print(f"WARN : {msg}")


def load(path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        err(f"{path.name}: YAML parse failed: {e}")
        return None


def on_block(doc):
    # PyYAML parses unquoted `on:` as boolean True
    return doc.get("on", doc.get(True, {})) or {}


def declared_inputs(doc, trigger):
    on = on_block(doc)
    blk = on.get(trigger) or {}
    if isinstance(blk, bool):
        return {}
    return blk.get("inputs") or {}


def step_scripts(doc):
    for job_name, job in (doc.get("jobs") or {}).items():
        for idx, step in enumerate(job.get("steps") or []):
            if isinstance(step, dict) and isinstance(step.get("run"), str):
                yield job_name, idx, step.get("name", f"step{idx}"), step["run"]


def check_yaml_and_bash():
    docs = {}
    for path in sorted(WF_DIR.glob("*.yml")):
        doc = load(path)
        if doc is None:
            continue
        docs[path.name] = doc
        for job_name, idx, name, script in step_scripts(doc):
            with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
                f.write(script)
                tmp = f.name
            r = subprocess.run(["bash", "-n", tmp], capture_output=True, text=True)
            Path(tmp).unlink(missing_ok=True)
            if r.returncode != 0:
                err(f"{path.name} job={job_name} step={name!r}: bash -n failed: {r.stderr.strip()}")
    print(f"parsed {len(docs)} workflow files; bash -n checked all run blocks")
    return docs


def check_refs(docs):
    # 1) inputs.<name> references inside build.yml / kernel-k90.yml
    for fname in ("build.yml", "kernel-k90.yml"):
        doc = docs.get(fname)
        if not doc:
            continue
        call_inputs = set(declared_inputs(doc, "workflow_call").keys())
        disp_inputs = set(declared_inputs(doc, "workflow_dispatch").keys())
        known = call_inputs | disp_inputs
        text = (WF_DIR / fname).read_text(encoding="utf-8")
        # strip workflow_call/workflow_dispatch input declarations region: only
        # look at expressions in the body (jobs:)
        body = text.split("\njobs:", 1)[1] if "\njobs:" in text else text
        for m in re.finditer(r"inputs\.([A-Za-z_][A-Za-z0-9_]*)", body):
            name = m.group(1)
            if name not in known:
                err(f"{fname}: expression references undefined input inputs.{name}")
        # steps.<id> references
        for job_name, job in (doc.get("jobs") or {}).items():
            ids = {s.get("id") for s in (job.get("steps") or []) if isinstance(s, dict) and s.get("id")}
            jtext = yaml.safe_dump(job)
            for m in re.finditer(r"steps\.([A-Za-z_][A-Za-z0-9_]*)\.", jtext):
                if m.group(1) not in ids:
                    err(f"{fname} job={job_name}: references undefined step id steps.{m.group(1)}")

    # 2) reusable workflow callers
    for fname, doc in docs.items():
        for job_name, job in (doc.get("jobs") or {}).items():
            uses = job.get("uses") if isinstance(job, dict) else None
            if not isinstance(uses, str) or not uses.startswith("./.github/workflows/"):
                continue
            target = WF_DIR / uses.split("/")[-1]
            if not target.exists():
                err(f"{fname} job={job_name}: uses missing workflow {uses}")
                continue
            tdoc = docs.get(target.name)
            if not tdoc:
                continue
            tin = declared_inputs(tdoc, "workflow_call")
            with_ = job.get("with") or {}
            for k in with_:
                if k not in tin:
                    err(f"{fname} job={job_name}: passes undeclared input '{k}' to {target.name}")
            for k, spec in tin.items():
                spec = spec or {}
                if spec.get("required") and k not in with_ and "default" not in spec:
                    err(f"{fname} job={job_name}: missing required input '{k}' for {target.name}")


def main():
    docs = check_yaml_and_bash()
    check_refs(docs)
    print(f"\n{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
