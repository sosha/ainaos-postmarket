# 03 — Port plan: postmarketOS on the BLU Pure XL

Goal: **boot, log, and run a background LLM harness**, headless first. Display
and Wi-Fi are later, separate steps. Every step has an acceptance test so a
claim is only made after a log exists.

## Phase 0 — protect the device (before anything)

1. Confirm the stock `boot.img` and `recovery.img` hashes against
   `docs/hardware/boot-chain-hashes.txt` in the AINAOS repo.
2. Copy `boot`, `recovery`, `lk`, `nvram` (IMEI/calibration), `proinfo`,
   `seccfg`, `tee1/2`, `logo`, `para` to two offline locations.
3. Confirm `fastboot` sees the device and that LK prints `FASTBOOT mode...`.
4. **Do not touch `preloader`.**

Exit: a restore path that has been rehearsed once.

## Phase 1 — a BLU device package in a local pmaports fork

Copy the hollyss packages and rename:

```
device/testing/device-sony-hollyss   ->  device/testing/device-blu-pure-xl
device/testing/linux-sony-hollyss    ->  device/testing/linux-blu-pure-xl
```

`device-blu-pure-xl/deviceinfo`:

```
deviceinfo_format_version="0"
deviceinfo_name="BLU Pure XL"
deviceinfo_manufacturer="BLU"
deviceinfo_codename="blu-pure-xl"
deviceinfo_year="2015"
deviceinfo_arch="aarch64"

deviceinfo_chassis="handset"
deviceinfo_keyboard="false"
deviceinfo_external_storage="true"
deviceinfo_screen_width="1440"
deviceinfo_screen_height="2560"

deviceinfo_flash_method="fastboot"
deviceinfo_kernel_cmdline="bootopt=64S3,32N2,64N2 androidboot.hardware=mt6795 androidboot.bootdevice=mtk-msdc.0"
deviceinfo_generate_bootimg="true"
deviceinfo_bootimg_qcdt="false"
deviceinfo_bootimg_dtb_second="false"
deviceinfo_flash_offset_base="0x40078000"
deviceinfo_flash_offset_kernel="0x00008000"
deviceinfo_flash_offset_ramdisk="0x03f88000"
deviceinfo_flash_offset_second="0x00f00000"
deviceinfo_flash_offset_tags="0x0df88000"
deviceinfo_flash_pagesize="2048"
```

Do **not** copy `lcm=1-gn_smd_s6e3ha0_wqhd` into the cmdline yet. A missing
panel driver must not block a headless boot; add it in Phase 4.

Exit: `pmbootstrap` recognises `blu-pure-xl` and can build a rootfs.

## Phase 2 — a BLU kernel that boots headless

Base: the hollyss 3.10.72 fork (or the local MediaTek `lcsh6795` tree if the
fork diverges too far). Changes:

1. **Board DTS.** Write `arch/arm64/boot/dts/blu-pure-xl.dts` from the stock
   DTB (`blu-xl/docs/reference/stock_boot.dts`): memory node, GIC, UART0/3,
   MMC0/1, USB, PMIC, keys. Start minimal: memory + GIC + UART + MMC + USB.
2. **Config.** Start from `config-sony-hollyss.aarch64`, then:
   - `CONFIG_MTK_PLATFORM="mt6795"` (already),
   - `CONFIG_LCM_WIDTH="1440"`, `CONFIG_LCM_HEIGHT="2560"`,
   - **disable** `CONFIG_MTK_ENABLE_MD1`, CCCI, GPS, FM, NFC, camera, GPU,
     `MTK_MET`, `MTK_AEE_*`, `MTK_SYSTRACKER`, `MTK_HIBERNATION` for the first
     boot,
   - keep `CONFIG_MTK_SERIAL_CONSOLE`, `CONFIG_MTK_FB` (or drop FB for a
     fully headless build), `CONFIG_MTK_EMMC_SUPPORT`, `CONFIG_EXT4_FS`,
     `CONFIG_MTK_USB_GADGET`, `CONFIG_USB_MTK_DUALMODE`.
