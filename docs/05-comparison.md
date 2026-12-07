# 05 — The comparison: postmarketOS vs rooted Android vs AINAOS

## The three candidate paths

**P — postmarketOS, vendor 3.10.72 kernel, headless.**
An actual Linux OS on the phone, built from pmaports, booting through the
stock LK. Our harness is a static ARM64 Linux binary. Display and Wi-Fi come
later.

**Z — rooted Android + Termux / proot.**
The phone already runs rooted Android 5.1 (Magisk 20.4). Install a Linux
userland on top, run the same static ARM64 engine. No porting at all.

**A — AINAOS, AArch64 assembly, bare metal.**
The product path. No Linux, no libc, no vendor kernel, maximum control and
RAM. But it currently has no filesystem, no EL0 userland, no shell and no
scheduler for real workloads.

## Timeline to the PoC

PoC = *the OS boots, and our LLM harness runs in the background.*

| Path | OS boots | Harness in background | Total |
|---|---|---|---|
| **P** postmarketOS | 1–3 weeks | +1–2 weeks | **2–4 weeks** |
| **Z** Android + Termux | already | hours | **1–2 days** |
| **A** AINAOS | UART ~2 weeks, MMU/GIC/timer ~2–3 months, MMC/FS ~2–3 months, EL0/syscalls ~2–3 months | +2–4 months (engine port, model loader, service loop) | **9–15 months** |

AINAOS numbers are derived from `PLAN.md` phase gates, which already say a
usable PDA is 6–9 months full-time and an on-device LLM is a separate research
programme. The PoC is not the PDA, but it sits behind the same primitives.

**P wins on "a real OS that is not Android". Z wins on calendar time but is
not our OS. A wins on ownership and loses badly on time.**

## Why P is fast here, specifically

1. **A supported sibling device exists.** `sony-hollyss` is MT6795, vendor
   3.10.72, fbdev, MT6630, fastboot. It is not a generic port; it is a
   near-copy with a different board file and panel.
2. **The boot contract is identical.** Same base, kernel, ramdisk, tags and
   page size. The riskiest part of any phone port (how the bootloader loads
   the image) is already solved.
3. **The harness already exists as a Linux binary.** `jpr5/llm.asm` ("TIE")
   ships a static ~95 KB ARM64 engine, no libc, no runtime dependencies, plus
   an OpenAI-compatible server and GGUF loading. On P it is a copy. On A it is
   a port of an engine that assumes Linux syscalls, a filesystem and a network
   stack.
4. **Headless removes the one unknown.** The S6E3HA0 panel driver and init
   sequence are missing. UART3 plus USB networking do not need them.

## Why A is still the product

| Dimension | P | Z | A |
|---|---|---|---|
| Our code from boot to token | no | no | yes |
| Vendor kernel / blobs | yes (3.10.72, unmaintained) | yes (Android) | no |
| Boot time | seconds | tens of seconds | sub-second target |
| RAM for the model | ~2.3–2.5 GiB | ~0.8–1.0 GiB | ~2.7 GiB |
| Attack surface | full Linux + vendor drivers | Android + Magisk | minimal |
| Determinism / auditability | medium | low | high |
| Time to first demo | **weeks** | days | **quarters** |
| Wi-Fi / BT | vendor MT6630, plausible | works | far away |
| Phone calls / LTE | hard | works | not planned |

P is a **demo substrate**. A is the **product**. Z is a **fallback**.

## The peripheral question

The brief asks to consider eventual peripherals (Wi-Fi, phone).

- **Wi-Fi/BT (MT6630).** The vendor tree has `MTK_COMBO` with Wi-Fi, BT, GPS
  and FM for MT6630. On P the work is firmware loading plus per-device NVRAM
  calibration (MAC, TX power), which lives in the phone's `nvram`/`protect`
  partitions and must never be committed. On A, Wi-Fi means writing an SDIO
  host driver, a full 802.11 stack, WPA supplicant logic and firmware loading
  in assembly. That is a multi-month project with no shortcut.
- **Phone/LTE.** On P it is CCCI + modem firmware + a RIL, hard and fragile
  but not impossible. On A it is effectively out of scope: the modem is a
  separate processor with a proprietary protocol and signed firmware.
- **Display.** On P it is the S6E3HA0 panel driver (unknown init sequence) or
  LK's framebuffer. On A it is a DSI driver plus a panel driver plus a
  framebuffer console, all in assembly.

So if the roadmap includes "a phone that does phone things", the vendor-kernel
Linux path is the only realistic one for years. If the roadmap is "a sealed
appliance that runs our model", AINAOS is the right end state and the
peripherals are deliberately absent.

## The honest narrative risk

An investor demo on postmarketOS invites the question: *"so this is Linux with
an app?"* The answer must be prepared:

- The demo proves the **model, the harness, the RAM budget and the thermal
  envelope** on the actual hardware.
- It does **not** prove AINAOS. AINAOS is the replacement for the OS layer
  underneath the same harness.
- If the pitch is "a new OS", demoing a Linux distro undercuts it. If the
  pitch is "an on-device inference appliance", the OS is an implementation
  detail and the demo is fine.

Choose the pitch before choosing the demo.

## Recommendation

1. **Build P headless now.** It is the only path that yields a booting,
   ssh-able, model-running phone in weeks.
2. **Keep A on its current phase gates.** Do not redirect the assembly work
   into a Linux port.
3. **Harvest P's artefacts for A:** BLU board DTS, panel driver research,
   boot-image packaging, UART3/eMMC/USB findings, measured RAM and thermal
   data. These are useful to AINAOS regardless of which OS boots.
4. **Keep Z in the back pocket** as a one-day fallback if P slips past four
   weeks.
5. **Never quote an unmeasured number.** The PoC is defined by logs, not
   slides.
