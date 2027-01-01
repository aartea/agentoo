# Third-party software

The Apache License 2.0 in `LICENSE` covers Agentoo's own source code only. This repository
contains no third-party code. **The ISO does**: it is an aggregate of separately licensed
programs, and each keeps its own license.

| Component in the ISO | Source | License |
| --- | --- | --- |
| Root filesystem and the programs in the initramfs | Official Gentoo Stage 3, pinned in `inputs.lock` | Per package, listed in `licenses/packages.tsv` on the ISO |
| Linux kernel and modules | Official Gentoo minimal install CD, pinned in `inputs.lock` | GPL-2.0-only with the Linux syscall note; individual files may differ |
| GRUB boot image | The build host's GRUB package, not Gentoo | GPL-3.0-or-later |

`build.py` writes `packages.tsv` from Portage's own database on every build, so it always
matches the image. Abbreviations are Gentoo's names, defined in
<https://gitweb.gentoo.org/repo/gentoo.git/tree/licenses>. They are what Gentoo declares for
each package, not an independent audit.

## Before distributing an ISO

Sharing the source repository needs none of this. Giving the ISO to other people does, because
it contains GPL and LGPL binaries. Still to do before the first public image:

- [ ] Provide the corresponding source for the exact kernel, GRUB and Stage 3 packages, or a
  valid written offer. Gentoo's mirrors drop old files, so do not rely on linking to them.
- [ ] Include the full license texts. Stage 3 ships only some of them.
- [ ] Review Gentoo's [name and logo guidelines](https://www.gentoo.org/inside-gentoo/foundation/name-logo-guidelines.html)
  for the use of "Gentoo", and of the similar name "Agentoo".

This is an engineering checklist, not legal advice.
