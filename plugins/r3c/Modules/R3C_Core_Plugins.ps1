# =====================================================================================
# R3C WRAITH PROTOCOL - COMMUNITY PLUGIN ENGINE (Modules\R3C_Core_Plugins.ps1)
# =====================================================================================
# Discovers opt-in plugins in <R3C_Root>\Plugins\<Id>\plugin.json and executes them via
# Invoke-R3CArsenalProcess (Standard 7: bounded wait, drained streams, closed stdin)
# inside isolated background runspaces (Standard 5 & 10).

if (-not (Get-Command -Name Invoke-R3CArsenalProcess -CommandType Function -ErrorAction SilentlyContinue)) {
    . ([System.IO.Path]::Combine($PSScriptRoot, 'R3C_Core_Process.ps1'))
}

function Global:Get-R3CPlugins {
    param([string]$PluginsRoot)
    if ([string]::IsNullOrWhiteSpace($PluginsRoot)) {
        $PluginsRoot = [System.IO.Path]::Combine($Global:R3C_Root, 'Plugins')
    }
    $List = [System.Collections.Generic.List[object]]::new()
    try {
        if (-not [System.IO.Directory]::Exists($PluginsRoot)) { return ,$List.ToArray() }
        foreach ($Dir in [System.IO.Directory]::GetDirectories($PluginsRoot)) {
            $ManifestPath = [System.IO.Path]::Combine($Dir, 'plugin.json')
            if (-not [System.IO.File]::Exists($ManifestPath)) { continue }
            try {
                $Raw = [System.IO.File]::ReadAllText($ManifestPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json -ErrorAction Stop
                if ($Raw.SchemaVersion -ne 1 -or [string]::IsNullOrWhiteSpace($Raw.Id) -or [string]::IsNullOrWhiteSpace($Raw.Executable)) { continue }
                $ExecPath = if ([System.IO.Path]::IsPathRooted($Raw.Executable)) {
                    $Raw.Executable
                } else {
                    [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($Dir, $Raw.Executable))
                }
                if (-not [System.IO.File]::Exists($ExecPath)) { continue }

                $AutoRun = [bool]$Raw.RunOnBatchComplete
                if ($null -ne $Global:WraithEnv -and $null -ne $Global:WraithEnv.Config -and $Global:WraithEnv.Config.ContainsKey('Plugins')) {
                    $IniVal = $Global:WraithEnv.Config['Plugins']["$($Raw.Id)_AutoRun"]
                    if ($IniVal -ieq 'True')  { $AutoRun = $true }
                    if ($IniVal -ieq 'False') { $AutoRun = $false }
                }

                $List.Add([PSCustomObject]@{
                    Id                 = "$($Raw.Id)"
                    Name               = if ($Raw.Name) { "$($Raw.Name)" } else { "$($Raw.Id)" }
                    ButtonLabel        = if ($Raw.ButtonLabel) { "$($Raw.ButtonLabel)" } else { "RUN $($Raw.Id.ToUpperInvariant())" }
                    Tooltip            = "$($Raw.Tooltip)"
                    PluginDir          = $Dir
                    ExecutablePath     = $ExecPath
                    Runner             = if ($Raw.Runner) { "$($Raw.Runner)" } else { 'direct' }
                    Arguments          = @($Raw.Arguments)
                    RunOnBatchComplete = $AutoRun
                    TimeoutSeconds     = if ($Raw.TimeoutSeconds -gt 0) { [int]$Raw.TimeoutSeconds } else { 3600 }
                })
            } catch {
                if (Get-Command -Name Write-R3CLog -ErrorAction SilentlyContinue) {
                    Write-R3CLog "[PLUGIN] Skipping invalid manifest ($ManifestPath): $($_.Exception.Message)"
                }
            }
        }
        return ,$List.ToArray()
    } finally {
        $List = $null; $Raw = $null; $ExecPath = $null
    }
}

function Global:Start-R3CPluginJob {
    param(
        [Parameter(Mandatory = $true)]$Plugin,
        [string]$OutputDir,
        [string]$ConfigFile
    )
    if ([string]::IsNullOrWhiteSpace($OutputDir)) {
        $OutputDir = if ($null -ne $Global:R3C_UI -and $null -ne $Global:R3C_UI.OutputBox -and -not [string]::IsNullOrWhiteSpace($Global:R3C_UI.OutputBox.Text)) {
            $Global:R3C_UI.OutputBox.Text.Trim()
        } else {
            $Global:WraithEnv.Paths.DefaultOutput
        }
    }
    if ([string]::IsNullOrWhiteSpace($ConfigFile)) {
        $ConfigFile = [System.IO.Path]::Combine($Global:R3C_Root, 'R3C_Config.ini')
    }

    $ResolvedArgs = [System.Collections.Generic.List[string]]::new()
    foreach ($Arg in @($Plugin.Arguments)) {
        $Val = "$Arg" -replace '\{OUTPUT_DIR\}', $OutputDir -replace '\{CONFIG_FILE\}', $ConfigFile -replace '\{R3C_ROOT\}', $Global:R3C_Root
        $ResolvedArgs.Add('"' + ($Val -replace '"', '\"') + '"')
    }

    $HostExe = $Plugin.ExecutablePath
    $ArgLine = $ResolvedArgs -join ' '
    if ($Plugin.Runner -ieq 'python') {
        $HostExe = 'python'
        $ArgLine = ('"' + $Plugin.ExecutablePath + '" ' + $ArgLine).Trim()
    } elseif ($Plugin.Runner -ieq 'pwsh') {
        $HostExe = 'pwsh'
        $ArgLine = ('-NoProfile -ExecutionPolicy Bypass -File "' + $Plugin.ExecutablePath + '" ' + $ArgLine).Trim()
    }

    $TimeoutMs = [int]$Plugin.TimeoutSeconds * 1000
    $ProcMod   = [System.IO.Path]::Combine($Global:WraithEnv.Paths.Modules, 'R3C_Core_Process.ps1')

    Write-R3CManualLine "[PLUGIN] Starting $($Plugin.Name)..."
    Start-R3CScriptJob -Kind 'Plugin' -Label $Plugin.Name -Tool $Plugin.Id -ScriptBlock {
        param($ProcModPath, $Exe, $ArgsStr, $WaitMs, $CancelFlag)
        . $ProcModPath
        return (Invoke-R3CArsenalProcess -FilePath $Exe -Arguments $ArgsStr -TimeoutMs $WaitMs -StateMatrix $CancelFlag -BelowNormal)
    } -Arguments @($ProcMod, $HostExe, $ArgLine, $TimeoutMs) -SuccessText "$($Plugin.Name) completed." -FailTag 'WARNING'
}
