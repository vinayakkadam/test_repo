# Ready-made automation helpers

Copied into a project by `test_tools.py scripts --init <WEB|API|DESKTOP>`.
All three write the same outputs, so Part 7 treats every system alike:

| Output | Path (under the project) | Content |
|--------|--------------------------|---------|
| Result file | `test-results/<system>/junit.xml` | JUnit XML; every test name contains its test case ID |
| Evidence files | `test-results/<system>/evidence/` | Screenshots, videos, API logs, traces - per the evidence policy |
| Evidence manifest | `test-results/<system>/evidence-manifest.jsonl` | One JSON line per evidence file: `tc`, `test`, `type`, `file`, `sha256`, `bytes`, `status` |

They read `tests/e2e/aidlc.config.json` (written from the baselined test
strategy by `test_tools.py scripts --sync-config`) and the SR's data sets in
`docs/test/data/<SR ID>/`. Secrets are `${ENV_VAR}` references resolved from
the environment; a missing variable fails the test instead of running with
an empty value.

| Folder | Tool | System types |
|--------|------|--------------|
| `playwright/` | Playwright Test (TypeScript) | WEB, and API if the project prefers one tool |
| `pytest/` | pytest + requests (Python) | API, DATABASE, BATCH |
| `flaui/` | FlaUI UIA3 + NUnit (C#) | DESKTOP (WPF, WinForms) |
