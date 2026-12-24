---
title: "Building a 3DO Emulator in Rust: Tracing RePlay3DO's Operator Startup Failure"
published: true
description: "RePlay3DO now runs an independent 3DO boot ROM into disc-OS initialization, but fails during Operator/OpenFolio startup. What CD, SWI, timing, and 5DO trace comparisons reveal."
tags: [rust, emulation, gamedev, devjournal]
devto_id: 5353380
---

[RePlay3DO](https://github.com/mao2009/RePlay3DO) is an experimental **pure-Rust 3DO emulation platform**.

It is ambitious for a reason: the goal is not simply to emulate ARM instructions, but to make CPU execution, CD-ROM transport, MADAM, CLIO, DSP, interrupts, operating-system startup, and multiple front ends behave like one coherent machine.

**Current result:** RePlay3DO can run the project's separate [oss-3do-bios](https://github.com/mao2009/oss-3do-bios) through disc-OS startup to the point where the filesystem initialization completes. However, **Operator/folio startup still fails; no retail title screen or gameplay has been demonstrated in RePlay3DO**.

This is a technical checkpoint, not an emulator release.

**Evidence scope:** December 24, 2026, with publicly inspectable Round 26 integration material in [Draft PR #16](https://github.com/mao2009/RePlay3DO/pull/16). Later Operator debugging remains ongoing, but I am not claiming a subsequent fix without a verified result. Critically, the repository's `main` is still a separate minimal root containing only a `.gitignore`: the emulator implementation exists on **unmerged development branches**, not in a published stable release.

## Architecture: one emulation core, multiple interfaces

The Rust workspace includes the building blocks of a 3DO machine:

| Subsystem | Development state |
| --- | --- |
| ARM60 / ARMv3 | Instruction interpreter, exception handling, memory and bus access |
| MADAM | Partial memory, DMA, VDL and CEL device model |
| CLIO | Partial interrupts, timers and peripheral register behavior |
| DSP | Partial execution and DAC output |
| Optical drive | XBUS/CD-ROM packet protocol, media-derived TOC and read behavior |
| Media | CUE/BIN, ISO, M3U and ZMD support; CHD has limitations |
| Persistence | NVRAM and versioned save-state work |
| Front ends | Headless CLI, MCP over stdio, libretro core, minimal GUI |

The important design choice is that **CLI, MCP, libretro and GUI expose the same machine core**. That gives automated tests and debugging tools a path into the emulator without inventing a separate fake implementation for each front end.

MCP is particularly useful during AI-assisted development: instead of inferring progress from a blank screen, a tool can inspect PC, memory, events and recorded device behavior. It makes the question more specific: *where did execution diverge, and what evidence proves that?*

However, the presence of these components does **not** establish their accuracy or completeness. Multiple CD, DSP, rendering, and state-restoration paths are still partial.

## An independent boot ROM reaches real OS code

The project uses an independently written **1 MiB 3DO boot ROM**, developed separately as [oss-3do-bios](https://github.com/mao2009/oss-3do-bios).

With that ROM and the same local disc, **5DO 1.27.0** can reach the disc OS shell by approximately **frame 220**, initializing services such as Operamath, graphics, audio and eventbroker.

RePlay3DO gets far enough to report:

```text
Filesystem startup completed.
oper: couldn't open 'Operamath' folio, err -784527340
```

The latter corresponds to **`0xD13D1014`**. The failure affects other folios as well, and a usable OS shell does not appear.

The interesting question is no longer simply *can the boot ROM read the CD?* The investigation now concerns the OS's task, module and service state after the initial load.

## The Operator problem: where do the traces stop agreeing?

In Round 26, the integration team compared instruction-level traces produced by 5DO and RePlay3DO using the same independent ROM and disc.

One observed comparison matched **61,271 instructions** from reset. At the next boundary, both executions were at **PC `0x3003EE0`**, but took different paths:

| Emulator | Next PC | Observed condition |
| --- | --- | --- |
| 5DO | `0x3003EC0` | VCNT had not wrapped |
| RePlay3DO | `0x3003EE4` | VCNT wrapped |

The guest code is reading CLIO's vertical counter. That establishes a timing-sensitive difference; it **does not prove that the counter alone caused the later folio failure**.

The investigation then traced the error dispatch to a branch at **`0x32824`**. RePlay3DO takes a conditional branch into a path that eventually writes `0xD13D1014`; 5DO reaches the same instruction with a different register value and does not take that path.

This narrows the bug to a concrete difference in control flow and state, but the upstream cause of that difference is not yet established.

A patch that simply forces a successful error code would be misleading. **It would suppress the symptom without repairing the OS state that led to it.**

## CD pacing, DMA and audio interrupts

Some of the suspected causes sit in device timing rather than in CPU instruction semantics.

The CD work distinguishes requests, accepted transfers, FIFO draining, completion events and interrupt generations. These are related, but they are **not interchangeable**. An OS may still be processing an event after the drive has finished delivering bytes.

One tested model paces 2x CD sectors at approximately **83,333 ARM cycles per sector**, with the first sector available immediately and later ones paced.

But 5DO reaches its OS shell with both 1x and 2x speed settings. That evidence means **CD pacing alone is insufficient to explain RePlay3DO's Operator failure**.

Other work covers the DSP interrupt request register, CLIO AudioFIQ delivery, READ TOC response formatting, and XBUS status bits. A practical example: the XBUS controller is not the drive, so treating a drive-specific poll bit as a controller bit can produce a false "device not found" result.

These details demonstrate why a boot ROM can work on one emulator and expose defects in another. The firmware often uses precisely those hardware behaviors that the emulator has not yet modeled correctly.

## Don't confuse SWI call/return pairs across tasks

Portfolio OS introduces an additional debugging trap: a software interrupt may lead into a **task switch**, so the next return-shaped event may belong to a different context.

An overly simple debugger could pair it with the last observed call and produce a convincing but false timeline.

The RePlay3DO analysis platform has been evolving toward explicit SWI frames and event classifications that keep track of session boundaries, call depth, program counters, execution mode, task identity hooks, and uncertainty.

Instead of always reporting a successful pair, the trace can distinguish a provable match from an ambiguous or context-unverified result.

That matters for the Operator issue because one critical module-load SWI, **`0x10025`**, appears in a path that does not return to the expected caller in the observed run.

The broader lesson: **a debugger that admits uncertainty can be more valuable than a debugger that produces a neat story.**

## Integration quality is improving, but the release gates are not clear

[Draft PR #16](https://github.com/mao2009/RePlay3DO/pull/16) integrates parallel development lanes for gameplay investigation, analysis, hardware/CD correctness, and quality/licensing.

The linked Round 26 integration report records:

- **542 Rust workspace tests passing, zero failing** at the documented later checkpoint (the PR's earlier summary recorded 540).
- Passing formatting, workspace checks and release build.
- Successful MCP `initialize` and `tools/list` smoke checks.
- The same observed **Operator/OpenFolio failure**, with no retail game boot.
- Independent review and official main integration still outstanding.

Save-state v6 is also a work in progress. Device timing, CD DMA progress and interrupt state must be preserved consistently; simply serializing CPU registers is not enough for a trustworthy resume.

The project also has a significant **licensing gate**. MIT is the desired direction, but Opera/FreeDO provenance and the legal implications of studied upstream material are under review. The recorded state is **`MIT_ADOPTION_PENDING_LEGAL_REVIEW`**. There is no finalized project `LICENSE`, so publicly readable code should **not** be assumed to have general redistribution permission.

## Next milestone: a causal fix, then a title screen

The immediate priority is not benchmarking or adding yet another front end. It is establishing why RePlay3DO's OS state differs from the reference run before the failing Operator dispatch.

A useful fix should make the observed state transition agree for a defensible hardware reason, survive the test suite, and advance the boot path without masking errors.

Until then, the appropriate status remains **partial progress**: this is a real Rust emulation core executing substantial 3DO boot and OS code, but **the game-boot milestone has not been reached**.

Repository: [mao2009/RePlay3DO](https://github.com/mao2009/RePlay3DO)  
Integration evidence: [Draft PR #16](https://github.com/mao2009/RePlay3DO/pull/16)  
Independent boot ROM: [oss-3do-bios](https://github.com/mao2009/oss-3do-bios)

If you find the investigation interesting, please consider [⭐ starring RePlay3DO on GitHub](https://github.com/mao2009/RePlay3DO). It helps other developers find the project.

*Independent research and development. The project does not bundle original BIOS files, game images, or proprietary operating-system code. Current development branches are not a licensed release.*
