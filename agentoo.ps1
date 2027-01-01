# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
<#
.SYNOPSIS
Run Agentoo in QEMU on Windows. See docs/WINDOWS.md.
.DESCRIPTION
Keep this script in a folder with one agentoo*.iso. The state disk is state.img, beside it.

  .\agentoo.ps1 check     Show what was found and verify the ISO checksum
  .\agentoo.ps1 create    Make state.img once. Never replaces an existing one
  .\agentoo.ps1 start     Boot with state.img
  .\agentoo.ps1 nodisk    Boot without a disk, to see Agentoo refuse

No administrator rights are needed and no physical disk is touched.
.PARAMETER Accel
tcg (default) is software emulation and needs no Windows features. whpx is faster, but needs
the Windows Hypervisor Platform feature.
.PARAMETER Qemu
Path to qemu-system-x86_64.exe, if it is not found automatically.
.PARAMETER QemuArgs
Extra QEMU arguments, for troubleshooting.
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)][ValidateSet('check', 'create', 'start', 'nodisk')][string]$Command = 'start',
    [ValidateSet('tcg', 'whpx')][string]$Accel = 'tcg',
    [string]$Qemu,
    [string[]]$QemuArgs = @()
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$dir = $PSScriptRoot
$state = Join-Path $dir 'state.img'
$stateSize = 2GB

function Stop-Agentoo([string]$Message) {
    Write-Host "agentoo: $Message" -ForegroundColor Red
    exit 1
}

function Find-Qemu {
    if ($Qemu) {
        if (Test-Path -LiteralPath $Qemu -PathType Leaf) { return (Resolve-Path -LiteralPath $Qemu).ProviderPath }
        Stop-Agentoo "QEMU not found at $Qemu"
    }
    $cmd = Get-Command 'qemu-system-x86_64' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Path }
    if ($env:ProgramFiles) {
        $default = Join-Path $env:ProgramFiles 'qemu\qemu-system-x86_64.exe'
        if (Test-Path -LiteralPath $default) { return $default }
    }
    Stop-Agentoo 'QEMU not found. Install it with: winget install --id SoftwareFreedomConservancy.QEMU --exact'
}

function Find-Iso {
    $isos = @(Get-ChildItem -LiteralPath $dir -Filter 'agentoo*.iso' -File)
    if ($isos.Count -ne 1) { Stop-Agentoo "Need exactly one agentoo*.iso in $dir, found $($isos.Count)" }
    return $isos[0].Name
}

# An Agentoo state disk is ext4 (magic 0xEF53) with the volume label AGENTOO.
function Test-StateDisk([string]$Path) {
    $b = New-Object byte[] 136
    $f = [IO.File]::Open($Path, 'Open', 'Read', 'ReadWrite')
    try {
        [void]$f.Seek(1024, 'Begin')
        if ($f.Read($b, 0, 136) -ne 136) { return $false }
    } finally { $f.Close() }
    $label = [Text.Encoding]::ASCII.GetString($b, 120, 16).TrimEnd([char]0)
    return ($b[56] -eq 0x53 -and $b[57] -eq 0xEF -and $label -ceq 'AGENTOO')
}

