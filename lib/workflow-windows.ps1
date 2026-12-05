# Windows platform adapter. Mutable state is carried in one explicit hashtable.
function New-WindowsWorkflowContext {
    param([hashtable]$Options)
    $Required = @('RepoRoot', 'SessionId', 'DryRun', 'PlanOnly', 'NoChinaMirrors', 'ResultsPath', 'OnlyStage', 'FromStage', 'ConfigRoot', 'BackupRoot', 'ProgramFiles', 'VsInstallerRoot', 'GitConfigPaths')
    foreach ($Key in $Required) { if (-not $Options.ContainsKey($Key)) { throw "Missing workflow context field $Key" } }
    foreach ($Key in $Options.Keys) { if ($Key -cnotin ($Required + @('Resume','MirrorsExplicit','ProfileName','ProfileExplicit'))) { throw "Unknown workflow context field $Key" } }
    $Context = @{}
    foreach ($Key in $Required) { $Context[$Key] = $Options[$Key] }
    if ($Context.SessionId -cnotmatch '^[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}$') { throw 'Invalid session ID' }
    foreach ($Key in @('DryRun', 'PlanOnly', 'NoChinaMirrors')) { if ($Context[$Key] -isnot [bool]) { throw "Invalid boolean context field $Key" } }
    $Context.Resume = $Options.Resume; $Context.MirrorsExplicit = $Options.MirrorsExplicit
    $Context.ProfileExplicit = $Options.ProfileExplicit
    $Context.ProfileName = if ($Options.ProfileName) { $Options.ProfileName } else { 'windows' }
    $Context.SessionPath = Join-Path (Resolve-ApplyRoot $Context.BackupRoot) "workflow-$($Context.SessionId)"
    $Context.InstallContext = @{ DryRun = [bool]$Context.DryRun; ProgramFiles = $Context.ProgramFiles; VsInstallerRoot = $Context.VsInstallerRoot }
    $Context.Roots = @{ home=$env:USERPROFILE; app_data=$env:APPDATA; local_app_data=$Context.ConfigRoot }
    $Context.GitSettings = @() # Personal identity is configured locally by the operator.
    $Context
}
function Initialize-WindowsWorkflow {
    param([hashtable]$Context)
    if ($Context.ResultsPath) { $Context.ResultsPath = [IO.Path]::GetFullPath($Context.ResultsPath) }
    $Prepared = Invoke-DotfilesRequest workflow-preflight-native @{
        style='windows';native_shell=(Get-Process -Id $PID).Path;native_context=$Context
    }
    foreach ($Property in $Prepared.PSObject.Properties) { $Context[$Property.Name] = $Property.Value }
    $Context.Profile = ConvertTo-DotfilesRecord $Context.Profile
    $Context.InstallContext = ConvertTo-DotfilesRecord $Context.InstallContext
    $Context.InstallPlan = @($Context.InstallPlan | ForEach-Object { ConvertTo-DotfilesRecord $_ })
}
function Show-WindowsWorkflowPlan {
    param([hashtable]$Context)
    Write-Output "Workflow session: $($Context.SessionId) (profile=$($Context.ProfileName))"
    foreach ($Stage in $Context.StagePlan) {
        if (-not $Stage.Enabled) { Write-Output "Stage $($Stage.Id): skipped ($($Stage.Reason))"; continue }
        Write-Output "Stage $($Stage.Id):"
        switch -CaseSensitive ($Stage.Action) {
            'packages' { Show-InstallPlanExplanation $Context.InstallPlan windows $Context.Profile.install (Join-Path $Context.RepoRoot 'software/items'); ConvertTo-InstallPlanText -Plan $Context.InstallPlan -Envelope }
            default { throw "Unsupported Windows action $($Stage.Action)" }
        }
    }
}
function Get-WindowsWorkflowActions {
    @{
        packages = {
            param($Context, $Report, $StageResultPath)
            $null = Invoke-DotfilesRequest workflow-packages-native @{
                style='windows';native_shell=(Get-Process -Id $PID).Path;native_context=$Context;report=$Report
            } -Stream
        }

    }
}
function Invoke-WindowsWorkflow {
    param([hashtable]$Options)
    $Context = New-WindowsWorkflowContext $Options
    Initialize-WindowsWorkflow $Context
    if ($Context.PlanOnly) { Show-WindowsWorkflowPlan $Context; return }
    Invoke-WorkflowStages -Context $Context
}