3. **Console.** Build with `console=ttyMT3,921600n1` (LK's UART3) and
   `console=ttyMT0,921600n1` as a second candidate. Capture with a 3.3 V
   USB-UART adapter on the test points identified in the AINAOS bring-up log.

Exit (A1): LK loads the kernel and the kernel prints its banner on UART.

## Phase 3 — rootfs, USB networking, shell

1. `pmbootstrap init` → vendor `blu`, codename `blu-pure-xl`, UI **none**,
   no extra packages beyond `openssh`.
2. `pmbootstrap install` to eMMC (or to an SD card first if the eMMC layout
   is uncertain). Keep the stock `boot` partition intact until A1 passes.
3. Boot, log in on UART, bring up the USB gadget
   (`rndis`/`cdc_ether`), get an IP, `ssh` in.

Exit (A2/A3): a shell over USB, rootfs writable, `dmesg` clean of MMC/USB
timeouts, 30-minute soak with no panic.

## Phase 4 — display (optional for the PoC, required for a phone demo)

The panel is `gn_smd_s6e3ha0_wqhd` (Samsung S6E3HA0, 1440×2560, DSI command
mode). The driver and init sequence are **not** in the local MediaTek tree or
mainline. Options, cheapest first:

1. **Keep LK's framebuffer.** LK already initialises the panel and passes
   `vram=67108864`. If `mtkfb` can attach to the existing `fb_base` without
   re-initialising DSI, a console appears with no panel driver. Try this
   first; it is a config/DTB experiment, not a driver port.
2. **Port the panel driver.** Recover the init sequence from the stock
   kernel image (`gn_smd_s6e3ha0_wqhd` LCM struct) or a Gionee Elife E8
   kernel source drop, then implement it in `drivers/misc/mediatek/lcm/`.
3. **Capture DSI traffic** as a last resort.

Exit (A4): a text console on the panel at native resolution.

## Phase 5 — the harness in the background

1. Copy the static ARM64 `llm.asm`/TIE engine and a small Qwen3 GGUF
   (0.6B or 1.7B, Q4) to the device.
2. Run it as a service (simple init script or systemd unit) that loads the
   model, serves the OpenAI-compatible endpoint on `127.0.0.1`/USB-net, and
   appends tokens to a log.
3. Measure: `MemAvailable`, RSS, tokens/s, time-to-first-token, 30-minute
   thermal and stability run.

Exit (A5): tokens in the log, produced by a background process, with measured
RAM and speed. No number is quoted until this exists.

## Phase 6 — connectivity (after the PoC)

MT6630 combo: Wi-Fi/BT/GPS/FM. The vendor tree has the drivers; the missing
piece is the per-device NVRAM calibration (MAC address, TX power), which lives
in the phone's `nvram`/`protect` partitions. Never commit it. Expect 1–3
weeks of fighting firmware loading and `WMT` bring-up.

Telephony is a separate, much larger project: CCCI, modem firmware, RIL. Do
not promise it in the PoC.

## Timeboxes (estimates, not commitments)

| Phase | Optimistic | Pessimistic | Main risk |
|---|---|---|---|
| 0 protect | 1 day | 1 day | none |
| 1 device package | 2 days | 4 days | pmbootstrap/pmaports version drift |
| 2 headless kernel | 1 week | 3 weeks | DTS bring-up, MMC/USB |
| 3 rootfs + USB + ssh | 3 days | 1 week | gadget config, eMMC layout |
| 5 harness | 2 days | 1 week | model size vs RAM |
| 4 display | 1 week | 6 weeks | panel init sequence |
| 6 Wi-Fi | 1 week | 3 weeks | NVRAM/firmware |

**Headless PoC: 2–4 weeks.** With display: add 1–6 weeks.

## Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Kernel panics before UART | medium | high | minimal DTS, disable MD1/CCCI, early console |
| LK rejects `fastboot boot` | medium | low | flash `boot` only, stock image ready |
| eMMC rootfs not detected | medium | high | try SD card, check MSDC1 vs MSDC0 |
| Panel never lights | high | medium | headless PoC; LK framebuffer fallback |
| Vendor kernel unbuildable with modern GCC | medium | high | use the hollyss patches, pin GCC, or the 2016 toolchain |
| NVRAM/Wi-Fi calibration unavailable | high | low (PoC) | USB networking instead of Wi-Fi |
| Thermal throttling under load | medium | medium | measure, do not quote peak numbers |

## Definition of done for the demo

1. Cold boot to a logged-in shell, timed and recorded.
2. Background harness serving a completion, recorded.
3. `MemAvailable` and tokens/s measured on the device.
4. Stock `boot.img` restored, Android boots, IMEI/NVRAM intact.
5. The slide says "postmarketOS + llm.asm/TIE on BLU Pure XL", not "AINAOS".
