"""AIDLC testing helpers for pytest (API, DATABASE, BATCH). Copied by: test_tools.py scripts --init API

Fixtures:
  data_set(td_id)  -> the SR's data set (JSON or CSV) with ${ENV_VAR} secrets resolved
  api              -> requests session; every call is logged (secrets masked) as evidence per the policy
  step(n, title)   -> context manager naming the test case step in the log
Every test name must contain its test case ID (hyphens may be underscores: test_ACME_SR_01_002_TC03_...).
Writes test-results/api/evidence/* and test-results/api/evidence-manifest.jsonl; run pytest with
--junitxml=test-results/api/junit.xml for the result file.
"""
import contextlib
import csv
import hashlib
import json
import os
import re
from pathlib import Path

import pytest
import requests

TC = re.compile(r"[A-Z][A-Z0-9]*[-_]SR[-_]\d{2}[-_]\d{3}[-_]TC\d{2,}")


def repo_root():
    if os.environ.get("AIDLC_ROOT"):
        return Path(os.environ["AIDLC_ROOT"])
    d = Path.cwd()
    while d != d.parent:
        if (d / "docs" / "test").is_dir():
            return d
        d = d.parent
    raise RuntimeError("AIDLC: repository root not found (no docs/test above the current folder); set AIDLC_ROOT")


def config():
    f = repo_root() / "tests" / "e2e" / "aidlc.config.json"
    if not f.is_file():
        raise RuntimeError(f"AIDLC: {f} not found; run: test_tools.py scripts --sync-config")
    return json.loads(f.read_text(encoding="utf-8"))


def tc_id(name):
    m = TC.search(name)
    return m.group(0).replace("_", "-") if m else None


def _resolve(v):
    if isinstance(v, str):
        def sub(m):
            if m.group(1) not in os.environ:
                raise RuntimeError(f"AIDLC: secret environment variable {m.group(1)} is not set")
            return os.environ[m.group(1)]
        return re.sub(r"\$\{([A-Z0-9_]+)\}", sub, v)
    if isinstance(v, list):
        return [_resolve(x) for x in v]
    if isinstance(v, dict):
        return {k: _resolve(x) for k, x in v.items()}
    return v


def load_data_set(td_id):
    sr = re.sub(r"-TD\d{2}$", "", td_id)
    d = repo_root() / config()["dataDir"] / sr
    j, c = d / f"{td_id}.json", d / f"{td_id}.csv"
    if j.is_file():
        return _resolve(json.loads(j.read_text(encoding="utf-8")))
    if c.is_file():
        with c.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        def val(x):
            if x == "":
                return None
            try:
                return int(x)
            except ValueError:
                try:
                    return float(x)
                except ValueError:
                    return x
        return {"id": td_id, "records": {}, "inputs": [{"name": r["name"], "expect": r["expect"],
                                                           "values": {k: val(v) for k, v in r.items() if k not in ("name", "expect")}}
                                                          for r in rows]}
    raise RuntimeError(f"AIDLC: data set {td_id} not found in {d}")


def _mask(obj, keys):
    if isinstance(obj, dict):
        return {k: ("***" if any(m in k.lower() for m in keys) else _mask(v, keys)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_mask(x, keys) for x in obj]
    return obj


class LoggedSession(requests.Session):
    def __init__(self, keys):
        super().__init__()
        self.base_url = os.environ.get("AIDLC_BASE_URL", "")
        self.log, self.keys, self.current_step = [], keys, None

    def request(self, method, url, *args, **kwargs):
        full = url if url.startswith("http") else self.base_url.rstrip("/") + "/" + url.lstrip("/")
        res = super().request(method, full, *args, **kwargs)
        try:
            body = res.json()
        except ValueError:
            body = res.text
        self.log.append(_mask({"step": self.current_step, "method": method.upper(), "url": full,
                               "requestHeaders": dict(kwargs.get("headers") or {}),
                               "requestBody": kwargs.get("json", kwargs.get("data")),
                               "status": res.status_code, "responseBody": body}, self.keys))
        return res


def _out():
    o = repo_root() / "test-results" / "api"
    (o / "evidence").mkdir(parents=True, exist_ok=True)
    return o


def _manifest(entry):
    with (_out() / "evidence-manifest.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


def pytest_sessionstart(session):
    (_out() / "evidence-manifest.jsonl").write_text("", encoding="utf-8")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call":
        item._aidlc_status = "passed" if rep.passed else "failed"


@pytest.fixture
def data_set():
    return load_data_set


@pytest.fixture
def api(request):
    cfg = config()
    tc = tc_id(request.node.name)
    if not tc:
        pytest.fail(f"AIDLC: test name {request.node.name!r} must contain its test case ID")
    s = LoggedSession(cfg.get("maskKeys", []))
    yield s
    status = getattr(request.node, "_aidlc_status", "failed")
    policy = cfg["evidence"]["api"]
    if s.log and (policy == "ALWAYS" or (policy == "ON FAILURE" and status != "passed")):
        f = _out() / "evidence" / f"{tc}-api-log.json"
        data = json.dumps(s.log, indent=2, default=str).encode("utf-8")
        f.write_bytes(data)
        _manifest({"tc": tc, "test": request.node.name, "type": "API REQUEST AND RESPONSE",
                   "file": os.path.relpath(f, Path.cwd()).replace(os.sep, "/"),
                   "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "status": status, "retry": 0})


@pytest.fixture
def step(api):
    @contextlib.contextmanager
    def _step(n, title):
        api.current_step = f"Step {n}: {title}"
        yield
        api.current_step = None
    return _step
