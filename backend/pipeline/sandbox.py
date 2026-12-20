import ast
import os
import shutil
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path
import json

from django.conf import settings

ALLOWED_MODULES = {"pandas", "numpy", "json", "math", "statistics", "datetime",
                   "re", "collections", "itertools", "decimal", "string"}
BLOCKED_NAMES = {"eval", "exec", "compile", "open", "input", "breakpoint", "exit", "quit",
                 "help", "globals", "locals", "vars", "getattr", "setattr", "delattr",
                 "memoryview", "__import__"}
SAFE_TO = {"to_dict", "to_list", "to_numpy", "to_string", "to_frame", "to_datetime",
           "to_numeric", "to_timedelta", "to_period", "to_records",
           "to_csv", "to_excel", "to_parquet", "to_json"}
HIDDEN_FILES = {"code.py", "result.json", "_codes.json"}
BLOCKED_ATTRS = {"load", "save", "savez", "savez_compressed", "loadtxt", "savetxt",
                 "genfromtxt", "fromfile", "tofile", "memmap", "system", "popen"}
RUNNER = Path(__file__).parent / "sandbox_runner.py"


def _bad_attr(name):
    """File access (read_*, to_csv...), numpy file functions, and hidden __ tricks."""
    return (name.startswith("__") or name.startswith("read_")
            or (name.startswith("to_") and name not in SAFE_TO) or name in BLOCKED_ATTRS)


def check_code(code):
    """Return a list of problems. Empty list = allowed to run."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"Syntax error on line {e.lineno}: {e.msg}"]

    problems = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] not in ALLOWED_MODULES:
                    problems.append(f"Line {line}: importing '{a.name}' is not allowed.")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if node.level or root not in ALLOWED_MODULES:
                problems.append(f"Line {line}: importing from '{node.module}' is not allowed.")
            for a in node.names:
                if _bad_attr(a.name):
                    problems.append(f"Line {line}: '{a.name}' is not allowed.")
        elif isinstance(node, ast.Name) and (node.id in BLOCKED_NAMES or node.id.startswith("__")):
            problems.append(f"Line {line}: '{node.id}' is not allowed.")
        elif isinstance(node, ast.Attribute) and _bad_attr(node.attr):
            problems.append(f"Line {line}: '.{node.attr}' is not allowed (file, system or hidden access).")
    return list(dict.fromkeys(problems))


def _clean_env():
    """Only what Windows needs. Secrets in Django's environment are NOT passed on."""
    keep = ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP")
    return {k: os.environ[k] for k in keep if k in os.environ}


def _limit(text):
    limit = settings.SANDBOX_OUTPUT_LIMIT
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n… output cut at {limit:,} characters ({len(text):,} total)."

def run_code(code, files, codes=None):
    """files: {"df_12_original": path, ...}. Each becomes a DataFrame with that name.
    codes: {"ID-...": real value}, so the code can look real values up with real()."""
    problems = check_code(code)
    if problems:
        return {"status": "rejected", "problems": problems}
    for alias in files:
        if not alias.isidentifier():
            return {"status": "rejected", "problems": [f"'{alias}' is not a valid data name."]}

    job_dir = settings.JOBS_DIR / f"run_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}"
    job_dir.mkdir(parents=True)
    for alias, path in files.items():
        shutil.copy(path, job_dir / f"{alias}.parquet")
    (job_dir / "code.py").write_text(code, encoding="utf-8")
    if codes:
        (job_dir / "_codes.json").write_text(json.dumps(codes, ensure_ascii=False), encoding="utf-8")

    start = time.monotonic()
    try:
        proc = subprocess.run(
            [settings.SANDBOX_PYTHON, "-I", "-X", "utf8", str(RUNNER)],
            cwd=job_dir, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=settings.SANDBOX_TIMEOUT, env=_clean_env(),
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "job": job_dir.name,
                "message": f"Stopped after {settings.SANDBOX_TIMEOUT} seconds.",
                "duration_ms": int((time.monotonic() - start) * 1000)}

    inputs = {f"{alias}.parquet" for alias in files}
    saved = sorted(p for p in job_dir.iterdir()
                   if p.is_file() and p.name not in HIDDEN_FILES and p.name not in inputs)
    result_file = job_dir / "result.json"
    return {
        "status": "ok" if proc.returncode == 0 else "error",
        "job": job_dir.name,
        "stdout": _limit(proc.stdout),
        "stderr": _limit(proc.stderr[-3000:]),
        "result": json.loads(result_file.read_text(encoding="utf-8")) if result_file.exists() else None,
        "files": [{"name": p.name, "size": p.stat().st_size} for p in saved[:10]],
        "duration_ms": int((time.monotonic() - start) * 1000),
    }