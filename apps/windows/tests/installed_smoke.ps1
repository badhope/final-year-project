param([Parameter(Mandatory)] [string]$Executable)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$ae=[System.Windows.Automation.AutomationElement]
$scope=[System.Windows.Automation.TreeScope]::Descendants
function ByName($name) { [System.Windows.Automation.PropertyCondition]::new($ae::NameProperty,$name) }
function WaitFor($action,$description,$seconds=25) {
    $until=(Get-Date).AddSeconds($seconds)
    do {
        if ($app.HasExited) { throw "Application exited with code $($app.ExitCode) during $description." }
        $value=& $action
        if ($null -ne $value -and $value) { return $value }
        Start-Sleep -Milliseconds 250
    } while ((Get-Date) -lt $until)
    throw "Timed out waiting for $description."
}
$app=[Diagnostics.Process]::Start([Diagnostics.ProcessStartInfo]::new($Executable))
try {
    $window=WaitFor { $app.Refresh(); if ($app.MainWindowHandle -ne 0) { $ae::FromHandle($app.MainWindowHandle) } } 'the main window'
    $term=WaitFor { $window.FindFirst($scope,(ByName '检索文库')) } 'the native library search'
    $reader=WaitFor { $window.FindFirst($scope,(ByName '独立窗口')) } 'the first live paper' 65
    $reader.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
    $processWindows=[System.Windows.Automation.PropertyCondition]::new($ae::ProcessIdProperty,$app.Id)
    $children=[System.Windows.Automation.TreeScope]::Children
    $other=WaitFor { $ae::RootElement.FindAll($children,$processWindows) | Where-Object { $_.Current.NativeWindowHandle -ne $window.Current.NativeWindowHandle -and $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Window } | Select-Object -First 1 } 'a separate native reading window'
    Write-Output ('Opened paper window: ' + $other.Current.Name)
    $other.GetCurrentPattern([System.Windows.Automation.WindowPattern]::Pattern).Close()
    $term.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue('RubbishDesktopNoMatch124981')
    $null=WaitFor { $window.FindFirst($scope,(ByName '没有符合条件的作品')) } 'the filtered empty result' 65
    $term.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue('')
    $null=WaitFor { $window.FindFirst($scope,(ByName '独立窗口')) } 'the restored catalog' 65
    Write-Output 'PASS native window, live catalog, detached reader and native search'
} catch {
    if ($window -and !$app.HasExited) {
        $window.FindAll($scope,[System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object { $_.Current.Name } | Where-Object { $_ } | Select-Object -First 28
    }
    throw
} finally {
    if (!$app.HasExited) { [void]$app.CloseMainWindow(); if (!$app.WaitForExit(6000)) { $app.Kill() } }
}
