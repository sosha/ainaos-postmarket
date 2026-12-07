#!/usr/bin/env python3
"""Reproduce the pmaports audit in docs/01-pmaports-audit.md.

Lists every device package in device/{main,community,testing,archived},
flags MediaTek/MT6795 candidates, and prints the Sony Xperia M5 (hollyss)
deviceinfo and kernel package metadata.

Usage: python3 scripts/audit_pmaports.py
Requires only the standard library.
"""

import json
import re
import sys
import urllib.request

API = "https://gitlab.com/api/v4/projects/postmarketOS%2Fpmaports"
RAW = "https://gitlab.com/postmarketOS/pmaports/-/raw/master"
UA = {"User-Agent": "ainaos-postmarket-audit/1.0"}


def get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def tree(recursive: bool = True) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        url = f"{API}/repository/tree?per_page=100&page={page}"
        if recursive:
            url += "&recursive=true"
        try:
            batch = json.loads(get(url))
        except Exception as e:  # noqa: BLE001
            print(f"warning: {url}: {e}", file=sys.stderr)
            break
        if not isinstance(batch, list) or not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def main() -> int:
    entries = tree()
    if not entries:
        print("no tree entries returned", file=sys.stderr)
        return 1

    devices = sorted(
        {
            p.split("/")[2]
            for p in (e.get("path", "") for e in entries)
            if re.match(r"^device/(main|community|testing|archived)/device-[^/]+$", p)
        }
    )
    print(f"device packages: {len(devices)}")

    mtk = [d for d in devices if re.search(r"mt6|mediatek|holly|hermes|meizu|gionee|blu|allview|elife|vernee|wingtech|letv|ulefone|doogee|blackview|oukitel|cubot|umidigi|elephone", d)]
    print("MediaTek-ish candidates:")
    for d in mtk:
        print(f"  {d}")

    exact = [d for d in devices if re.search(r"mt6795|holly|gionee|blu|allview|elife", d)]
    print("MT6795 / BLU-family matches:")
    for d in exact or ["(none)"]:
        print(f"  {d}")

    for path in (
        "device/testing/device-sony-hollyss/deviceinfo",
        "device/testing/linux-sony-hollyss/APKBUILD",
    ):
        print(f"\n--- {path} ---")
        try:
            print(get(f"{RAW}/{path}").decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            print(f"error: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
