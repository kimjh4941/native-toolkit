using WindowsLibraryExampleUITest.Infra;

namespace WindowsLibraryExampleUITest.Tests.Notification;

/// <summary>
/// A press on a notification of an app without a package reaches the app, and
/// carries the arguments of the button, whether the app is running or not.
/// </summary>
/// <remarks>
/// Both ways were broken once without a test noticing: see
/// artifact/topics/windows-architecture/results/2026-09-27-windows-unpackaged-activation-finding.md
/// and 2026-09-30-windows-cold-start-activation-finding.md. The sample app has
/// a package, which takes another way (<see cref="NotificationTests"/>).
/// </remarks>
[TestClass]
[TestCategory("Notification")]
public sealed class NotificationActivationTests
{
    private const string Invoked = "invoked {\"action\":\"open\"}";

    private NotificationProbe? _probe;

    [TestInitialize]
    public void Setup() => _probe = new NotificationProbe();

    [TestCleanup]
    public void Teardown()
    {
        _probe?.Dispose();
        _probe = null;
    }

    private NotificationProbe Probe => _probe ?? throw new InvalidOperationException("Setup did not run.");

    private void PressOpen()
    {
        var item = Probe.NotificationCenter.Find("Activation probe")
            ?? throw new AssertFailedException("The probe's notification did not appear in the notification centre.");
        item.Expand();
        item.PressAction("Open");
    }

    [TestMethod]
    public void PressingTheButtonOfARunningApp_ReachesThatProcessOnce()
    {
        Probe.ShowAndKeepRunning();

        PressOpen();

        var record = Probe.WaitForTheEnd();
        CollectionAssert.AreEqual(
            new[] { "started by the test", "shown", Invoked, "ended invoked=1" },
            record.Select(e => e.What).ToArray(),
            string.Join('\n', record));
        Assert.AreEqual(1, record.Select(e => e.ProcessId).Distinct().Count(), "Another process was started.");
    }

    [TestMethod]
    public void PressingTheButtonOfAnAppThatEnded_StartsItAndReachesItOnce()
    {
        Probe.ShowAndExit();

        PressOpen();

        var record = Probe.WaitForTheEnd();
        CollectionAssert.AreEqual(
            new[] { "started by the test", "shown", "started by Windows", Invoked, "ended invoked=1" },
            record.Select(e => e.What).ToArray(),
            string.Join('\n', record));
        Assert.AreEqual(2, record.Select(e => e.ProcessId).Distinct().Count(), "The press did not start a process of its own.");
    }
}
