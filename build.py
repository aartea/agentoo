#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
"""Assemble agentoo.iso from a directory of inputs (default: inputs/, made by fetch.sh).

    stage3.tar.*        root filesystem
    vmlinuz             kernel
    modules/RELEASE/    its modules

Run as an ordinary user. The root filesystem is streamed from tar to SquashFS, never
unpacked on the host, and nothing in it is executed.
"""
import argparse, copy, gzip, hashlib, io, os, posixpath, re, shutil, subprocess, sys
import tarfile, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID = 1000  # Fixed: the state disk records numeric ownership.
# Loaded by initramfs-init. The running system has no other modules.
MODULES = ["virtio_pci", "virtio_blk", "ext4", "ata_piix", "ahci", "sr_mod",
           "isofs", "loop", "squashfs", "overlay"]
INITRAMFS_TOOLS = ["bash", "mount", "mkdir", "sleep", "blkid", "modprobe", "switch_root"]
ROOT_TOOLS = ["bash", "env", "chroot", "setsid", "blkid", "e2fsck", "mount", "umount",
              "mountpoint", "chown", "chmod", "mkdir", "sleep", "sync", "python3", "cmp", "blockdev", "mkfs.ext4"]
BINDIRS = ["usr/bin", "bin", "usr/sbin", "sbin"]
LIBDIRS = ["lib64", "usr/lib64", "lib", "usr/lib"]


def die(msg):
    sys.exit(f"build: {msg}")


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def output(*cmd):
    return run(*cmd, stdout=subprocess.PIPE, text=True).stdout


def only(paths, what):
    paths = list(paths)
    if len(paths) != 1:
        die(f"need exactly one {what}, found {len(paths)}")
    return paths[0]


class Root:
    """Read-only view of the root filesystem tarball."""

    def __init__(self, path):
        self.tar = tarfile.open(path)
        self.index = {}
        for m in self.tar:
            m.name = posixpath.normpath(m.name).lstrip("/")
            if m.name.startswith(".."):
                die(f"unsafe path in root: {m.name}")
            self.index[m.name] = m

    def resolve(self, path):
        """Follow symlinks inside the root. Returns the member, or None."""
        done, todo, hops = [], path.split("/"), 0
        while todo:
            part = todo.pop(0)
            if part in ("", "."):
                continue
            if part == "..":
                done = done[:-1]
                continue
            m = self.index.get("/".join(done + [part]))
            if m is None:
                return None
            if m.issym():
                hops += 1
                if hops > 40:
                    die(f"symlink loop at {path}")
                if m.linkname.startswith("/"):
                    done = []
                todo = m.linkname.split("/") + todo
            else:
                done.append(part)
        return self.index.get("/".join(done))

    def read(self, path):
        m = self.resolve(path)
        if m is None or not (m.isreg() or m.islnk()):
            return None
        if m.islnk():
            return self.read(posixpath.normpath(m.linkname).lstrip("/"))
        return self.tar.extractfile(m).read()

    def tool(self, name):
        for d in BINDIRS:
            data = self.read(f"{d}/{name}")
            if data is not None:
                return data
        die(f"root filesystem lacks {name}")


