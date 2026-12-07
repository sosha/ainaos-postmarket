# 04 — RAM budget and the slim-kernel checklist

The BLU has 3 GB nominal. That is not 3 GB usable. This file accounts for the
gap and lists what to turn off so the model gets as much of it as possible.

## Measured baseline (stock Android, 2026-11-30)

| Item | Value | Source |
|---|---|---|
| Nominal DRAM | 3 GB (3072 MiB) | device spec |
| System RAM visible to Linux | `0x40000000–0xEBFFFFFF` = 2752 MiB, plus `0xF0200000–0xF1FBFFFF` = 29.75 MiB | `/proc/iomem` |
| `MemTotal` | 2,775,776 kB = 2711 MiB | `/proc/meminfo` |
| Framebuffer reservation | `vram=67108864` = 64 MiB | kernel cmdline |
| `vmalloc` | 496 MiB (virtual, not physical) | kernel cmdline |
| Stock Android `MemFree` | 78 MB | `/proc/meminfo` |
| Stock Android `Cached` | 387 MB | `/proc/meminfo` |
| Stock Android swap (zram) | 512 MB | `/proc/meminfo` |

### Where the missing ~360 MiB goes

- **66 MiB** gap at `0xEC000000–0xF01FFFFF`: the CCCI/modem reservation
  (`reserve-memory-ccci_md1`, 66 MiB, 32 MiB aligned).
- **~224 MiB** above `0xF1FC0000`: TEE/ATF/modem firmware and the top-of-DRAM
  carve-out. Not usable without re-initialising the secure world, which we
  will not do.
- **~70 MiB** kernel image, page tables, slab and memblock reserves between
  "visible" and `MemTotal`.

None of this is recoverable by a userspace distro. It is decided before the
kernel starts.

## What each path can actually give the model

Estimates, to be replaced by measurement during the port. "Usable" means
memory a single inference process can hold without swapping.

| Path | MemTotal | OS resident | Framebuffer | Usable for model |
|---|---|---|---|---|
| Stock Android 5.1 | 2711 MiB | ~1.6–1.8 GiB | 64 MiB | ~0.8–1.0 GiB |
| postmarketOS, Phosh/Plasma | 2711 MiB | ~600–900 MiB | 64 MiB | ~1.4–1.6 GiB |
| **postmarketOS, UI `none` + ssh** | 2711 MiB | **~80–150 MiB** | 64 MiB | **~2.3–2.5 GiB** |
| Rooted Android + Termux/proot | 2711 MiB | ~1.6–1.8 GiB | 64 MiB | ~0.8–1.0 GiB |
| **AINAOS (bare metal)** | ~2782 MiB visible | <10 MiB | 0 (headless) | **~2.7 GiB** |

The bare-metal advantage is real but modest: roughly **+300 to +450 MiB
(~12–18%)** over a headless postmarketOS, not a doubling. The bigger AINAOS
advantages are boot time, determinism and no vendor kernel, not RAM.

For scale: a 1.5B-parameter model at 4-bit is ~0.9–1.0 GiB of weights; a
0.6B model is ~0.4 GiB. Both fit in every row above. A 3B model at 4-bit is
~1.8 GiB and fits only in the slim pmOS and AINAOS rows, with little room for
KV cache. This is why the PoC should use a small model and say so.

## Slim-kernel checklist

Start from `config-sony-hollyss.aarch64`. Turn off, in this order, and measure
after each group (a smaller kernel is also a smaller attack surface):

| Group | Options to disable | Why |
|---|---|---|
| Modem | `MTK_ENABLE_MD1`, `MTK_CCCI_DEVICES`, `MTK_ECCCI_DRIVER`, `MTK_ECCCI_CLDMA`, `MTK_CONN_MD` | frees the 66 MiB CCCI reserve if the DTS node is also dropped |
| Debug | `MTK_MET`, `MTK_MET_PLF`, `MTK_AEE_FEATURE`, `MTK_AEE_AED`, `MTK_AEE_IPANIC`, `MTK_SYSTRACKER`, `MTK_RAM_CONSOLE*`, `MTK_LASTPC` | production logging nobody needs in a PoC |
| Power | `MTK_HIBERNATION`, `MTK_SMARTBOOK_SUPPORT` | unused |
| Media | camera (`MTK_IMGSENSOR`, `MTK_LENS*`), `MTK_JPEG`, `MTK_VIDEOCODEC_DRIVER`, `MTK_MJC_DRIVER` | not in the PoC |
| Radio extras | `MTK_GPS`, `MTK_FM*`, `MTK_NFC` | add back only if needed |
| GPU | `MTK_GPU_SUPPORT` | headless; keep if display/Wayland later |
| Sensors | `MTK_BMC056_*`, `MTK_STK3X1X`, `MTK_ACCDET` | keep only what the demo uses |
| Filesystems | everything except `EXT4_FS` | smaller kernel |

Keep: `MTK_SERIAL*`, `MTK_EMMC_SUPPORT`, `MMC_BLOCK`, `EXT4_FS`, `USB_GADGET`,
`USB_MTK_DUALMODE`, `MTK_USB_GADGET`, `CFG80211` (only when Wi-Fi is added),
`MTK_COMBO*` (only when Wi-Fi/BT is added).

## Framebuffer and vram

- `vram=67108864` is 64 MiB for a 1440×2560×4 panel with multiple buffers
  (one buffer is 14.06 MiB; LK reserves more for triple buffering and the
  boot logo).
- For a **headless** PoC, try appending `vram=0` or omitting the parameter via
  `oem append-cmdline` in LK, and confirm the kernel does not reserve the
  region. This is an experiment, not a guarantee.
- For a display build, 32 MiB (two buffers) is the realistic floor.

## Storage and rootfs

- Stock `system` is multiple GB. A pmOS `none` install is a few hundred MB.
- Use **ext4** (the vendor config has no F2FS). Keep the journal: the PoC
  reboots often and a corrupt rootfs costs more time than the journal does.
- Do not enable swap for the model. zram helps a desktop, but swapping model
  pages destroys tokens/s and hides the real RAM requirement. If zram is used
  at all, cap it at 256 MiB and keep the model `mlock`ed.

## How to measure (and what to report)

On device, with the harness running:

```
grep -E 'MemTotal|MemAvailable|Cached|SwapTotal' /proc/meminfo
ps -o pid,rss,vsz,comm -C tie,llm
cat /proc/pressure/memory        # if the kernel has PSI (3.10 may not)
```

Report `MemAvailable` before load, peak RSS of the engine, and tokens/s at a
stated model and quantisation. Anything else is a guess.
