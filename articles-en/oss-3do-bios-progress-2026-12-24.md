---
title: "Building an Independent 3DO Boot ROM: Disc OS and Game Video on 5DO and Opera"
published: true
description: "An original 1 MiB ARM60 boot ROM loads the disc OS and reaches retail-game FMV on two emulators. The hard problems now are DIPIR re-entry, disc swaps, and data integrity."
tags: [opensource, emulation, gamedev, devjournal]
devto_id: 5353374
---

[oss-3do-bios](https://github.com/mao2009/oss-3do-bios) is an independent effort to build a 3DO boot ROM without redistributing the original firmware.

**The current achievement:** with the project's 1 MiB ARM60 boot ROM, **5DO and Opera have reached the disc operating system and real-game video**. The same ROM also advances startup in the Rust-based RePlay3DO emulator, although RePlay3DO still stops during later OS initialization.

This is not a claim of hardware compatibility, reliable multi-disc gameplay, or a production release.

**Evidence scope:** December 24, 2026, based on [Draft PR #2](https://github.com/mao2009/oss-3do-bios/pull/2) and its development-branch `docs/STATUS.md` (public progress through Round 16). The repository's `main` still contains only its initial commit; the substantial firmware work is **not merged or released**.

## What is a 3DO boot ROM responsible for?

The 3DO's disc contains operating-system components. The boot ROM does not need to include Portfolio OS; it needs to initialize the platform, communicate with the drive, validate the disc's structures, load the components, and hand control to the operating system.

The independently written boot chain covers:

1. Reset on the **ARM60/ARMv3**, transition out of the ROM overlay, and DRAM sizing from MADAM.
2. Exception vectors, banked CPU stacks, boot cells, and a resident DIPIR service table.
3. CD commands over **XBUS/MEI**, including drive status, spin-up, disc info, TOC and READ.
4. Volume-label, RomTag, and AIF validation and OS-component relocation.
5. A kernel handoff with the expected memory and register environment.

The output is a **1 MiB ROM**, with checks that the image uses the supported ARMv3 instruction subset and has the expected layout. The disc OS is loaded from the user's disc, not embedded in the image.

A deliberate design policy is to **omit the retail RSA signature gate** and allow unsigned or homebrew media. This does **not** mean offering Secure Boot: the compatibility RSA services are stubs, while independent bounds, header, address, and transfer-length validation remain enforced. The optional Kanji ROM is external to this boot ROM.

## A deceptively small ABI mistake blocked the entire OS

One of the most instructive failures occurred after the boot ROM had already loaded the disc OS.

The OS called the resident DIPIR `QueryROMSysInfo` service. The first implementation was a C function. That sounded reasonable until the compiler-generated prologue and register spills collided with the OS's tightly constrained call context.

The result was corrupted caller state and a later illegal instruction in the folio startup path.

The fix was to replace the service with a small **stackless ARM assembly leaf routine**. That removed the observed startup fault on 5DO, allowing the disc OS and game startup to progress.

This is a useful reminder that **a function signature alone is not an ABI**. An interface can also constrain stack usage, mode, preserved state, memory windows and execution context.

## What actually boots today?

The public development evidence distinguishes these environments:

| Environment | Observed result |
| --- | --- |
| **5DO** | Disc OS initialization and real-game opening video; some controller actions observed in earlier runs |
| **Opera** | Disc OS starts and real-game FMV is reached with a base emulator core |
| **RePlay3DO** | Disc OS startup advances, but later Operator/folio initialization remains blocked |
| **Physical 3DO** | **Not tested** |

In earlier 5DO experiments, START could pause the movie and A could advance it. Long-running scripted playback also reached a game-requested disc-change prompt.

Those are limited observations. They do **not** establish complete controls, audio correctness, save/load, a successful swap to Disc 2, or sustained general gameplay. A game starting on 5DO does not prove that it will start on RePlay3DO, whose device and interrupt models are still evolving.

## Why CD transport correctness is harder than it looks

The XBUS/MEI path exposed several cases where a superficially successful read can be wrong:

- **One CPU FIFO access consumes one byte** in the observed status/data model; word-wide access does not imply four bytes were consumed.
- A command reply must be parsed by its **protocol length**, including delayed bytes and unexpected residue.
- A malformed **sector-count field** can request far more data than intended.
- The **track start, label block and RomTag table block** are separate coordinates. Confusing them introduces off-by-one loading errors.
- After a timeout or canceled transfer, stale bytes can make a later read appear successful even when it is shifted.

The project uses bounded resynchronization and fail-closed states rather than guessing that an idle-looking FIFO has been cleaned. Relocation plans and loaded ranges are validated before writes, including overflow, reserved-stack, and staging-buffer overlaps.

There is still a significant content-integrity limitation: the observed MEI data stream is **2048-byte cooked user data**, not raw CD sectors with EDC/ECC. A level-held `POLL_DATA_VALID` signal cannot prove that every data-phase byte was genuine or distinguish every same-length zero-filled failure.

**Validating framing is not equivalent to validating contents.** This is recorded as an unresolved limit, not silently declared fixed.

## DIPIR re-entry and multi-disc continuation

The startup path is only one part of the boot ROM's job. Games can request another disc while the OS is already running, and the associated runtime DIPIR protocol is still not fully understood.

Public tests reached a real game prompt requesting Disc 2. The media was changed in 5DO, but the game **did not continue**. The observed behavior suggests that swapping bytes on the virtual drive is insufficient; the OS must also observe and handle the media-change event through an appropriate runtime path.

A low-level warm-resume contract has been implemented and refined, including saved CPSR, validated stack bounds and return-address checks. However, **user-visible disc-swap continuation, runtime DIPIR re-entry and save/load compatibility remain unfinished**.

In particular, no reliable contract for the runtime entry is inferred merely from an uncalled DIPIR table entry.

## Quality and licensing status

Draft PR #2 reports a 1 MiB ROM build, ARM ISA and ROM-structure checks, host tests, sanitizer and fuzz coverage, privacy checks, and strict external ROM validation. Round 16 focused on warm-resume safety and other contract details.

The branch has an **MIT LICENSE file**, but its provenance document explicitly notes an unresolved copyright-holder name discrepancy. The final integration and acceptance process remains outstanding. Real-hardware verification is also **HARDWARE_UNVERIFIED**.

This project has crossed an important threshold: its original firmware is no longer merely a reset-and-display experiment. It can initialize machines, load the disc OS and reach game video under specific emulator conditions.

The next threshold is harder: **reliable runtime transitions**, including media changes, safe recovery, persistent state, and ultimately testing on physical hardware.

Repository: [mao2009/oss-3do-bios](https://github.com/mao2009/oss-3do-bios)  
Development PR: [#2 — ARM60 startup, XBUS transport and disc OS loading](https://github.com/mao2009/oss-3do-bios/pull/2)  
Related project: [RePlay3DO](https://github.com/mao2009/RePlay3DO)

If this work is interesting or useful, please consider [⭐ starring oss-3do-bios on GitHub](https://github.com/mao2009/oss-3do-bios). It helps others discover the project.

*Independent research project; unaffiliated with the original platform's rights holders. No retail BIOS, copyrighted game data or proprietary disc OS is bundled or redistributed.*
