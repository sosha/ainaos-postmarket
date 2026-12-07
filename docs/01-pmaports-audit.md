# 01 — postmarketOS support audit for MT6795 / BLU Pure XL

Inspected on 2026-12-08 against the `postmarketOS/pmaports` GitLab repository.
The GitLab API reported HEAD `817ed870e92a64963d926354fb74c75090811fcc`
(the API may be serving a cached mirror; paths and file contents below were
read live from `master`). Reproduction commands are in `docs/sources.md`.

## Bottom line

- **No BLU Pure XL, Gionee Elife E8, Allview X2 Xtreme or Elife device package
  was found** in `device/main`, `device/community`, `device/testing` or
  `device/archived`.
- **The only MT6795 device package we found is `device-sony-hollyss`**
  (Sony Xperia M5), in `device/testing`. It is the single most useful artefact
  in the ecosystem for this project.

  Caveat: the GitLab recursive tree endpoint returned 2000 entries, which
  looks like a pagination cap, and the blob-search endpoint was rate-limited
  (HTTP 429). So "only" means "the only one in the listing we could read", not
  a proof of uniqueness. `scripts/audit_pmaports.py` re-runs the check and
  prints the count it actually saw.
- Other MediaTek-family packages exist (`meizu-mblu2`, `meizu-turbo`,
  `vernee-k506`). We did not verify their SoCs before the API rate-limited
  us; none of them is a BLU/Gionee board, so they do not change the
  conclusion. Treat them as "check later", not as MT6795 support.
- There is **no mainline kernel package for MT6795** in pmaports. MT6795 on
  postmarketOS means the vendor 3.10.72 kernel.

## The `sony-hollyss` package

`device/testing/device-sony-hollyss/deviceinfo`:

```
deviceinfo_name="Sony Xperia M5"
deviceinfo_codename="sony-hollyss"
deviceinfo_arch="aarch64"
deviceinfo_screen_width="1080"
deviceinfo_screen_height="1920"
deviceinfo_flash_method="fastboot"
deviceinfo_kernel_cmdline="bootopt=64S3,32N2,64N2 androidboot.selinux=permissive androidboot.bootdevice=mtk-msdc.0"
deviceinfo_flash_offset_base="0x40078000"
deviceinfo_flash_offset_kernel="0x00008000"
deviceinfo_flash_offset_ramdisk="0x03f88000"
deviceinfo_flash_offset_second="0x00f00000"
deviceinfo_flash_offset_tags="0x0df88000"
deviceinfo_flash_pagesize="2048"
```

`device/testing/linux-sony-hollyss/APKBUILD`:

```
pkgname=linux-sony-hollyss
pkgver=3.10.72
pkgdesc="Sony Xperia M5 kernel fork"
_carch="arm64"
_repository="linux-sony-hollyss-kernel-3.10"
_commit="c008d85533efdc940e6052922cfeec91e582eeb2"
```

So the kernel is a **3.10.72 vendor fork** (`empyreal96/linux-sony-hollyss-kernel-3.10`),
not mainline. The BLU's stock kernel is `3.10.72+` (built 2016-08-17). Same
generation, same MTK downstream patches, same `mtkfb` display stack.

### Relevant kernel config from `config-sony-hollyss.aarch64`

| Option | Value | Why it matters for the BLU |
|---|---|---|
| `CONFIG_MTK_PLATFORM` | `"mt6795"` | correct SoC |
| `CONFIG_MTK_FB` | `y` | fbdev, not DRM; the panel is driven by MTK's LCM stack |
| `CONFIG_MTK_SERIAL` / `CONFIG_MTK_SERIAL_CONSOLE` | `y` | `ttyMT*` console, the BLU's UART3 debug channel |
| `CONFIG_MTK_COMBO_CHIP` | `"MT6630"` | Wi-Fi/BT/GPS/FM combo, the same family the BLU uses |
| `CONFIG_MTK_COMBO_WIFI` / `_BT` / `_GPS` | `y` | connectivity drivers are present in the tree |
| `CONFIG_MTK_EMMC_SUPPORT` | `y` | eMMC rootfs |
| `CONFIG_EXT4_FS` | `y` | rootfs (no `CONFIG_F2FS` in the filtered config) |
| `CONFIG_MTK_USB_GADGET` / `CONFIG_USB_MTK_DUALMODE` | `y` | USB networking / adb-style gadget |
| `CONFIG_LCM_WIDTH` / `CONFIG_LCM_HEIGHT` | `1080` / `1920` | **must change** for the BLU (1440×2560) |
| `CONFIG_MTK_ENABLE_MD1` | `y` | modem; not needed for the PoC, can be disabled |

The config also carries a lot of MTK production weight that a PoC does not
need: `MTK_MET`, `MTK_AEE_*`, `MTK_SYSTRACKER`, `MTK_RAM_CONSOLE`,
`MTK_HIBERNATION`, camera, GPS, FM, NFC, GPU. See `docs/04-ram-and-slimming.md`.

## Mainline kernel status

Mainline has real but partial MT6795 support:

- `arch/arm64/boot/dts/mediatek/mt6795.dtsi`
- `arch/arm64/boot/dts/mediatek/mt6795-evb.dts`
- `arch/arm64/boot/dts/mediatek/mt6795-sony-xperia-m5.dts`

`mt6795.dtsi` covers GIC-400, UART0–3, MMC0–3, DSI/display, PSCI and the
8× Cortex-A53 cluster. There is **no BLU/Gionee board DTS**. Mainline also
has no `mtkfb`, no MT6630 Wi-Fi and no modem, so a mainline port would be a
display-and-connectivity research project of its own.

**Conclusion:** for a PoC, use the vendor-kernel path that `sony-hollyss`
already proves. Mainline is the long-term option, not the fast one.

## Local MediaTek source (what we already have)

`STUFF/MTK SOURCE CODE/MT6795.kernel-master.zip` is the `lcsh6795_lwt_cu/l`
reference board tree:

- has `arch/arm64/boot/dts/mt6795.dtsi` and the two `lcsh6795` board DTS;
- has a large `drivers/misc/mediatek/lcm/` collection, including the
  Gionee-flavoured `gn_ssd2825_smd_s6e8aa` (an S6E8AA panel over an SSD2825
  bridge);
- **does not** contain `gn_smd_s6e3ha0_wqhd`, the BLU panel;
- **does not** contain a BLU/Gionee board DTS.

The BLU's real hardware description is the DTB appended to the stock
`boot.img` (extracted at `blu-xl/docs/reference/stock_boot.dts` in the AINAOS
repository). That DTB is the authoritative source for the BLU port; the
MediaTek zip is only a driver reference.

## What this means for the port

| Piece | Status |
|---|---|
| SoC support (clocks, GIC, timers, MMC, USB) | exists in the hollyss vendor tree |
| Boot image layout | identical to hollyss (see `02-boot-contract.md`) |
| Board DTS for the BLU | **missing**, must be written from the stock DTB |
| Panel driver `gn_smd_s6e3ha0_wqhd` | **missing**, init sequence unknown |
| MT6630 Wi-Fi calibration / NVRAM | on-device, must not be committed |
| Modem / telephony | present but heavy; out of scope for the PoC |
