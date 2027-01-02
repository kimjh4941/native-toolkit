using System.Diagnostics;
using FlaUI.UIA3;
using Microsoft.Win32;

namespace WindowsLibraryExampleUITest.Infra;

/// <summary>
/// windows/WindowsLibraryNotificationProbe: an app without a package that
/// shows one notification and writes down what its handler receives.
/// </summary>
/// <remarks>
/// The sample app has a package, so a press on its notifications takes another
/// way. Like every app without a package, the probe registers itself with
/// Windows (two registry keys and a Start Menu shortcut, all of this user);
/// <see cref="Dispose"/> removes them, and what Windows kept about the probe.
/// </remarks>
public sealed class NotificationProbe : IDisposable
{
    /// <summary>The probe's AUMID too; main.cpp has the same text.</summary>
    private const string DisplayName = "Native Toolkit Activation Probe";
    private const string ProcessName = "WindowsLibraryNotificationProbe";
    private const string ClassesKey = @"Software\Classes";
    private const string AppKey = ClassesKey + @"\AppUserModelId\" + DisplayName;
    /// <summary>What Windows itself keeps for an app that showed a notification.</summary>
    private const string SettingsKey = @"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings\" + DisplayName;
    private static readonly TimeSpan CommandTimeout = TimeSpan.FromSeconds(30);
    private static readonly TimeSpan EndTimeout = TimeSpan.FromSeconds(30);

    private readonly string _executable = FindExecutable();
    private readonly UIA3Automation _automation = new();

    public NotificationProbe()
    {
        NotificationCenter = new FlaUiNotificationCenter(_automation.GetDesktop(), DisplayName);
        // An interrupted run may have left a process or its registration.
        RemoveTraces();
    }

    /// <summary>The notification centre, for the probe's own notifications.</summary>
    public INotificationCenter NotificationCenter { get; }

    private string RecordPath => Path.Combine(Path.GetDirectoryName(_executable)!, "probe.log");

    /// <summary>Shows the notification and leaves the process running, waiting for the press.</summary>
    public void ShowAndKeepRunning()
    {
        using var process = Start("show-and-wait");
        if (!FlaUiHelpers.WaitUntil(() => Record().Any(e => e.What == "shown"), CommandTimeout))
        {
            throw new InvalidOperationException($"The probe did not show its notification. Its record:\n{Describe()}");
        }
    }

    /// <summary>Shows the notification and returns once no process of the probe is left.</summary>
    public void ShowAndExit()
    {
        RunToItsEnd("show-and-exit");
        var left = Running();
        left.ForEach(p => p.Dispose());
        if (left.Count > 0)
        {
            throw new InvalidOperationException("A process of the probe is still running.");
        }
    }

    /// <summary>
    /// Waits until the process that was pressed has ended, which is a while
    /// after the first press it received, and returns everything recorded.
    /// </summary>
    public IReadOnlyList<ProbeEvent> WaitForTheEnd()
    {
        if (!FlaUiHelpers.WaitUntil(() => Record().Any(e => e.What.StartsWith("ended ", StringComparison.Ordinal)), EndTimeout))
        {
            throw new InvalidOperationException($"No press reached the probe. Its record:\n{Describe()}");
        }
        return Record();
    }

    public void Dispose()
    {
        try
        {
            NotificationCenter.Close();
        }
        finally
        {
            _automation.Dispose();
            RemoveTraces();
        }
    }

    private string Describe() => string.Join('\n', Record());

    private IReadOnlyList<ProbeEvent> Record()
    {
        if (!File.Exists(RecordPath))
        {
            return [];
        }
        // The probe may be writing: share the file with it, and leave a line it has not finished.
        using var stream = new FileStream(RecordPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
        var text = new StreamReader(stream).ReadToEnd();
        return text[..(text.LastIndexOf('\n') + 1)]
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split(' ', 2))
            .Select(parts => new ProbeEvent(int.Parse(parts[0]), parts[1]))
            .ToList();
    }

    private Process Start(string command) =>
        Process.Start(new ProcessStartInfo(_executable, command) { UseShellExecute = false })
        ?? throw new InvalidOperationException("The probe did not start.");

    private void RunToItsEnd(string command)
    {
        using var process = Start(command);
        if (!process.WaitForExit(CommandTimeout))
        {
            process.Kill();
            throw new InvalidOperationException($"The probe did not end by itself after '{command}'.");
        }
        if (process.ExitCode != 0)
        {
            throw new InvalidOperationException(
                $"The probe ended with {process.ExitCode} after '{command}'. Its record:\n{Describe()}");
        }
    }

    /// <summary>The processes of this very executable.</summary>
    private List<Process> Running()
    {
        var found = new List<Process>();
        foreach (var process in Process.GetProcessesByName(ProcessName))
        {
            if (string.Equals(FlaUiHelpers.Safe(() => process.MainModule?.FileName, null), _executable, StringComparison.OrdinalIgnoreCase))
            {
                found.Add(process);
            }
            else
            {
                process.Dispose();
            }
        }
        return found;
    }

    /// <summary>Leaves no process, notification, registration or record of the probe behind.</summary>
    private void RemoveTraces()
    {
        foreach (var process in Running())
        {
            using (process)
            {
                process.Kill();
                process.WaitForExit(CommandTimeout);
            }
        }

        using (var app = Registry.CurrentUser.OpenSubKey(AppKey))
        {
            if (app is not null)
            {
                // Only the app itself can take back its notifications, and only while it is registered.
                RunToItsEnd("remove");
            }
        }
        RemoveRegistration();
        File.Delete(RecordPath);
    }

    private void RemoveRegistration()
    {
        // The library makes the class id up, so the probe's is the one that starts this very executable.
        using (var classes = Registry.CurrentUser.OpenSubKey(ClassesKey + @"\CLSID", writable: true))
        {
            foreach (var id in classes?.GetSubKeyNames() ?? [])
            {
                using var server = classes!.OpenSubKey($@"{id}\LocalServer32");
                if (server?.GetValue(null) is string command && command.StartsWith(_executable, StringComparison.OrdinalIgnoreCase))
                {
                    classes.DeleteSubKeyTree(id);
                }
            }
        }
        Registry.CurrentUser.DeleteSubKeyTree(AppKey, throwOnMissingSubKey: false);
        Registry.CurrentUser.DeleteSubKeyTree(SettingsKey, throwOnMissingSubKey: false);
        File.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), $"{DisplayName}.lnk"));
    }

    private static string FindExecutable()
    {
        for (var folder = new DirectoryInfo(AppContext.BaseDirectory); folder is not null; folder = folder.Parent)
        {
            var project = Path.Combine(folder.FullName, ProcessName);
            if (!Directory.Exists(project))
            {
                continue;
            }
            var executable = Path.Combine(project, "x64", "Release", $"{ProcessName}.exe");
            return File.Exists(executable)
                ? executable
                : throw new InvalidOperationException(
                    $"{ProcessName} is not built. Build it from WindowsLibraryExample.sln (Release|x64), " +
                    "as scripts/windows/test_windows.ps1 does.");
        }
        throw new InvalidOperationException($"No folder {ProcessName} above the UI tests.");
    }
}

/// <summary>One line of the probe's record.</summary>
public sealed record ProbeEvent(int ProcessId, string What);
