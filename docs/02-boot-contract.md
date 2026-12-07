# 02 — Boot contract: BLU Pure XL vs Sony Xperia M5 (`hollyss`)

Both phones boot through MediaTek's LK (`littlekernel`) with the standard
Android boot image. The addresses are fixed by LK, not by the kernel, so a
compatible image can be moved between devices that share the LK generation.

## Side by side

| Field | BLU Pure XL (measured) | hollyss `deviceinfo` | Match |
|---|---|---|---|
| Boot image magic | `ANDROID!` | `ANDROID!` (mkbootimg) | yes |
| Header page size | `2048` | `2048` | yes |
| Load base | `0x40078000` (base) | `0x40078000` | yes |
| Kernel address | `0x40080000` (base + `0x8000`) | base + `0x00008000` = `0x40080000` | yes |
| Ramdisk address | `0x44000000` | base + `0x03f88000` = `0x44000000` | yes |
| Tags address | `0x4E000000` | base + `0x0df88000` = `0x4E000000` | yes |
| Second stage | not used | base + `0x00f00000` | n/a |
| LK console | `console=ttyMT3,921600n1` | vendor `ttyMT` console | yes |
| DTB | appended to the kernel | appended / `dtb_second=false` | yes |

BLU values come from the stock image header and cmdline captured in the
AINAOS repository (`docs/hardware/boot-entry.md`,
`docs/hardware/stock-runtime/cmdline.txt`). hollyss values come from
`device/testing/device-sony-hollyss/deviceinfo` in pmaports.

## Why this matters

`mkbootimg` for the BLU and for hollyss produce the same memory map. A
postmarketOS image built with the hollyss offsets will be loaded by the BLU's
LK at the same addresses, with the same 2048-byte page walk. The only device
specific inputs are:

1. the **kernel** (a BLU-capable build, i.e. hollyss/vendor tree + BLU DTS +
   BLU config),
2. the **DTB** (from the BLU stock boot image, or a reconstructed board DTS),
3. the **cmdline** (`lcm=1-gn_smd_s6e3ha0_wqhd`, `vram=...`, `bootopt=...`).

That removes the single biggest unknown of a from-scratch port: we are not
guessing how LK loads the payload. We already know, and it matches an
upstream-supported device.

## BLU stock cmdline (measured)

```
console=tty0 console=ttyMT0,921600n1 root=/dev/ram vmalloc=496M
slub_max_order=0 slub_debug=O androidboot.hardware=mt6795
bootopt=64S3,32N2,64N2 lcm=1-gn_smd_s6e3ha0_wqhd fps=5886
vram=67108864 sbc_flag=0 printk.disable_uart=1
bootprof.pl_t=9580 bootprof.lk_t=2011 boot_reason=4
gpt=1
```

Notes:

- `console=ttyMT0` is the kernel console; LK's own default is `ttyMT3`. Probe
  both (UART0 at `0x11002000`, UART3 at `0x11005000`).
- `vram=67108864` is a 64 MiB framebuffer reservation. For a headless PoC this
  is dead weight; for a display build it is the minimum LK hands over.
- `lcm=1-gn_smd_s6e3ha0_wqhd` selects the panel driver by name. If the driver
  is absent the kernel will not light the panel, but it will still boot.
- `bootopt=64S3,32N2,64N2` is the standard MTK AArch64/32-bit mix marker;
  keep it.

## Loading without flashing

Preferred, in order:

1. `fastboot boot boot.img` — no write to `boot`. LK's fastboot strings
   include `boot`, but the command is not individually confirmed on this LK
   build. Treat it as the first experiment.
2. `fastboot flash boot boot.img` with the stock `boot.img` hashed and
   restorable. This is the AINAOS rule already: back up, then write `boot`
   only.
3. `mtkclient` / SP Flash Tool with `preloader` set to `is_download: false`.
   Never include the preloader.

## Entry point for a bare-metal payload (for comparison)

AINAOS links at `0x40080000` and is loaded as a raw flat binary with
`ramdisk_size=0`. That is a subset of the same contract: same header, same
page size, same entry address. So the BLU can already boot a non-Linux
payload from `boot`; the pmOS work does not invalidate the AINAOS path, it
reuses the same LK behaviour.
