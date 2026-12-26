#!/usr/bin/env python3
"""Re-Kernel 소스를 커널 트리에 내장(=y)으로 연결한다. 기준 문구가 하나라도 다르면 아무것도 바꾸지 않고 실패한다."""
import shutil
import sys
from pathlib import Path


def need(ok, msg):
    if not ok:
        sys.exit(f"Re-Kernel: {msg}")


tree, root = Path(sys.argv[1]), Path(sys.argv[2])
src = root / "LKM-Source"
for name in ("Kconfig", "Makefile", "rekernel_main.c", "rekernel_netlink.c", "rekernel_binder.c",
             "rekernel_signal.c", "rekernel_netfilter.c", "rekernel_internal.h", "rekernel.h"):
    need((src / name).is_file(), f"LKM-Source/{name} missing upstream")
dst = tree / "drivers/rekernel"
need(not dst.exists(), "drivers/rekernel already exists")
mk, kc = (src / "Makefile").read_text(), (src / "Kconfig").read_text()
dmk, dkc = (tree / "drivers/Makefile").read_text(), (tree / "drivers/Kconfig").read_text()
need(mk.count("obj-m := rekernel.o") == 1, "unexpected Makefile")
need(kc.count("depends on MODULES") == 1, "unexpected Kconfig")
need("rekernel/" not in dmk and "drivers/rekernel/Kconfig" not in dkc, "already wired")
need(dkc.endswith("\nendmenu\n"), "drivers/Kconfig final menu anchor changed")

shutil.copytree(src, dst)
if (root / "LICENSE").is_file():
    shutil.copy(root / "LICENSE", dst / "LICENSE.rekernel")
mk = mk.replace("obj-m := rekernel.o", "obj-$(CONFIG_REKERNEL) += rekernel.o")
(dst / "Makefile").write_text(mk.rstrip("\n") + "\nccflags-y += -I$(srctree)/drivers/rekernel\n")
kc = kc.replace("depends on MODULES", "depends on ANDROID_VENDOR_HOOKS && NET && NETFILTER")
(dst / "Kconfig").write_text(kc.replace('bool "Re:Kernel module"', 'bool "Re:Kernel built-in"'))
(tree / "drivers/Makefile").write_text(dmk.rstrip("\n") + "\nobj-$(CONFIG_REKERNEL) += rekernel/\n")
(tree / "drivers/Kconfig").write_text(
    dkc[: -len("endmenu\n")] + 'source "drivers/rekernel/Kconfig"\n\nendmenu\n')
print("Re-Kernel: integrated")
