---
title: "PC Engine CD BIOS Devlog: 30/81 DEV Routines and a Connected IPL Boot Path"
published: true
description: "Normal DEV boot now connects logo, READ TOC, PUBLIC IPL loading, and API entry on synthetic media. Two more DEV routines are linked; genuine ABI verification remains 0/81."
tags: [opensource, emulation, gamedev, devjournal]
devto_id: 5332986
---

I'm building [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios), an independent open-source research project working toward an original PC Engine / TurboGrafx-CD System Card-compatible BIOS.

In [the December 15 update](https://github.com/mao2009/zenn-articles/blob/main/articles-en/oss-pce-cd-bios-progress-2026-12-15.md), the canonical project-defined DEV routine count was **28/81** and the focus was on Bank0 capacity, new APIs, and the reliability of Geargrafx test evidence.

For the **December 22, 2026** snapshot, the DEV count is **30/81**. But the more important development is that **the normal development firmware now has a connected, testable path from logo display through CD track selection and PUBLIC IPL loading to a post-IPL BIOS API entry—on synthetic media**.

That distinction at the end matters. **This is not a working replacement System Card. No retail title-screen success has been demonstrated, and genuine BIOS ABI VERIFIED remains 0/81.**

*Evidence snapshot: main commit `9115f723ab8`, inspected on the morning of December 22 (JST). Merged features, pending PRs, synthetic tests, and private read-only observations are reported separately.*

## 1. The major result: connecting the boot stages

Earlier normal DEV builds could display an original project logo but would stop rather than continue into a CD-loading path.

Several merged PRs connect those previously separate units:

| Step | What changed | Merged PRs |
| --- | --- | --- |
| Logo | Convert an original PNG into VDC tiles, palette and BAT, then display it during normal DEV boot | [#1258](https://github.com/mao2009/oss-pce-cd-bios/pull/1258), [#1269](https://github.com/mao2009/oss-pce-cd-bios/pull/1269) |
| Media transition | Continue after the logo into a media-state check and the synthetic diagnostic loader | [#1275](https://github.com/mao2009/oss-pce-cd-bios/pull/1275) |
| Track selection | Issue guest-side READ TOC and select the first DATA track's INDEX 01 | [#1280](https://github.com/mao2009/oss-pce-cd-bios/pull/1280) |
| PUBLIC IPL | Pass INDEX 01 to the existing PUBLIC IPL loader, validate INFO/BODY, and transfer control to IPLJMP | [#1281](https://github.com/mao2009/oss-pce-cd-bios/pull/1281) |
| First API entry | Exercise post-IPL calls through the BIOS jump table on a synthetic IPL | [#1282](https://github.com/mao2009/oss-pce-cd-bios/pull/1282) |

The READ TOC work deserves special attention. The original synthetic diagnostic path looked for a project-specific magic string at LBA 0. That is useful for preventing accidental execution of arbitrary media, but does not explain how a normal CD's DATA track should be located.

[#1280](https://github.com/mao2009/oss-pce-cd-bios/pull/1280) introduces a guest READ TOC command, selects the first DATA track and converts its start MSF into INDEX 01 LBA. Synthetic cases include **AUDIO track followed by DATA**, as well as pregap conditions.

However, **finding a DATA track is not proof that an IPL has been loaded**. The initial track-selection path still rejected non-diagnostic media at the `PCEX` payload-header check.

[#1281](https://github.com/mao2009/oss-pce-cd-bios/pull/1281) connects the selected track to the existing PUBLIC IPL loader. That loader checks the information sector, loads the body, assigns MPR2..6 and transfers to IPLJMP. Failed transfers do not transfer control, even if a partial body remains in RAM.

Finally, [#1282](https://github.com/mao2009/oss-pce-cd-bios/pull/1282) fixes a post-IPL baseline on **synthetic media**. A synthetic IPL calls **$1E EX_GETVER** through the public table and proves return with sentinels. The test separately confirms that calls to **$02 CD_BASE**, **$4A KEY_BIOS / EX_MEMOPEN**, and **$1D BM_FILES** still stop at their linked nonreturning stubs.

Those are not retail game startup results. They prove specific steps in a synthetic boot chain and give us a reproducible boundary to investigate next.

## 2. What was actually observed with retail media?

[PR #1277](https://github.com/mao2009/oss-pce-cd-bios/pull/1277) recorded a bounded normal-DEV run on no media, synthetic media, and authorized local retail discs, read-only.

The older media gate rejected retail discs because it expected the project's LBA 0 diagnostic magic.

After the READ TOC change, [PR #1280](https://github.com/mao2009/oss-pce-cd-bios/pull/1280) reports successful **selection of the first DATA track (track 2, nonzero INDEX 01)** for two authorized retail media observations. At that stage the diagnostic `PCEX` header check still refused further execution.

The subsequent PUBLIC IPL integration has verified **synthetic** INFO/BODY transfer and control handoff. It has **not** established a newly observed post-IPL retail boot or a retail title screen.

Previous experimental G5 observations also reached the **$02 → $33 → $4A** sequence before the $4A stub halted. Nothing in this snapshot establishes a compatible $4A body or clears that retail boot blocker.

The distinction is simple: **the boot machinery moved forward; actual retail compatibility has not been proven**.

## 3. Ordinary DEV implementations: 28 to 30 of 81

The canonical [DEV implementation inventory](https://github.com/mao2009/oss-pce-cd-bios/blob/main/spec/dev_implementations.json) and current README report **30 project-defined implemented routines** and **51 nonreturning stubs**.

Two additional slots reached ordinary DEV:

| Candidate | New project-owned DEV behavior | Merged PR |
| --- | --- | --- |
| **$34 EX_DMAMOD** | A locally specified VDC DMA-control routine linked into lower Bank0 OVERRIDES | [#1236](https://github.com/mao2009/oss-pce-cd-bios/pull/1236) |
| **$50 MA_DIV8U / MA_CBASIS** | An 8-bit division method taking AL/BL and returning CL/DL through work RAM | [#1260](https://github.com/mao2009/oss-pce-cd-bios/pull/1260) |

The $34 body is linked through the public table at $E09C, with five real-core test cases reported in its PR.

The $50 implementation is particularly important to describe precisely. It is **not** the older draft's A/X-argument routine. Its owner-chosen DEV contract uses **WRAM operands and results**, with explicit division-by-zero, remainder, flags, stack and interrupt-state tests. Its genuine System Card slot identity and ABI remain unverified.

All 81 canonical entries still have readiness **NOT_READY**, and these two implemented DEV services are **not** approved reference-equivalent services.

## 4. Multibank migration is now part of normal DEV

The project has also moved more existing operations out of Bank0 in the **normal** DEV profile, rather than merely exercising experimental mappings:

- [#1233](https://github.com/mao2009/oss-pce-cd-bios/pull/1233): migrate **$44 MA_SQRT** to Bank5.
- [#1254](https://github.com/mao2009/oss-pce-cd-bios/pull/1254): migrate **$42 MA_DIV16S** to Bank4.
- [#1241](https://github.com/mao2009/oss-pce-cd-bios/pull/1241): migrate **$41 MA_MUL16U** and **$4F MA_MUL16S** to Bank6.
- [#1267](https://github.com/mao2009/oss-pce-cd-bios/pull/1267): formally distinguish a **code_data** bank, suitable for non-API executable routines and display data such as the project logo.

A bank dispatcher is not a free jump. It changes the shape and depth of the stack frame and creates new MPR6 restoration and interrupt questions. The practical engineering lesson is that **relocating code must preserve the caller contract**, including operands, stack floors, flags, and safe rejection paths.

These are existing-routine relocations; none independently raises the DEV implementation count.

## 5. Genuine firmware observation: better evidence plumbing, not a verified ABI

Another large body of work concerns how to observe genuine System Card behavior without turning guesses into compatibility claims.

[PR #1284](https://github.com/mao2009/oss-pce-cd-bios/pull/1284) retains RETURN candidates and auxiliary records that earlier commercial-observation reports discarded. Existing authorized, read-only natural-execution observations of **$02, $1D, and $4A** include structurally correlated continuation candidates.

**A caller-correlated continuation is not the same as a proven executed RTS, nor is a repeated register value an established ABI return code.** The reference routines' input conditions, side effects, error behavior, and broader semantics remain unknown.

Beginning with [#1285](https://github.com/mao2009/oss-pce-cd-bios/pull/1285), the project has merged separate observation adapters for those slots, execution limits, bounded and sanitized records, isolation around disposable backup RAM, and stronger executor identity and process safeguards.

[PR #1303](https://github.com/mao2009/oss-pce-cd-bios/pull/1303) adds a native step-record adapter. [PR #1308](https://github.com/mao2009/oss-pce-cd-bios/pull/1308) connects that native executor to the permit and observation boundary, with real pinned-core integration tests using **synthetic BIOS and CD**.

But this is still **infrastructure**, not a new genuine reference run. The normal genuine-observation execution path remains **`GENUINE_EXECUTION_DISABLED`**, the reference JSR gate remains **BLOCKED**, and no ABI slot is promoted. [PR #1310](https://github.com/mao2009/oss-pce-cd-bios/pull/1310), additional boundary hardening, was still open at the inspected snapshot.

The useful outcome is a clearer distinction between a captured event, a structurally verified return, and a genuine API contract. It does not make the underlying compatibility problem disappear.

## 6. An experimental DEV BIOS Nightly

[PR #1272](https://github.com/mao2009/oss-pce-cd-bios/pull/1272) adds a separate daily **experimental DEV BIOS Nightly** workflow.

The workflow builds and verifies normal DEV and experimental configurations, but publishes only the approved normal-DEV artifact family. The multibank-experimental image is **not** uploaded as a general-public artifact. A release-gate refusal is part of the expected verification.

Nightly builds help make experimental work reproducible. They **are not** stable, compatible System Card releases.

[View the BIOS Nightly workflow](https://github.com/mao2009/oss-pce-cd-bios/actions/workflows/nightly-bios.yml).

## December 22 status

The inspected main commit is **`9115f723ab8`**.

| Evidence axis | Current result |
| --- | --- |
| Project-defined ordinary DEV implementations | **30/81** (previously 28/81) |
| Remaining nonreturning stubs | **51/81** |
| Logo → TOC → PUBLIC IPL → post-IPL API entry | **Verified on synthetic media** |
| Retail title screen | **Not demonstrated; `G5_OBSERVED=false`** |
| Genuine reference ABI VERIFIED | **0/81** |
| Reference BIOS direct JSR permitted | **0/81** |
| Owner-approved DEV_CALLABLE | **0** |
| Release eligibility | **false** |

The most meaningful improvement this week is the **connected, observable boot path**, not merely the extra two implemented DEV routines.

The remaining problem is still substantial: discover defensible input, output, timing, and side-effect contracts for the genuine firmware services required by retail software—and then implement and test those services without conflating synthetic success with genuine compatibility.

Project repository: https://github.com/mao2009/oss-pce-cd-bios

If this technical journey interests you, please consider [⭐ starring oss-pce-cd-bios on GitHub](https://github.com/mao2009/oss-pce-cd-bios). It helps other developers discover the project.

*This is an independent project, unaffiliated with the original platform's rights holders. No proprietary BIOS bytes, commercial media contents, or private media identifiers are published. Commercial-media observations are authorized local, read-only operations.*
