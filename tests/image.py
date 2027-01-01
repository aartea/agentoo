#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
"""Check that the ISO's root is the upstream Stage 3 plus only the documented changes.

Compares type, mode, numeric owner, size and link target of every entry.
Usage: tests/image.py [ISO [STAGE3]]
"""
import posixpath, subprocess, sys, tarfile, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ADDED = {"etc/agentoo-release", "home/agent", "usr/lib/agentoo", "usr/lib/agentoo/init",
         "usr/local/bin/agentctl"}
CHANGED = {"etc/passwd", "etc/group", "etc/shadow", "etc/gshadow"}

iso = sys.argv[1] if len(sys.argv) > 1 else REPO / "agentoo.iso"
stage3 = sys.argv[2] if len(sys.argv) > 2 else REPO / "inputs/stage3.tar.xz"

upstream = {}
with tarfile.open(stage3) as t:
    for m in t:
        name = posixpath.normpath(m.name).lstrip("/")
        if name == "." or name.startswith("dev/"):
            continue
        if m.islnk():  # a hard link shares its target's inode
            upstream[name] = upstream[posixpath.normpath(m.linkname).lstrip("/")]
            continue
        kind = "l" if m.issym() else "d" if m.isdir() else "-"
        mode = "lrwxrwxrwx" if m.issym() else tarfile.stat.filemode(m.mode | (0o040000 if m.isdir() else 0o100000))
        upstream[name] = (mode, f"{m.uid}/{m.gid}", m.linkname if kind == "l" else m.size if kind == "-" else None)

image = {}
with tempfile.TemporaryDirectory(dir="/var/tmp") as d:
    sq = f"{d}/root.squashfs"
    subprocess.run(["xorriso", "-osirrox", "on", "-indev", str(iso), "-extract",
                    "/agentoo/root.squashfs", sq], check=True, capture_output=True)
    out = subprocess.run(["unsquashfs", "-lln", "-d", "R", sq], check=True, capture_output=True).stdout
for line in out.decode(errors="surrogateescape").splitlines():
    f = line.split(None, 5)
    if len(f) < 6 or not f[5].startswith("R/"):
        continue
    name, _, link = f[5][2:].partition(" -> ")
    image[name] = (f[0], f[1], link if f[0][0] == "l" else int(f[2]) if f[0][0] == "-" else None)

added, removed = image.keys() - upstream.keys(), upstream.keys() - image.keys()
changed = {n for n in image.keys() & upstream.keys() if image[n] != upstream[n]}
ok = added == ADDED and not removed and changed == CHANGED
if not ok:
    print("unexpected added:", sorted(added ^ ADDED)[:20])
    print("unexpected removed:", sorted(removed)[:20])
    for n in sorted(changed ^ CHANGED)[:20]:
        print("unexpected change:", n, upstream[n], "->", image[n])
print(f"{len(upstream)} upstream entries compared:", "PASS" if ok else "FAIL")
sys.exit(not ok)
