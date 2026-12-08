// AIDLC testing helpers for Windows desktop apps (WPF, WinForms) with FlaUI UIA3 + NUnit.
// Copied by: test_tools.py scripts --init DESKTOP
// - Every test method name contains its test case ID (underscores for hyphens): ACME_SR_01_002_TC01_CancelOrder
// - Derive test classes from AidlcDesktopTest: the app is started clean before and closed (or killed) after each test
// - Find controls by AutomationId (WPF: AutomationProperties.AutomationId; WinForms: the control's Name)
// - Evidence per tests/e2e/aidlc.config.json: screenshots (FlaUI capture), video (ffmpeg gdigrab), manifest with SHA-256
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using FlaUI.Core;
using FlaUI.Core.AutomationElements;
using FlaUI.Core.Capturing;
using FlaUI.Core.Tools;
using FlaUI.UIA3;
using NUnit.Framework;
using NUnit.Framework.Interfaces;

/// <summary>Runs once per test assembly: starts an empty evidence manifest.</summary>
[SetUpFixture]
public class AidlcRun
{
    [OneTimeSetUp]
    public void StartRun()
    {
        var dir = Path.Combine(Aidlc.Testing.Aidlc.RepoRoot(), "test-results", "desktop");
        Directory.CreateDirectory(Path.Combine(dir, "evidence"));
        File.WriteAllText(Path.Combine(dir, "evidence-manifest.jsonl"), "");
    }
}

namespace Aidlc.Testing
{
    public static class Aidlc
    {
        static readonly Regex Tc = new(@"[A-Z][A-Z0-9]*[-_]SR[-_]\d{2}[-_]\d{3}[-_]TC\d{2,}");
        static JsonNode? config;

        public static string RepoRoot()
        {
            var env = Environment.GetEnvironmentVariable("AIDLC_ROOT");
            if (!string.IsNullOrEmpty(env)) return env;
            foreach (var start in new[] { Directory.GetCurrentDirectory(), AppContext.BaseDirectory })
            {
                var d = new DirectoryInfo(start);
                while (d != null)
                {
                    if (Directory.Exists(Path.Combine(d.FullName, "docs", "test"))) return d.FullName;
                    d = d.Parent;
                }
            }
            throw new InvalidOperationException("AIDLC: repository root not found (no docs\\test above); set AIDLC_ROOT");
        }

        public static JsonNode Config()
        {
            if (config != null) return config;
            var f = Path.Combine(RepoRoot(), "tests", "e2e", "aidlc.config.json");
            if (!File.Exists(f)) throw new InvalidOperationException($"AIDLC: {f} not found; run: test_tools.py scripts --sync-config");
            return config = JsonNode.Parse(File.ReadAllText(f))!;
        }

        /// <summary>Evidence policy for a kind: "screenshot", "video", "api", "log", "network" -> ALWAYS / ON FAILURE / NEVER.</summary>
        public static string Policy(string kind) => Config()["evidence"]![kind]!.GetValue<string>();

        public static string? TcId(string name)
        {
            var m = Tc.Match(name);
            return m.Success ? m.Value.Replace('_', '-') : null;
        }

        /// <summary>The SR's data set (JSON or CSV) with ${ENV_VAR} secrets resolved from the environment.</summary>
        public static JsonNode LoadDataSet(string tdId)
        {
            var sr = Regex.Replace(tdId, @"-TD\d{2}$", "");
            var dir = Path.Combine(RepoRoot(), Config()["dataDir"]!.GetValue<string>(), sr);
            var json = Path.Combine(dir, tdId + ".json");
            var csv = Path.Combine(dir, tdId + ".csv");
            if (File.Exists(json)) return Resolve(JsonNode.Parse(File.ReadAllText(json)))!;
            if (!File.Exists(csv)) throw new FileNotFoundException($"AIDLC: data set {tdId} not found in {dir}");
            var lines = File.ReadAllLines(csv).Where(l => l.Length > 0).ToArray();
            var cols = lines[0].Split(',');
            var inputs = new JsonArray();
            foreach (var line in lines.Skip(1))
            {
                var cells = line.Split(',');
                var values = new JsonObject();
                for (var i = 0; i < cols.Length; i++)
                {
                    if (cols[i] == "name" || cols[i] == "expect") continue;
                    var c = i < cells.Length ? cells[i] : "";
                    values[cols[i]] = c == "" ? null : double.TryParse(c, out var n) ? JsonValue.Create(n) : JsonValue.Create(c);
                }
                inputs.Add(new JsonObject
                {
                    ["name"] = cells[Array.IndexOf(cols, "name")],
                    ["expect"] = cells[Array.IndexOf(cols, "expect")],
                    ["values"] = values,
                });
            }
            return new JsonObject { ["id"] = tdId, ["records"] = new JsonObject(), ["inputs"] = inputs };
        }

        static JsonNode? Resolve(JsonNode? n)
        {
            switch (n)
            {
                case JsonObject o:
                    var no = new JsonObject();
                    foreach (var (k, v) in o) no[k] = Resolve(v?.DeepClone());
                    return no;
                case JsonArray a:
                    return new JsonArray(a.Select(x => Resolve(x?.DeepClone())).ToArray());
                case JsonValue v when v.TryGetValue<string>(out var s):
                    return JsonValue.Create(Regex.Replace(s, @"\$\{([A-Z0-9_]+)\}", m =>
                        Environment.GetEnvironmentVariable(m.Groups[1].Value)
                        ?? throw new InvalidOperationException($"AIDLC: secret environment variable {m.Groups[1].Value} is not set")));
                default:
                    return n;
            }
        }
    }

