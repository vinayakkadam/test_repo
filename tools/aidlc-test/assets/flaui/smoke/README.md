# Desktop helpers - one-time smoke test on Windows

Proves the FlaUI helpers work on a real Windows desktop before rollout. Needs a
Windows 10/11 machine with a logged-in desktop session, the .NET 8 SDK, and
ffmpeg on the PATH (for video).

From this `smoke` folder, in PowerShell:

```powershell
dotnet build SampleApp -c Release
$env:AIDLC_DESKTOP_APP = (Resolve-Path SampleApp\bin\Release\net8.0-windows\SampleApp.exe).Path
$env:AIDLC_ROOT = (Resolve-Path aidlc-root).Path
dotnet test Smoke.Tests --logger "junit;LogFilePath=$env:AIDLC_ROOT\test-results\desktop\junit.xml"
```

Expected:
- TC01 passes; TC02 fails on purpose.
- `aidlc-root\test-results\desktop\junit.xml` lists both tests with their IDs.
- `aidlc-root\test-results\desktop\evidence\` holds step screenshots for both
  tests (policy ALWAYS) and a video for TC02 only (policy ON FAILURE).
- `aidlc-root\test-results\desktop\evidence-manifest.jsonl` has one line per
  evidence file with the test case ID and SHA-256.
- No SampleApp window is left open.

Report anything different back to the skill owner.
