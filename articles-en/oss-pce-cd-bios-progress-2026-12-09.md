---
title: "PC Engine CD BIOS Devlog: RUN-Conditioned CD Activity, Black-Box Evidence Corrections, and Multibank Progress"
published: true
description: "Pure System Card BIOS observations now show RUN-conditioned CD activity on pinned Geargrafx, while a trace-overflow confound overturns an earlier EDC/ECC hypothesis. Compatibility remains unverified."
tags: [opensource, emulation, gamedev, devjournal]
devto_id: 5219204
---

I'm developing [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios), an independent open-source research project aiming toward a PC Engine / TurboGrafx-CD System Card replacement.

[My December 3 update](https://github.com/mao2009/zenn-articles/blob/main/articles-en/oss-pce-cd-bios-progress-2026-12-03.md) covered generalized experimental multibank support and the beginnings of an 81-entry black-box contract ledger and common test runner.

Between then and **December 9, 2026**, a more substantive kind of progress emerged: **external observations of genuine System Card firmware behavior** and, just as importantly, **correcting an earlier interpretation that was distorted by incomplete trace output**.

No retail title screen, natural synthetic IPL execution on the genuine BIOS, or independently verified reference API ABI has been demonstrated. This update is about evidence quality and limited measured behavior—not claiming compatibility.

For readers new to emulation: black-box testing observes external behavior without inspecting the firmware implementation. IPL is the initial program loader; WRAM is working RAM, and ABI is the binary-level calling contract. The key lesson here is that a missing trace event is not proof of absent behavior.

## Genuine firmware observations: CD activity with RUN input

[PR #1112](https://github.com/mao2009/oss-pce-cd-bios/pull/1112), merged on December 9, consolidates selected R23–R32 findings into a [versioned repository document](https://github.com/mao2009/oss-pce-cd-bios/blob/main/docs/blackbox-geargrafx-observation-findings.md).

The work observes original firmware **externally** on a pinned Geargrafx build, rather than disassembling it, copying instructions, or injecting unapproved JSR calls. Synthetic-disc observations and authorized, local, private-media controls are distinguished; private ROM/media contents and identifiers are not published.

The observed behavior includes firmware startup, initial CD READ activity in RUN-input conditions, and staging of loaded sector data into a WRAM window. These are limited observations of the boot process, **not proof that an IPL payload was accepted and executed**.

One R32 experiment compared two **300-frame** observation windows using the same synthetic-disc configuration:

- A no-RUN condition.
- A condition with **RUN held for 10 frames starting at frame 60**.

The RUN-input run retained READ-related events and the controller's `2 -> 1 -> 0` count progression.

Both runs, however, reported **output event-ring overflow**. The absence of retained CD events in the no-RUN output must **not** be promoted into a conclusion that no CD activity occurred anywhere in that execution. The comparison provides limited positive evidence for the RUN-conditioned path, not a complete causal or absence proof.

There is still **no independently observed genuine API entry/return** and no confirmed genuine-BIOS natural boot of the generated IPL payload.

## READ(6): two sectors, three counter snapshots

The investigation also resolved a deceptively simple interpretation problem.

On the pinned Geargrafx SCSI controller implementation, READ(6) command byte 4 holds the requested transfer count; a zero count has the implementation's special 256-sector interpretation.

For a command with `count=2`, the observed progression is:

```text
READ(6), count = 2 sectors requested

count state: 2
after first sector load: 1
after second sector load: 0
```

This means **two sectors requested, with three snapshots of the remaining-sector count**. It does **not** mean three sectors were read.

The count evidence is also specific to **controller-side sector loading**. It does not, by itself, prove that all bytes were subsequently transferred into the guest program through the separate data-in handshake.

The difference matters when trying to identify precisely where a boot sequence stopped.

## Correcting the EDC/ECC hypothesis

A previous R29 observation appeared to correlate initial CD READ visibility with sector EDC/ECC contents: a synthetic case with zero EDC/ECC had no initial READ in retained events, while an EDC/ECC-fixed variant did.

That observation was tempting to interpret as “valid EDC/ECC is required for initial READ.”

But the controlled R30 comparison changed **only the EDC/ECC bytes** and found the **same initial READ(6) presence and the same `2 -> 1 -> 0` progression in both cases**.

A further run with reduced output-event volume avoided ring overflow and showed the initial READ in the zero-EDC variant as well. Source inspection of the pinned Geargrafx CUE/BIN read path also found that its relevant read operation does not validate EDC/ECC, the sector header, or the mode byte.

The corrected finding is:

> Under the measured pinned Geargrafx conditions, the evidence **does not support** the claim that valid EDC/ECC is required for initial READ.

The earlier apparent difference was an **observation artifact or confound**, with event-ring overflow hiding retained CD events.

Equally important, this is **not** a universal statement that EDC/ECC can never matter on real hardware, other software paths, or other emulator implementations.

## An overflowing output ring is not the same as a missing core trace

The frame tracer has different evidence surfaces: a bounded output-event ring, core-trace accounting, and independent RAM-delta observation.

An `overflow=true` result may mean **the 256-event output ring filled up** while the core-level counters still report `trace_events_dropped=0` and no frame gaps or discontinuities.

That produces an important asymmetry:

| Evidence | Interpretation with an overflowing output ring |
| --- | --- |
| An event retained in output | Its presence can be supported |
| Core-trace accounting | Can be evaluated independently, where the counters are present and valid |
| Independently recorded RAM deltas | Can remain usable within their own coverage |
| Event missing from retained output | **Cannot prove the event never happened** |

This is one of the most useful lessons of the week: **“not in the collected output” is not equivalent to “did not occur.”** A long run or an apparently empty event list does not solve missing-observation problems automatically.

## More real-core evidence for project-owned DEV behavior

Separate from genuine firmware observations, the project also accumulated useful **project-defined DEV contract** evidence on pinned Geargrafx. [PR #1112](https://github.com/mao2009/oss-pce-cd-bios/pull/1112) deliberately distinguishes full functional checks from preservation scaffolds, source wiring, host-only checks, and observation paths.

Examples from the scoped report include:

| Area | Result within the reported DEV scope | What it does not prove |
| --- | --- | --- |
| `EX_BINBCD` / `EX_BCDBIN` | Real-core arithmetic-conversion checks and input sweeps | Genuine System Card ABI parity |
| `EX_RND` | Three phases × 256 calls matched the project's LFSR model; negative mutation rejected | Original firmware RNG algorithm |
| `EX_SETWRT` | Nine accepted/rejected address scenarios; seven mutants rejected | Unobserved hardware behavior or genuine ABI |
| Multibank `$3F MA_MUL8U` and `$34 EX_DMAMOD` | Synthetic real-core checks of the experimental profile | A completed normal-DEV multibank migration |
| CDLOAD_EXEC payload path | Synthetic copy, execution, return, and result-block evidence | Natural boot by the genuine BIOS |

The `EX_MEMOPEN` and `EX_SCRMOD` checks include preservation, wiring, scaffolding, and mutant-oracle evidence. They should **not** be counted as verification of complete genuine functionality.

`EX_DOTMOD`, `EX_SATCLR`, and `EX_SPRDMA` were **host-only** in the relevant R32 recovery batch, even though other real-core integration tests exist elsewhere in the project.

Likewise, a passing CD media/status observation path is **not** evidence that the original `CD_STAT` service was called and verified.

## Synthetic IPL generator and boot-marker probe

[PR #1108](https://github.com/mao2009/oss-pce-cd-bios/pull/1108) introduced a synthetic PUBLIC-format IPL boot-disc generator and a read-only probe for WRAM marker observability on the genuine firmware path.

The judge separates three questions: **was the marker observable?**, **did it match the expected value?**, and **was the payload actually confirmed to execute?**

In the documented controlled cases, the marker was observable but did not match the expected value; `payload_execution_confirmed=false`.

This tooling improves the ability to ask the question, but it does **not** demonstrate that the original firmware accepted and ran the generated payload.

## Multibank: an experimental second banked API, not yet the normal build

[PR #1011](https://github.com/mao2009/oss-pce-cd-bios/pull/1011) merged a **multibank-experimental** `$34 EX_DMAMOD` implementation, with the body in Bank2 and an entry dispatcher in Bank0. It is not enabled as a new ordinary single-bank DEV service.

[PR #1105](https://github.com/mao2009/oss-pce-cd-bios/pull/1105) records a new policy: handle capacity pressure primarily through **multibank placement**, instead of endlessly shaving a few bytes from existing API bodies solely to fit one more routine.

But the normal-DEV multibank conversion in **[PR #1106](https://github.com/mao2009/oss-pce-cd-bios/pull/1106) remains an unmerged draft**. The dependent DEV `$32 EX_DSPON` implementation in **[PR #1103](https://github.com/mao2009/oss-pce-cd-bios/pull/1103) is also an unmerged draft**, with additional test and review requirements. Their branch-specific progress is not counted as merged main functionality.

[PR #1109](https://github.com/mao2009/oss-pce-cd-bios/pull/1109) separately tightened the structural verifier to reject an illegal control-flow entry landing **exactly on an MPR-switch window boundary**.

## Testing and CI: refusing misleading success

Several related changes focused on making failures visible rather than hiding them:

- [PR #1111](https://github.com/mao2009/oss-pce-cd-bios/pull/1111) preserves fail-closed handling for zero or multiple API calls, while also showing truncation/drop diagnostics for those abnormal traces.
- [PR #1110](https://github.com/mao2009/oss-pce-cd-bios/pull/1110) rejects empty screenshot schedules or cycle sets instead of returning a misleading zero-output PASS.
- [PR #1086](https://github.com/mao2009/oss-pce-cd-bios/pull/1086) improves structured shard failure diagnostics.
- [PR #1104](https://github.com/mao2009/oss-pce-cd-bios/pull/1104) adds an opt-in, experimental CR-shadow reseed after IPL loader staging; the default is unchanged, and the real VDC register is not written by the reseed.

No new end-to-end CI speedup percentage is claimed here. The emphasis has been **correct evidence classification, negative tests, and explicit boundaries**.

## Status on December 9, 2026

The inspected main revision was **`1bfaa9f18f`**, including the merged observation summary in PR #1112.

| Metric | Status |
| --- | ---: |
| Canonical ordinary DEV implementations | **22/81** |
| Remaining default stubs | **59/81** |
| Independently VERIFIED genuine System Card ABI entries | **0/81** |
| Permitted genuine reference-JSR entries | **0/81** |
| Owner-approved `DEV_CALLABLE` entries | **0** |
| Confirmed genuine API entry/return observations | **0** |
| Demonstrated retail title screen | **No; `G5_OBSERVED=false`** |
| Release eligibility | **false** |

The most important progress this week was not a larger API count. It was **learning more about the genuine firmware's externally visible boot behavior, identifying what the emulator evidence really measures, and correcting a plausible but unsupported explanation**.

That might sound less exciting than announcing that a game boots. For compatibility engineering, though, it is the difference between a reproducible foundation and a story built on incomplete traces.

Repository: https://github.com/mao2009/oss-pce-cd-bios

Black-box observation tracker: https://github.com/mao2009/oss-pce-cd-bios/issues/1068

Consolidated findings: https://github.com/mao2009/oss-pce-cd-bios/blob/main/docs/blackbox-geargrafx-observation-findings.md

*This independent project is unaffiliated with NEC, Hudson Soft, Konami, or other rights holders. It does not distribute proprietary BIOS files, commercial game contents, or extracted copyrighted code. Genuine-firmware observations were performed only within explicitly authorized local read-only scope.*
