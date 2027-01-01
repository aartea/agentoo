#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
"""Boot agentoo.iso in QEMU and check the v0.1.0 milestone. No network, no root needed.

Every disk is a new file in a temporary directory. Usage: tests/boot.py [ISO] [--log DIR]
"""
import argparse, os, re, select, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TIMEOUT = int(os.environ.get("AGENTOO_TEST_TIMEOUT", "240"))  # software emulation is slow
UUID4 = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
PROMPT = r"agent@agentoo:\S+\$ $"


class VM:
    def __init__(self, cmd, cwd, log):
        self.p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT)
        self.buf, self.log = "", open(log, "wb")
        self.t0 = time.time()

    def expect(self, pattern, timeout=TIMEOUT):
        end = time.time() + timeout
        while True:
            m = re.search(pattern, self.buf)
            if m:
                seen, self.buf = self.buf[:m.end()], self.buf[m.end():]
                return seen
            if not select.select([self.p.stdout], [], [], max(0, end - time.time()))[0]:
                raise AssertionError(f"timed out waiting for {pattern!r}; last output:\n{self.buf[-1500:]}")
            data = os.read(self.p.stdout.fileno(), 65536)
            if not data:
                raise AssertionError(f"VM exited while waiting for {pattern!r}; last output:\n{self.buf[-1500:]}")
            self.log.write(data)
            self.log.flush()
            self.buf += data.decode(errors="replace").replace("\r", "")
            self.buf = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", self.buf)

    def send(self, text):
        self.p.stdin.write(text.encode())
        self.p.stdin.flush()

    def menu(self):
        self.expect("press s")
        self.send("s")

    def login(self):
        self.menu()
        seen = self.expect(PROMPT)
        print(f"     (prompt after {time.time() - self.t0:.0f}s)")
        self.send("stty cols 500\n")  # keep echoed commands on one line
        self.expect(PROMPT)
        return seen

    def sh(self, cmd):
        """Run a guest command; return (output, exit status)."""
        self.send(cmd + '; echo "rc=$?"\n')
        self.expect(re.escape('echo "rc=$?"') + r"\s*\n")
        seen = self.expect(r"(?m)^rc=\d+\n")
        self.expect(PROMPT)
        out, rc = seen.rsplit("rc=", 1)
        return out, int(rc)

    def poweroff(self):
        self.send("exit\n")
        self.expect("unmounted cleanly")
        self.p.wait(60)

    def kill(self):
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGKILL)
        self.p.wait()
        self.log.close()


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what}", flush=True)
    if not ok:
        raise AssertionError(f"{what}\n{detail}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("iso", nargs="?", type=Path, default=REPO / "agentoo.iso")
    ap.add_argument("--log", type=Path)
    args = ap.parse_args()
    d = Path(tempfile.mkdtemp(prefix="agentoo-test."))
    logs = args.log or d
    logs.mkdir(parents=True, exist_ok=True)
    (d / "agentoo.iso").symlink_to(args.iso.resolve(strict=True))
    shutil.copy(REPO / "vm.sh", d)
    vms = []

    def boot(name, disks=None):
        """disks=None uses vm.sh exactly as a person would; otherwise attach these files.
        A "+" before a name marks it as a new disk to format."""
        if disks is None:
            cmd = ["bash", "vm.sh", "serial"]
        else:
            cmd = ["qemu-system-x86_64", "-m", "2048", "-smp", "2", "-nic", "none", "-boot", "d",
                   "-cdrom", "agentoo.iso", "-display", "none", "-serial", "mon:stdio"]
            if os.access("/dev/kvm", os.R_OK | os.W_OK):
                cmd += ["-accel", "kvm", "-cpu", "host"]
            for i, f in enumerate(disks):
                cmd += ["-drive", f"file={f.lstrip('+')},format=raw,if=none,id=d{i}",
                        "-device", f"virtio-blk-pci,drive=d{i}" + (",serial=AGENTOO-NEW" if f[0] == "+" else "")]
        print(f"---- {name}", flush=True)
        vms.append(VM(cmd, d, logs / f"{name}.log"))
        return vms[-1]

    def disk(name, *mkfs):
        with open(d / name, "wb") as f:
            f.truncate(64 << 20)
        if mkfs:
            subprocess.run([*mkfs, str(d / name)], check=True, capture_output=True,
                           env={**os.environ, "PATH": os.environ["PATH"] + ":/sbin:/usr/sbin"})
        return name

    def refuses(name, disks, message):
        before = [(d / f.lstrip('+')).read_bytes() for f in disks]
        vm = boot(name, disks)
        vm.menu()
        vm.expect("Agentoo stopped: " + message)
        vm.kill()
        check(f"refused: {message}", True)
        check("disks not written", before == [(d / f.lstrip('+')).read_bytes() for f in disks])

    try:
        subprocess.run(["bash", "vm.sh", "create"], cwd=d, check=True)
        before = (d / "state.img").stat()
        again = subprocess.run(["bash", "vm.sh", "create"], cwd=d, capture_output=True)
        after = (d / "state.img").stat()
        check("second create refuses and leaves the disk alone", again.returncode != 0 and
              (before.st_ino, before.st_mtime_ns) == (after.st_ino, after.st_mtime_ns))

        vm = boot("first-boot")
        check("starts uninitialized", "Uninitialized" in vm.login())
        check("session is uid 1000 with no other groups",
              vm.sh("id")[0].strip() == "uid=1000(agent) gid=1000(agent) groups=1000(agent)")
        out, _ = vm.sh("findmnt -no SOURCE,OPTIONS /home/agent")
        check("home is on the state disk, nodev nosuid noexec", out.startswith("/dev/vda") and
              all(o in out for o in ("nodev", "nosuid", "noexec")), out)
        out, _ = vm.sh("grep -E '^(CapPrm|CapEff|CapAmb)' /proc/self/status")
        check("session has no capabilities", out.count("0000000000000000") == 3, out)
        out, _ = vm.sh("findmnt -rno TARGET,OPTIONS | grep -v nosuid")
        check("every mount is nosuid", out.strip() == "", out)
        check("cannot read the state disk directly", vm.sh("head -c1 /dev/vda")[1] != 0)
        out, rc = vm.sh("emerge --version")
        check("upstream Portage runs", rc == 0 and "Portage" in out, out)
        check("no network device but loopback", vm.sh("ls /sys/class/net")[0].split() == ["lo"])
        print("     " + vm.sh("cat /etc/gentoo-release /etc/agentoo-release 2>/dev/null")[0].strip().replace("\n", "\n     "))
        print("     " + vm.sh("free -m | sed -n 2p")[0].strip())
        for cmd in ("agentctl init Atlas", 'agentctl remember "reboot probe 001"',
                    "echo persistent > ~/projects/probe", "touch /tmp/ephemeral", "sync"):
            out, rc = vm.sh(cmd)
            check(cmd, rc == 0, out)
        out, _ = vm.sh("agentctl status")
        ident = re.search(rf"(?m)^id ({UUID4})$", out)
        check("identity has a UUIDv4", ident is not None, out)
        ident = ident[1]
        out, rc = vm.sh("cd ~/projects; cp /bin/true t; ./t; r=$?; printf 'echo via bash' > s; bash s; rm t s; cd; (exit $r)")
        check("standard profile: workspace programs do not execute directly",
              rc == 126 and "Permission denied" in out and "via bash" in out, out)
        # A job still holding the home open must not prevent a clean unmount.
        vm.sh("(cd ~/projects; trap '' TERM HUP; exec sleep 9999 > held) & sleep 1")
        vm.poweroff()
        check("powers off cleanly with a background job holding the disk", vm.p.returncode == 0)
        fsck = subprocess.run(["e2fsck", "-fn", str(d / "state.img")], capture_output=True, text=True,
                              env={**os.environ, "PATH": os.environ["PATH"] + ":/sbin:/usr/sbin"})
        check("state disk is clean", fsck.returncode == 0, fsck.stdout)

        vm = boot("second-boot")
        seen = vm.login()
        check("identity survived, name and id", "\nAtlas\n" in seen and f"\nid {ident}\n" in seen, seen)
        check("memory survived, exactly", re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\treboot probe 001\n",
            vm.sh("agentctl recall | sed 's/\\t/<TAB>/'")[0].replace("<TAB>", "\t")) is not None)
        check("workspace survived", vm.sh("cat ~/projects/probe")[0] == "persistent\n")
        check("system did not", vm.sh("test ! -e /tmp/ephemeral")[1] == 0)
        out, rc = vm.sh("agentctl init Other")
        check("second init refuses", rc != 0 and "Identity exists" in out, out)
        check("identity unchanged", f"Atlas\nid {ident}\n" in vm.sh("agentctl status")[0])
        vm.sh('agentctl remember "before power cut"')
        vm.kill()  # no sync, no shutdown

        vm = boot("after-power-cut")
        vm.login()
        out, _ = vm.sh("agentctl recall")
        check("memory survives a power cut", "reboot probe 001" in out and "before power cut" in out, out)
        # Turn the disk into one written by the first prototype, then reboot.
        vm.sh("rm identity.json; echo Atlas > identity")
        vm.poweroff()

        vm = boot("legacy-disk")
        seen = vm.login()
        new = re.search(rf"(?m)^Atlas\nid ({UUID4})$", seen)
        check("legacy identity upgraded at boot", new is not None and new[1] != ident, seen)
        out, _ = vm.sh("grep origin identity.json; cat identity; agentctl recall")
        check("origin recorded, old file and memory kept",
              '"legacy"' in out and "\nAtlas\n" in out and "reboot probe 001" in out, out)
        vm.poweroff()

        good = ("mkfs.ext4", "-q", "-L", "AGENTOO")
        refuses("no-disk", [], "No state disk")
        refuses("wrong-label", [disk("wrong.img", "mkfs.ext4", "-q", "-L", "OTHER")], "Wrong volume label")
        refuses("blank-disk", [disk("blank.img")], "Wrong volume label")
        refuses("two-state-disks", [disk("a.img", *good), disk("b.img", *good)], "More than one disk")

        # Creation by the guest, for hosts without ext4 tools.
        disk("guest.img")
        vm = boot("guest-creates-disk", ["+guest.img"])
        vm.menu()
        vm.expect("State disk created")
        vm.p.wait(60)
        vm = boot("guest-created-disk", ["guest.img"])
        check("disk made by the guest works", "Uninitialized" in vm.login())
        check("and takes an identity", vm.sh("agentctl init Atlas")[1] == 0)
        vm.poweroff()
        refuses("format-existing", ["+guest.img"], "Disk is not empty")
        disk("last-byte.img")
        with open(d / "last-byte.img", "r+b") as f:
            f.seek(-1, os.SEEK_END)
            f.write(b"x")
        refuses("format-nonzero", ["+last-byte.img"], "Disk is not empty")
        refuses("format-two-disks", ["+" + disk("c.img"), "guest.img"], "To create a state disk, attach only")
    except AssertionError as e:
        print(f"FAIL {e}\nlogs: {logs}", file=sys.stderr)
        sys.exit(1)
    finally:
        for vm in vms:
            vm.kill()
    shutil.rmtree(d, ignore_errors=True)
    print("PASS")


if __name__ == "__main__":
    main()
