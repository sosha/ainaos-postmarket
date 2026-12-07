# AINAOS-postmarket

**Question:** on the BLU Pure XL (MediaTek MT6795, 3 GB), is porting
postmarketOS a faster route to an investor PoC — *the OS boots and our LLM
harness is running in the background* — than finishing the all-assembly AINAOS?

**Answer: yes, by a wide margin, for the demo. No, if "the OS" has to be
AINAOS.**

postmarketOS already supports an MT6795 phone. The BLU shares the same
LK boot contract, the same 3.10.72 vendor kernel generation and the same
MT6630 connectivity block as that port. The engine we want to run
(`jpr5/llm.asm`, now "TIE") already ships a ~95 KB static ARM64 Linux binary
with no libc. On postmarketOS it is a file copy. On AINAOS it is a port.

This repository is the evidence, the port plan and the honest comparison.
It is a research note, not a product announcement.

---

## Verdict at a glance

| | postmarketOS (vendor kernel) | Rooted Android + Termux/proot | AINAOS (assembly) |
|---|---|---|---|
| Time to "an OS boots and logs" | **1–3 weeks** | hours | months (UART alone is timeboxed at 2 weeks) |
| Time to "our harness runs in background" | **+1–2 weeks** | +hours | +2–4 months after a working userland |
| Usable RAM for the model | ~2.2 GB | ~1.5–1.8 GB | ~2.5 GB |
| Display | needs the S6E3HA0 panel driver (unknown) | works | months |
| Wi-Fi / BT | plausible via vendor MT6630 drivers | works | far away |
| Calls / SMS / LTE | hard, uncertain | works | not planned |
| Is it our OS? | **no** | no | **yes** |
| Reproducible from this repo? | yes, plan below | yes | no |

The PoC gets faster. The product does not get closer. Those are different
questions and the deck must not blur them.

---

## What we found

1. **The only MT6795 device package we could find is the Sony Xperia M5
   (`sony-hollyss`), in `device/testing`.** No BLU, Gionee, Allview or Elife
   package appears in the listing (the API caps at 2000 entries; see the
   caveat in `docs/01-pmaports-audit.md`).
2. **It runs a vendor 3.10.72 kernel**, the same version the BLU ships, with
   `CONFIG_MTK_FB` (fbdev, not DRM), the MT6630 combo chip and a serial
   console. That is a much better starting point than mainline, which has
   `mt6795.dtsi` but no BLU/Gionee board file and no display or Wi-Fi driver
   for this SoC.
3. **The boot contract is byte-for-byte compatible.** The Xperia M5 device
   package asks for kernel `0x40080000`, ramdisk `0x44000000`, tags
   `0x4E000000`, 2048-byte pages. That is exactly what the BLU's LK does.
   A boot image built for one layout loads at the same addresses on the
   other. Source: `docs/02-boot-contract.md`.
4. **The engine is already a Linux ARM64 binary.** `jpr5/llm.asm` ships a
   static ~95 KB ARM64 engine with no libc, plus an OpenAI-compatible server.
   Under postmarketOS the PoC harness is "copy binary, copy GGUF, run".
   Under AINAOS it is a bare-metal port. Source: `docs/05-comparison.md`.
5. **The 3 GB budget is tight but workable.** Stock Android reports
   `MemTotal` 2,775,776 kB (~2.65 GiB) because MTK carves out modem/TEE and
   a 64 MiB framebuffer (`vram=67108864` in the kernel cmdline). A headless
   postmarketOS leaves roughly 2.2 GB for the model; bare-metal AINAOS could
   reach ~2.5 GB. The difference is real but it is not 2x. Source:
   `docs/04-ram-and-slimming.md`.
6. **The hard part is the panel, not the kernel.** The BLU's panel is a
   Samsung S6E3HA0 (`gn_smd_s6e3ha0_wqhd`, 1440×2560, DSI command mode).
   Neither the local MediaTek reference kernel nor mainline contains that
   panel driver or its init sequence. Headless over UART3/SSH avoids this
   entirely for the first PoC.

---

## Recommendation

**Run two tracks, and say which one the demo is.**

- **Track P (demo, 2–4 weeks):** postmarketOS on the BLU, headless, serial
  console, then SSH over USB. Run the static ARM64 `llm.asm` engine against a
  small Qwen3 GGUF in the background. This is the fastest credible
  "our harness on our hardware" demo. Label it: *postmarketOS + llm.asm/TIE*,
  not AINAOS.
- **Track A (product, unchanged):** keep AINAOS assembly. Harvest the port
  artefacts — the BLU DTS, the panel driver work, the boot-image packaging,
  the eMMC/UART findings — and reuse them when AINAOS reaches userland.
- **Track Z (fallback, 1 day):** rooted Android + Termux or proot. Ugly, but
  it exists today and proves the model runs on the device if Track P slips.

The honest investor sentence is:

> "The demo proves the model and the harness run on the phone. The OS under
> it is a stand-in. AINAOS replaces the stand-in without changing the
> harness."

Do not claim a boot time, a token rate or a RAM figure that has not been
measured on this device. See `docs/03-port-plan.md` for the acceptance
criteria that gate each claim.

---

## Repository layout

```
README.md                     this file
docs/01-pmaports-audit.md     what pmaports has for MT6795, with sources
docs/02-boot-contract.md      BLU vs hollyss boot layout, side by side
docs/03-port-plan.md          step-by-step port, timeboxes, risks, acceptance
docs/04-ram-and-slimming.md   RAM budget and the slim-kernel checklist
docs/05-comparison.md         pmOS vs Android vs AINAOS, and the llm.asm fit
docs/sources.md               URLs, queries and how to reproduce the audit
```

## Safety

The BLU is the only device. The rules from the AINAOS repository still apply:

- **Never flash, erase or "repair" `preloader`.** It is the only true brick risk.
- Back up `boot`, `recovery`, `lk`, `nvram` (IMEI/calibration) before any write,
  and keep two copies outside git.
- Prefer `fastboot boot` (no write). If LK rejects it, flash `boot` only, with
  the stock image hashed and ready to restore.
- Never commit NVRAM, IMEI, modem calibration or vendor blobs.
- One hardware block per change; no claim without a log entry.
