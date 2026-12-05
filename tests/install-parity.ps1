param([string]$Bash = 'bash')
$ErrorActionPreference = 'Stop'
$RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
. (Join-Path $RepoRoot 'lib/install-items.ps1')
Push-Location $RepoRoot
try {
    foreach ($Platform in @('linux.apt', 'linux.dnf', 'linux.pacman', 'macos', 'windows')) {
        foreach ($Mirrors in @($true, $false)) {
            foreach ($Wsl in @($true, $false)) {
                $Arguments = @('install/plan.sh', '--platform', $Platform)
                if ($Mirrors) { $Arguments += '--china-mirrors' } else { $Arguments += '--no-china-mirrors' }
                if ($Wsl) { $Arguments += '--wsl' }
                $BashPlan = @(& $Bash @Arguments)
                if ($LASTEXITCODE -ne 0) { throw "Bash planner failed on $Platform" }
                $PowerShellPlan = @(& ./install/plan.ps1 -Platform $Platform -ChinaMirrors:$Mirrors -NoChinaMirrors:(-not $Mirrors) -Wsl:$Wsl)
                if (($BashPlan -join "`n") -cne ($PowerShellPlan -join "`n")) { throw "Planner mismatch: $Platform mirrors=$Mirrors wsl=$Wsl" }
            }
        }
    }
    Write-Host 'Bash/PowerShell parity passed for 20 platform/source/scope combinations.'
} finally { Pop-Location }