# Runs QEMU from $dir with plain file names, so spaces and commas in the path do not matter.
function Invoke-Vm([string]$Disk, [string]$Serial) {
    $exe = Find-Qemu
    $vm = @('-m', '2048', '-smp', '2', '-nic', 'none', '-boot', 'd', '-cdrom', (Find-Iso),
        '-serial', 'file:serial.log')
    if ($Accel -eq 'whpx') { $vm += @('-accel', 'whpx,kernel-irqchip=off') } else { $vm += @('-accel', 'tcg') }
    if ($Disk) {
        $device = 'virtio-blk-pci,drive=state'
        if ($Serial) { $device += ",serial=$Serial" }
        $vm += @('-drive', "file=$Disk,format=raw,if=none,id=state", '-device', $device)
    }
    $vm += $QemuArgs
    # QEMU does not lock disk images on Windows. Two VMs on one disk would destroy it.
    try { $lock = [IO.File]::Open((Join-Path $dir 'state.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
    catch { Stop-Agentoo 'Another Agentoo VM is already running from this folder' }
    Push-Location -LiteralPath $dir
    try {
        & $exe $vm | Out-Host
        return $LASTEXITCODE
    } finally {
        Pop-Location
        $lock.Close()
    }
}

switch ($Command) {
    'check' {
        $exe = Find-Qemu
        Write-Host "QEMU   $exe"
        Write-Host "       $(@(& $exe --version)[0])"
        $iso = Find-Iso
        $hash = (Get-FileHash -LiteralPath (Join-Path $dir $iso) -Algorithm SHA256).Hash.ToLowerInvariant()
        Write-Host "ISO    $iso"
        Write-Host "       sha256 $hash"
        $sums = Join-Path $dir 'SHA256SUMS'
        if (Test-Path -LiteralPath $sums) {
            $want = @(Get-Content -LiteralPath $sums | Where-Object { ($_ -split '\s+', 2)[1] -eq $iso })
            if ($want.Count -ne 1) { Stop-Agentoo "SHA256SUMS does not list $iso" }
            if (($want[0] -split '\s+', 2)[0] -ne $hash) { Stop-Agentoo 'The ISO is damaged: its checksum does not match SHA256SUMS. Extract or copy it again' }
            Write-Host '       matches SHA256SUMS' -ForegroundColor Green
        } else { Write-Host '       SHA256SUMS not found, so not verified' -ForegroundColor Yellow }
        if (-not (Test-Path -LiteralPath $state)) { Write-Host 'Disk   none yet. Run: .\agentoo.ps1 create' }
        elseif (Test-StateDisk $state) { Write-Host 'Disk   state.img is an Agentoo state disk' }
        else { Stop-Agentoo 'state.img is not an Agentoo state disk' }
    }
    'create' {
        if (Test-Path -LiteralPath $state) { Stop-Agentoo 'state.img already exists. It will not be replaced' }
        $new = Join-Path $dir 'state.new.img'
        # Left by an interrupted create; it never held anything. Fails if a VM is using it.
        if (Test-Path -LiteralPath $new) { Remove-Item -LiteralPath $new }
        $f = [IO.File]::Open($new, 'CreateNew', 'Write', 'None')
        try { $f.SetLength($stateSize) } finally { $f.Close() }
        Write-Host 'Agentoo will now format the new disk and close by itself. This can take a minute.'
        $code = Invoke-Vm 'state.new.img' 'AGENTOO-NEW'
        if ($code -ne 0 -or -not (Test-StateDisk $new)) {
            Remove-Item -LiteralPath $new
            Stop-Agentoo "The disk was not created (QEMU exit code $code). See Troubleshooting in docs/WINDOWS.md"
        }
        [IO.File]::Move($new, $state)   # throws rather than replace
        Write-Host 'Created state.img. Next: .\agentoo.ps1 start' -ForegroundColor Green
    }
    'start' {
        if (-not (Test-Path -LiteralPath $state)) { Stop-Agentoo 'state.img not found. Run: .\agentoo.ps1 create' }
        if (-not (Test-StateDisk $state)) { Stop-Agentoo 'state.img is not an Agentoo state disk' }
        Write-Host 'Type "exit" in Agentoo to shut down. Closing the window is like cutting the power.'
        $code = Invoke-Vm 'state.img' ''
        if ($code -ne 0) { Stop-Agentoo "QEMU stopped with exit code $code" }
    }
    'nodisk' {
        Write-Host 'Expect: "Agentoo stopped: No state disk". Then close the window.'
        $code = Invoke-Vm '' ''
        if ($code -ne 0) { Stop-Agentoo "QEMU stopped with exit code $code" }
    }
}
