// Smoke test of the AIDLC desktop helpers against the sample WPF app. TC02 FAILS ON PURPOSE to prove failure evidence.
using Aidlc.Testing;
using FlaUI.Core.AutomationElements;
using NUnit.Framework;

public class SMOKE_SR_01_001_Tests : AidlcDesktopTest
{
    [Test]
    public void SMOKE_SR_01_001_TC01_CancelUnpaidOrder()
    {
        var data = Aidlc.Testing.Aidlc.LoadDataSet("SMOKE-SR-01-001-TD01");
        var unpaid = data["records"]!["orders"]![0]!["id"]!.GetValue<string>();
        Step(1, "Open the unpaid order", () =>
        {
            ById("orderId").AsTextBox().Text = unpaid;
            ById("openOrder").AsButton().Invoke();
            Assert.That(ById("orderStatus").AsLabel().Text, Is.EqualTo("UNPAID"));
        });
        Step(2, "Cancel it", () =>
        {
            ById("cancelOrder").AsButton().Invoke();
            Assert.That(ById("orderStatus").AsLabel().Text, Is.EqualTo("CANCELLED"));
        });
    }

    [Test]
    public void SMOKE_SR_01_001_TC02_DeliberateFailure()
    {
        Step(1, "Open the paid order and expect the wrong status", () =>
        {
            ById("orderId").AsTextBox().Text = "O2";
            ById("openOrder").AsButton().Invoke();
            Assert.That(ById("orderStatus").AsLabel().Text, Is.EqualTo("UNPAID"), "expected failure: proves screenshot/video on failure");
        });
    }
}