    /// <summary>Base class for AIDLC desktop tests: clean app start, AutomationId lookup, steps, evidence, manifest.</summary>
    public abstract class AidlcDesktopTest
    {
        protected Application App = null!;
        protected UIA3Automation Automation = null!;
        protected Window MainWindow = null!;
        readonly List<(string Type, string File)> evidence = new();
        string tc = "";
        string outDir = "";
        Process? recorder;
        string? videoFile;

        /// <summary>The installed application to test: AIDLC_DESKTOP_APP (full path of the .exe).</summary>
        protected virtual string AppPath => Environment.GetEnvironmentVariable("AIDLC_DESKTOP_APP")
            ?? throw new InvalidOperationException("AIDLC: set AIDLC_DESKTOP_APP to the installed application's .exe");
        protected virtual string AppArguments => "";
        protected virtual TimeSpan StartTimeout => TimeSpan.FromSeconds(30);
        protected virtual TimeSpan FindTimeout => TimeSpan.FromSeconds(10);

        [SetUp]
        public void AidlcSetUp()
        {
            evidence.Clear();
            tc = Aidlc.TcId(TestContext.CurrentContext.Test.Name)
                 ?? throw new InvalidOperationException($"AIDLC: test name {TestContext.CurrentContext.Test.Name} must contain its test case ID");
            outDir = Path.Combine(Aidlc.RepoRoot(), "test-results", "desktop", "evidence");
            Directory.CreateDirectory(outDir);
            if (Aidlc.Policy("video") != "NEVER") StartVideo();
            App = Application.Launch(new ProcessStartInfo(AppPath, AppArguments));
            Automation = new UIA3Automation();
            MainWindow = App.GetMainWindow(Automation, StartTimeout)
                         ?? throw new InvalidOperationException($"AIDLC: main window of {AppPath} did not appear within {StartTimeout}");
        }

        /// <summary>One step of the test case. Screenshot after the step when the policy is ALWAYS.</summary>
        protected void Step(int n, string title, Action action)
        {
            TestContext.Progress.WriteLine($"{tc} Step {n}: {title}");
            action();
            if (Aidlc.Policy("screenshot") == "ALWAYS") Screenshot($"step-{n}");
        }

        /// <summary>Find a control by AutomationId, waiting up to FindTimeout.</summary>
        protected AutomationElement ById(string automationId)
        {
            var found = Retry.WhileNull(() => MainWindow.FindFirstDescendant(cf => cf.ByAutomationId(automationId)), FindTimeout).Result;
            return found ?? throw new InvalidOperationException($"AIDLC: no control with AutomationId '{automationId}' within {FindTimeout}");
        }

        protected void Screenshot(string label)
        {
            var file = Path.Combine(outDir, $"{tc}-{label}.png");
            Capture.Element(MainWindow).ToFile(file);
            evidence.Add(("SCREENSHOT", file));
        }

        void StartVideo()
        {
            videoFile = Path.Combine(outDir, $"{tc}-video.mp4");
            try
            {
                recorder = Process.Start(new ProcessStartInfo("ffmpeg",
                    $"-y -loglevel error -f gdigrab -framerate 10 -i desktop -pix_fmt yuv420p \"{videoFile}\"")
                { RedirectStandardInput = true, UseShellExecute = false, CreateNoWindow = true });
            }
            catch (Exception e)
            {
                recorder = null;
                TestContext.Progress.WriteLine($"AIDLC: video recording not started (is ffmpeg on PATH?): {e.Message}");
            }
        }

        void StopVideo(bool keep)
        {
            if (recorder == null) return;
            try
            {
                recorder.StandardInput.Write('q');
                recorder.StandardInput.Flush();
                if (!recorder.WaitForExit(15000)) recorder.Kill();
            }
            catch
            {
                try { recorder.Kill(); } catch { /* already gone */ }
            }
            if (videoFile != null && File.Exists(videoFile))
            {
                if (keep) evidence.Add(("VIDEO", videoFile));
                else File.Delete(videoFile);
            }
        }

        [TearDown]
        public void AidlcTearDown()
        {
            var failed = TestContext.CurrentContext.Result.Outcome.Status != TestStatus.Passed;
            try
            {
                var p = Aidlc.Policy("screenshot");
                if (MainWindow != null && (p == "ALWAYS" || (p == "ON FAILURE" && failed))) Screenshot("final");
            }
            catch (Exception e) { TestContext.Progress.WriteLine($"AIDLC: screenshot failed: {e.Message}"); }
            var vp = Aidlc.Policy("video");
            StopVideo(vp == "ALWAYS" || (vp == "ON FAILURE" && failed));
            try
            {
                App?.Close();
                if (App != null && !App.HasExited) App.Kill();
            }
            catch { try { App?.Kill(); } catch { /* already gone */ } }
            Automation?.Dispose();
            App?.Dispose();
            WriteManifest(failed ? "failed" : "passed");
        }

        void WriteManifest(string status)
        {
            var manifest = Path.Combine(Aidlc.RepoRoot(), "test-results", "desktop", "evidence-manifest.jsonl");
            foreach (var (type, file) in evidence.Where(e => File.Exists(e.File)))
            {
                var bytes = File.ReadAllBytes(file);
                var line = JsonSerializer.Serialize(new
                {
                    tc,
                    test = TestContext.CurrentContext.Test.Name,
                    type,
                    file = Path.GetRelativePath(Directory.GetCurrentDirectory(), file).Replace('\\', '/'),
                    sha256 = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant(),
                    bytes = bytes.Length,
                    status,
                    retry = 0,
                });
                File.AppendAllText(manifest, line + "\n");
            }
        }
    }
}