def write_squashfs(root, replace, out, epoch):
    """Copy the root unchanged except for `replace`: path -> (mode, uid, data or None for a dir)."""
    cmd = ["sqfstar", "-comp", "zstd", "-Xcompression-level", "15", "-no-xattrs", "-quiet",
           "-no-progress", "-root-mode", "755", "-root-uid", "0", "-root-gid", "0", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with tarfile.open(fileobj=proc.stdin, mode="w|", format=tarfile.GNU_FORMAT) as dst:
        for name, m in root.index.items():
            # /dev is devtmpfs at run time.
            if name == "." or name.startswith("dev/") or name in replace:
                continue
            m = copy.copy(m)
            m.pax_headers = {}
            m.uname = m.gname = ""  # else sqfstar maps names through the build host's accounts
            data = root.tar.extractfile(m) if m.isreg() else None
            if m.isreg():
                m.type = tarfile.REGTYPE
            dst.addfile(m, data)
        for name, (mode, uid, data) in replace.items():
            t = tarfile.TarInfo(name)
            t.mode, t.uid, t.gid, t.mtime = mode, uid, uid, epoch
            if data is None:
                t.type = tarfile.DIRTYPE
                dst.addfile(t)
            else:
                t.size = len(data)
                dst.addfile(t, io.BytesIO(data))
    proc.stdin.close()
    if proc.wait():
        die("sqfstar failed")


def additions(root, title, rev, release, digests):
    """Everything Agentoo changes in the upstream root."""
    add = {}

    def append(path, line):
        m, data = root.index.get(path), root.read(path)
        if data is None:
            die(f"root filesystem lacks {path}")
        for entry in data.decode().splitlines():
            f = entry.split(":")
            if f[0] == "agent" or (path in ("etc/passwd", "etc/group") and f[2:3] == [str(ID)]):
                die(f"account agent or id {ID} already exists in {path}")
        add[path] = (m.mode & (0o644 if path in ("etc/passwd", "etc/group") else 0o600), 0,
                     data.rstrip(b"\n") + b"\n" + line.encode() + b"\n")

    append("etc/passwd", f"agent:x:{ID}:{ID}:Agentoo agent:/home/agent:/bin/bash")
    append("etc/group", f"agent:x:{ID}:")
    append("etc/shadow", "agent:!:0::::::")
    if "etc/gshadow" in root.index:
        append("etc/gshadow", "agent:!::")
    for d in ("proc", "sys", "dev", "run", "home", "usr/local", "usr/local/bin"):
        if root.resolve(d) is None:
            add[d] = (0o755, 0, None)
    add["home/agent"] = (0o700, ID, None)
    add["usr/lib/agentoo"] = (0o755, 0, None)
    add["usr/lib/agentoo/init"] = (0o755, 0, (HERE / "init").read_bytes())
    add["usr/local/bin/agentctl"] = (0o755, 0, (HERE / "agentctl").read_bytes())
    info = [title, f"source {rev}", f"kernel {release}"] + [f"{h}  {n}" for n, h in digests.items()]
    add["etc/agentoo-release"] = (0o644, 0, ("\n".join(info) + "\n").encode())
    return add


def package_licenses(root):
    """Name, version and declared license of every package, from Portage's own database."""
    rows = [f"{m.name[11:-8]}\t{' '.join(root.read(m.name).decode().split())}\n"
            for m in root.index.values() if re.fullmatch(r"var/db/pkg/[^/]+/[^/]+/LICENSE", m.name)]
    if not rows:
        die("no package database in the root filesystem")
    return "package\tlicense\n" + "".join(sorted(rows))


def elf_needs(data, tmp):
    probe = tmp / "elf"
    probe.write_bytes(data)
    text = output("readelf", "-dlW", probe)
    return re.findall(r"\(NEEDED\).*\[(.+)\]", text) + \
        re.findall(r"program interpreter: .*/(.+)\]", text)


def initramfs_files(root, moddir, tmp):
    """path -> bytes (file), str (symlink target) or None (directory)."""
    # One bin and one lib directory reachable by every conventional name, so it does not
    # matter whether the root is merged-usr or split-usr.
    files = {"usr": None, "usr/bin": None, "usr/lib": None, "etc": None, "usr/sbin": "bin",
             "usr/lib64": "lib", "bin": "usr/bin", "sbin": "usr/bin", "lib": "usr/lib",
             "lib64": "usr/lib", "proc": None, "sys": None, "dev": None, "run": None,
             "init": (HERE / "initramfs-init").read_bytes(),
             "etc/agentoo-modules": ("\n".join(MODULES) + "\n").encode()}
    queue = []
    for name in INITRAMFS_TOOLS:
        files[f"usr/bin/{name}"] = data = root.tool(name)
        queue += elf_needs(data, tmp)
    while queue:
        lib = queue.pop()
        if f"usr/lib/{lib}" in files:
            continue
        for d in LIBDIRS:
            data = root.read(f"{d}/{lib}")
            if data and data[:5] == b"\x7fELF\x02":  # 64-bit
                break
        else:
            die(f"cannot find library {lib} in the root filesystem")
        files[f"usr/lib/{lib}"] = data
        queue += elf_needs(data, tmp)

    release = moddir.name
    src = tmp / "src"
    shutil.copytree(moddir, src / "lib/modules" / release, symlinks=True)
    run("depmod", "-b", src, release)
    want = set()
    for m in MODULES:
        try:
            lines = output("modprobe", "-d", src, "-S", release, "--show-depends", m)
        except subprocess.CalledProcessError:
            die(f"kernel {release} lacks {m}")
        want |= {l.split()[1] for l in lines.splitlines() if l.startswith("insmod ")}
    # Store modules decompressed, so the guest modprobe needs no optional codecs.
    dst = tmp / "dst"
    base = dst / "lib/modules" / release
    base.mkdir(parents=True)
    for f in ("modules.order", "modules.builtin", "modules.builtin.modinfo"):
        shutil.copy(src / "lib/modules" / release / f, base / f)
    unpack = {".zst": ["zstd", "-dqc"], ".xz": ["xz", "-dc"], ".gz": ["gzip", "-dc"]}
    for path in sorted(want):
        rel = Path(path).relative_to(src)
        target = dst / rel
        data = Path(path).read_bytes()
        if target.suffix in unpack:
            data = run(*unpack[target.suffix], path, stdout=subprocess.PIPE).stdout
            target = target.with_suffix("")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    run("depmod", "-b", dst, release)
    for p in sorted((dst / "lib").rglob("*")):
        files["usr/" + str(p.relative_to(dst))] = None if p.is_dir() else p.read_bytes()
    return files


def cpio(files):
    out = io.BytesIO()

    def entry(name, mode, data, ino):
        raw = name.encode() + b"\0"
        head = [ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(raw), 0]
        out.write(b"070701" + "".join(f"{v:08X}" for v in head).encode() + raw)
        out.write(b"\0" * (-out.tell() % 4) + data)
        out.write(b"\0" * (-out.tell() % 4))

    for ino, name in enumerate(sorted(files), 1):
        data = files[name]
        if data is None:
            entry(name, 0o040755, b"", ino)
        elif isinstance(data, str):
            entry(name, 0o120777, data.encode(), ino)
        else:
            entry(name, 0o100755, data, ino)
    entry("TRAILER!!!", 0, b"", 0)
    return out.getvalue()


def kernel_version(data):
    if data[0x202:0x206] != b"HdrS":
        die("vmlinuz is not an x86 bzImage")
    off = int.from_bytes(data[0x20E:0x210], "little") + 0x200
    return data[off:off + 200].split(b"\0")[0].split(b" ")[0].decode()


GRUB_CFG = """\
set timeout=3
if serial --unit=0 --speed=115200; then
  terminal_input console serial
  terminal_output console serial
fi
menuentry "{title}" {{
  linux /boot/vmlinuz console=ttyS0,115200 console=tty0 quiet
  initrd /boot/initramfs
}}
menuentry "{title} (serial console, press s)" --hotkey=s {{
  linux /boot/vmlinuz console=tty0 console=ttyS0,115200 quiet
  initrd /boot/initramfs
}}
"""


def write_iso(iso, title, grubdir, epoch, out):
    (iso / "boot/grub").mkdir()
    (iso / "boot/grub/grub.cfg").write_text(GRUB_CFG.format(title=title))
    # Not grub-mkrescue: it stamps the build time into the image, and includes whichever
    # firmware targets the build host happens to have installed.
    run("grub-mkimage", "-O", "i386-pc-eltorito", "-d", grubdir, "-p", "/boot/grub",
        "-o", iso / "boot/grub/eltorito.img",
        "biosdisk", "iso9660", "normal", "linux", "serial", "terminal", "test")
    for p in [iso, *iso.rglob("*")]:
        p.chmod(0o755 if p.is_dir() else 0o644)
        os.utime(p, (epoch, epoch))
    run("xorriso", "-report_about", "WARNING", "-as", "mkisofs", "-quiet", "-r",
        "-V", "AGENTOO_ISO", "-o", out, "-b", "boot/grub/eltorito.img", "-no-emul-boot",
        "-boot-load-size", "4", "-boot-info-table", iso)


def git(*args):
    r = subprocess.run(["git", "-C", str(HERE), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("inputs", nargs="?", type=Path, default=HERE / "inputs")
    ap.add_argument("-o", "--output", type=Path, default=HERE / "agentoo.iso")
    ap.add_argument("--grub-dir", type=Path, default=Path("/usr/lib/grub/i386-pc"))
    args = ap.parse_args()

    os.umask(0o022)
    os.environ["LC_ALL"] = "C"
    os.environ["PATH"] += ":/usr/sbin:/sbin"
    if args.output.exists():
        die(f"{args.output} already exists")
    for tool in ("sqfstar", "readelf", "depmod", "modprobe", "zstd", "xz", "gzip",
                 "grub-mkimage", "xorriso"):
        if not shutil.which(tool):
            die(f"missing tool {tool}; see DEPENDENCIES.md")
    if not args.grub_dir.is_dir():
        die(f"missing GRUB i386-pc modules in {args.grub_dir}")
    stage3 = only(args.inputs.glob("stage3.tar.*"), f"{args.inputs}/stage3.tar.*")
    moddir = only((args.inputs / "modules").glob("*/"), f"{args.inputs}/modules/RELEASE")
    kernel = (args.inputs / "vmlinuz").read_bytes()
    if kernel_version(kernel) != moddir.name:
        die(f"kernel is {kernel_version(kernel)} but modules are for {moddir.name}")

    epoch = int(os.environ.get("SOURCE_DATE_EPOCH") or git("log", "-1", "--format=%ct") or 1767225600)
    os.environ["SOURCE_DATE_EPOCH"] = str(epoch)
    version = re.search(r'^VERSION = "(\S+)"$', (HERE / "agentctl").read_text(), re.M)[1]

    with tempfile.TemporaryDirectory(prefix="agentoo.", dir=os.environ.get("TMPDIR", "/var/tmp")) as t:
        tmp = Path(t)
        plain = tmp / "root.tar"  # decompressed once, for random access
        with open(plain, "wb") as f:
            tool = {".xz": "xz", ".zst": "zstd", ".gz": "gzip"}.get(stage3.suffix)
            run(tool or die(f"unsupported compression {stage3.suffix}"), "-dc", stage3, stdout=f)
        root = Root(plain)
        title = f"Agentoo {version}"
        if "etc/gentoo-release" not in root.index:
            die("root filesystem is not Gentoo")
        for name in ROOT_TOOLS:
            root.tool(name)

        iso = tmp / "iso"
        (iso / "boot").mkdir(parents=True)
        (iso / "agentoo").mkdir()
        digests = {stage3.name: sha256(stage3), "vmlinuz": hashlib.sha256(kernel).hexdigest()}
        rev = git("describe", "--always", "--dirty") or "unknown"
        write_squashfs(root, additions(root, title, rev, moddir.name, digests),
                       iso / "agentoo/root.squashfs", epoch)
        (iso / "licenses").mkdir()
        for f in ("LICENSE", "NOTICE", "THIRD_PARTY.md"):
            shutil.copyfile(HERE / f, iso / "licenses" / f)
        (iso / "licenses/packages.tsv").write_text(package_licenses(root))
        (iso / "boot/vmlinuz").write_bytes(kernel)
        (iso / "boot/initramfs").write_bytes(
            gzip.compress(cpio(initramfs_files(root, moddir, tmp)), 9, mtime=0))
        sizes = {p.name: p.stat().st_size for p in iso.rglob("*")
                 if p.is_file() and p.parent.name != "licenses"}
        write_iso(iso, title, args.grub_dir, epoch, tmp / "image.iso")
        shutil.copyfile(tmp / "image.iso", args.output)

    print(title, f"(source {rev}, kernel {moddir.name})")
    for name, size in sizes.items():
        print(f"{size:>12}  {name}")
    print(f"{args.output.stat().st_size:>12}  {args.output.name}")
    print(f"sha256 {sha256(args.output)}")


if __name__ == "__main__":
    main()
