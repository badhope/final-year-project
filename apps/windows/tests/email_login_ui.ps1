$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$element = [System.Windows.Automation.AutomationElement]
$scope = [System.Windows.Automation.TreeScope]::Descendants
$types = [System.Windows.Automation.ControlType]
$endpoint = [uri]$env:RUBBISH_WINDOWS_TEST_API
if ($endpoint.Host -ne '127.0.0.1' -or $endpoint.Scheme -ne 'http' -or $endpoint.AbsolutePath -ne '/api/') {
    throw 'Expected a local test site.'
}

function Find-Control($name, $type) {
    $condition = [System.Windows.Automation.AndCondition]::new(
        [System.Windows.Automation.PropertyCondition]::new($element::NameProperty, $name),
        [System.Windows.Automation.PropertyCondition]::new($element::ControlTypeProperty, $type))
    $until = (Get-Date).AddSeconds(12)
    do {
        if ($app.HasExited) { throw "Window closed while looking for $name." }
        $control = $window.FindFirst($scope, $condition)
        if ($control) { return $control }
        Start-Sleep -Milliseconds 150
    } while ((Get-Date) -lt $until)
    throw "Could not find $name."
}

function Activate($control) {
    $label = $control.Current.Name
    $until = (Get-Date).AddSeconds(6)
    while (!$control.Current.IsEnabled -and (Get-Date) -lt $until) { Start-Sleep -Milliseconds 100 }
    if (!$control.Current.IsEnabled) { throw "The control stayed disabled: $label." }
    foreach ($kind in @([System.Windows.Automation.SelectionItemPattern]::Pattern, [System.Windows.Automation.InvokePattern]::Pattern)) {
        $action = $null
        if ($control.TryGetCurrentPattern($kind, [ref]$action)) {
            try {
                if ($kind -eq [System.Windows.Automation.SelectionItemPattern]::Pattern) { $action.Select() } else { $action.Invoke() }
            } catch { throw "Could not activate $label. $($_.Exception.Message)" }
            return
        }
    }
    throw ('Cannot activate ' + $control.Current.Name)
}

function Set-Field($name, $value) {
    (Find-Control $name $types::Edit).GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($value)
}

function Open-App {
    $script:app = [Diagnostics.Process]::Start([Diagnostics.ProcessStartInfo]::new($env:RUBBISH_GUI_EXE))
    $until = (Get-Date).AddSeconds(20)
    do {
        $app.Refresh()
        if ($app.HasExited) { throw 'The application exited at startup.' }
        if ($app.MainWindowHandle -ne [IntPtr]::Zero) { break }
        Start-Sleep -Milliseconds 150
    } while ((Get-Date) -lt $until)
    if ($app.MainWindowHandle -eq [IntPtr]::Zero) { throw 'Timed out waiting for the main window.' }
    $script:window = $element::FromHandle($app.MainWindowHandle)
    $null = Find-Control '检索文库' $types::Edit
}

function Close-App {
    [void]$app.CloseMainWindow()
    if (!$app.WaitForExit(6500)) { throw 'Window did not close normally.' }
}

function Open-Account {
    $nav = [System.Windows.Automation.AndCondition]::new(
        [System.Windows.Automation.PropertyCondition]::new($element::NameProperty, '账号'),
        [System.Windows.Automation.PropertyCondition]::new($element::ClassNameProperty, 'Microsoft.UI.Xaml.Controls.NavigationViewItem'))
    Activate ($window.FindFirst($scope, $nav))
}

try {
    Open-App
    Open-Account
    foreach ($label in @('忘记密码', '恢复已注销的账号', '注册期刊账号')) { $null = Find-Control $label $types::Hyperlink }
    Activate (Find-Control '邮箱验证码登录' $types::RadioButton)
    Set-Field '注册邮箱' $env:RUBBISH_DESKTOP_FIXTURE_EMAIL
    $send = Find-Control '获取邮箱验证码' $types::Button
    Activate $send
    $null = Find-Control '若该邮箱已注册，请在收件箱或垃圾邮件中查找验证码，10 分钟内有效。' $types::Text
    if ($send.Current.IsEnabled) { throw 'Resending is enabled during the cooldown.' }
    Set-Field '6 位邮箱验证码' '999999'
    Activate (Find-Control '登录' $types::Button)
    $null = Find-Control '邮箱验证码无效或已过期，请检查后重试或重新获取。' $types::Text
    Set-Field '6 位邮箱验证码' $env:RUBBISH_DESKTOP_FIXTURE_CODE
    Activate (Find-Control '登录' $types::Button)
    $null = Find-Control '返回登录' $types::Button
    Set-Field '两步验证码或恢复码' $env:RUBBISH_DESKTOP_FIXTURE_FACTOR
    Activate (Find-Control '验证并登录' $types::Button)
    $null = Find-Control '检索文库' $types::Edit
    Close-App
    Open-App
    Open-Account
    $null = Find-Control 'desktop_window' $types::Text
    $null = Find-Control '退出登录' $types::Button
    Write-Output 'PASS native email entry, recovery links, resend cooldown, invalid and valid code, second factor and session after restart.'
} finally {
    if ($app -and !$app.HasExited) {
        [void]$app.CloseMainWindow()
        if (!$app.WaitForExit(6500)) { $app.Kill() }
    }
}
