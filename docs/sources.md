# Sources and reproduction

All facts in this repository come from one of: a pmaports file read live on
2026-12-08, a measurement captured in the AINAOS repository, or a public
kernel/engine repository. No number is invented; estimates are labelled as
estimates.

## postmarketOS / pmaports

| What | URL |
|---|---|
| pmaports project | https://gitlab.com/postmarketOS/pmaports |
| Device tree listing (API) | `https://gitlab.com/api/v4/projects/postmarketOS%2Fpmaports/repository/tree?path=device/testing&per_page=100` |
| Recursive tree (API) | `https://gitlab.com/api/v4/projects/postmarketOS%2Fpmaports/repository/tree?recursive=true&per_page=100&page=N` |
| hollyss deviceinfo | https://gitlab.com/postmarketOS/pmaports/-/raw/master/device/testing/device-sony-hollyss/deviceinfo |
| hollyss device APKBUILD | https://gitlab.com/postmarketOS/pmaports/-/raw/master/device/testing/device-sony-hollyss/APKBUILD |
| hollyss kernel APKBUILD | https://gitlab.com/postmarketOS/pmaports/-/raw/master/device/testing/linux-sony-hollyss/APKBUILD |
| hollyss kernel config | https://gitlab.com/postmarketOS/pmaports/-/raw/master/device/testing/linux-sony-hollyss/config-sony-hollyss.aarch64 |

API HEAD reported at inspection time:
`817ed870e92a64963d926354fb74c75090811fcc`. The API may serve a cached
mirror; the raw file contents above are authoritative for the quoted values.

Reproduce the audit:

```bash
python3 scripts/audit_pmaports.py
```

The postmarketOS wiki (`wiki.postmarketos.org`) is protected by Anubis and
cannot be fetched by a plain HTTP client. Everything quoted here comes from
pmaports source files, not the wiki.

## Kernel sources

| What | URL / path |
|---|---|
| Mainline MT6795 SoC DTS | `arch/arm64/boot/dts/mediatek/mt6795.dtsi` |
| Mainline MT6795 EVB | `arch/arm64/boot/dts/mediatek/mt6795-evb.dts` |
| Mainline Xperia M5 | `arch/arm64/boot/dts/mediatek/mt6795-sony-xperia-m5.dts` |
| hollyss vendor kernel fork | https://github.com/empyreal96/linux-sony-hollyss-kernel-3.10 |
| Local MTK reference tree | `STUFF/MTK SOURCE CODE/MT6795.kernel-master.zip` (lcsh6795_lwt_cu/l) |
| BLU stock DTB (decompiled) | AINAOS repo: `blu-xl/docs/reference/stock_boot.dts` |

## The inference engine

| What | URL |
|---|---|
| TIE (formerly llm.asm) | https://github.com/jpr5/llm.asm |
| Upstream x86-64 engine | https://github.com/alesha-pro/llm.asm |

Quoted: a static ARM64 engine of about 95 KB with no libc and no runtime
dependencies, stock GGUF loading, and an OpenAI-compatible server. The
bare-metal UEFI image is for AWS/Azure/GCP hardware, not for LK/MT6795.

## BLU Pure XL measurements

All from the AINAOS repository (captured on the physical device):

| File | Content |
|---|---|
| `docs/hardware/stock-runtime/meminfo.txt` | `MemTotal` 2,775,776 kB, swap 524,284 kB |
| `docs/hardware/stock-runtime/iomem.txt` | System RAM `0x40000000–0xEBFFFFFF`, `0xF0200000–0xF1FBFFFF` |
| `docs/hardware/stock-runtime/cmdline.txt` | `lcm=1-gn_smd_s6e3ha0_wqhd`, `vram=67108864`, `vmalloc=496M` |
| `docs/hardware/stock-runtime/fb.txt` | `mtkfb`, 1440×2560, 32 bpp |
| `docs/hardware/stock-runtime/uname.txt` | Linux `3.10.72+` |
| `docs/hardware/boot-entry.md` | boot header, addresses, page size |
| `docs/hardware/lk-notes.md` | panel name, UART3 console, fastboot strings |
| `device/blu-pure-xl/scatter.txt` | partition table |

## Caveats

- The pmaports audit is a point-in-time snapshot. A future BLU port may
  appear; re-run the script before relying on "no device package exists".
- Mainline MT6795 support is partial and moving; the DTS file list was read
  from the current `torvalds/linux` tree.
- Kernel and panel claims about the hollyss tree come from its config and
  APKBUILD, not from a successful build on the BLU. The port plan exists
  precisely because that build has not been done.
