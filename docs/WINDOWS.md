# Testing Agentoo on Windows

About 20 minutes. It needs Windows 10 or 11 (64-bit), 2 GB of free memory and about 3 GB of free
disk. Agentoo runs in a window from ordinary files. It never touches your physical disks, and only
installing QEMU asks for administrator rights.

Each **Expect** is a pass condition. If one fails, note the step and see
[Troubleshooting](#troubleshooting).

## 1. Set up

1. Install QEMU from PowerShell, then **close PowerShell and open it again**:

       winget install --id SoftwareFreedomConservancy.QEMU --exact

2. Make a folder outside OneDrive, such as `C:\agentoo`, holding `agentoo.ps1`, **one**
   `agentoo*.iso`, and `SHA256SUMS` if you have it. In a test kit, extract everything there.
3. In PowerShell:

       cd C:\agentoo
       Set-ExecutionPolicy -Scope Process Bypass
       .\agentoo.ps1 check

   The second line applies only to this window. Repeat it if you open a new one.

   **Expect** your QEMU version and, with `SHA256SUMS`, `matches SHA256SUMS`.

## 2. Create the persistent disk

    .\agentoo.ps1 create

**Expect** a QEMU window that closes by itself, then `Created state.img`. Run it a second time.
**Expect** `state.img already exists. It will not be replaced`.

## 3. First boot

    .\agentoo.ps1 start

Leave the boot menu alone. Within about a minute, **expect** `Uninitialized` and the prompt
`agent@agentoo:~$`. Click in the window and type:

    agentctl init Atlas
    agentctl remember "reboot probe 001"
    echo persistent > ~/projects/probe
    touch /tmp/ephemeral
    agentctl status

**Expect** `Atlas` and an `id` line. **Write down the first 8 characters of the id.** Then:

    exit

**Expect** the window to close by itself.

## 4. Reboot

Run `.\agentoo.ps1 start` again.

| Type | Expect |
| --- | --- |
| (nothing; read the screen) | `Atlas` and **the same id** |
| `agentctl recall` | `reboot probe 001` |
| `cat ~/projects/probe` | `persistent` |
| `ls /tmp/ephemeral` | `No such file or directory` |
| `agentctl init Other` | `Identity exists` |

## 5. Power cut

In the same session, type `agentctl remember "before power cut"`. When the prompt returns, **close
the QEMU window with its X button**. Start again and type `agentctl recall`.

**Expect** both notes. Then `exit`.

## 6. Refusal without a disk

    .\agentoo.ps1 nodisk

**Expect** `Agentoo stopped: No state disk`. Close the window.

## 7. Optional: hardware acceleration

Steps 1 to 6 use software emulation, which works on any PC. QEMU can also use the Windows
Hypervisor Platform. This is a speed test, **not a release requirement**. Turning the feature on can
affect VirtualBox, VMware and some games' anti-cheat.

1. In PowerShell **as administrator**, then restart Windows:

       Enable-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform

2. `.\agentoo.ps1 start -Accel whpx`, and repeat step 4.

To undo it, use `Disable-WindowsOptionalFeature` with the same arguments and restart.

## Report the result

Send the output of `.\agentoo.ps1 check`, pass or fail for steps 2 to 7, and roughly how long the
first boot took. For a failure, add a screenshot and `serial.log` from the same folder.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| `running scripts is disabled` or `not digitally signed` | Run `Set-ExecutionPolicy -Scope Process Bypass` in this window. If company policy blocks it, use a PC you manage |
| `QEMU not found` | Open a new PowerShell window. If it remains, add `-Qemu "C:\Program Files\qemu\qemu-system-x86_64.exe"` |
| winget is missing or fails | Use the Windows installer linked from [qemu.org](https://www.qemu.org/download/#windows) |
| `The ISO is damaged` | Extract or download it again |
| `Need exactly one agentoo*.iso` | Move other versions out of the folder |
| The mouse is trapped in the window | Ctrl+Alt+G |
| Typing does nothing | Click inside the window. With `-Accel whpx`, go back to the default |
| No prompt after 3 minutes | Close the window and check `serial.log`. Close other heavy programs and try again |
| Window is black or does not open | Add `-QemuArgs '-display','sdl'` |
| WHPX errors, freezes or crashes | Use the default, without `-Accel whpx`. In the firmware settings, Intel VT-x must be on |
| `Another Agentoo VM is already running` | Close the other window. If there is none, end `qemu-system-x86_64.exe` in Task Manager |
| `State disk needs manual repair` | Stop, and keep `state.img` for diagnosis |
| `Agentoo stopped: ...` | The message is the reason. Close the window; nothing else will run |

To back up an agent, shut it down and copy `state.img`. Do not run both copies: they would be the
same agent twice. To start over, shut down and delete or rename `state.img` yourself. The script
never deletes it.
