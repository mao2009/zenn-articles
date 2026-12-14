---
title: "PC Engine CD BIOS Devlog: 26 of 81 DEV Routines, Bank4/Bank5 Migration, and the $4A Boot Blocker"
published: true
description: "Three more DEV-only routines are merged, experimental Bank0 headroom improves through two migrations, and natural genuine-BIOS $4A traces clarify—but do not resolve—the boot blocker."
tags: [opensource, emulation, gamedev, devjournal]
devto_id: 5258612
---

I'm developing [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios), an independent, original open-source research project working toward a compatible PC Engine / TurboGrafx-CD System Card replacement.

[The previous update on December 10](https://github.com/mao2009/zenn-articles/blob/main/articles-en/oss-pce-cd-bios-progress-2026-12-10.md) covered normal-DEV multibank integration and the canonical implementation inventory reaching **23/81**.

The latest inspected main revision for this post is **12c71af5f92f**, as of **December 14, 2026, around 12:35 JST**.

Since that previous update, the normal DEV inventory has reached **26/81**. More importantly, two additional API bodies have been moved out of cramped Bank0 space in the **experimental** multibank profile, and natural-execution observation of genuine System Card slot **$4A** has become more detailed.

These are three different types of evidence: DEV implementation, experimental ROM execution, and external observation of original firmware. **None establishes a compatible retail BIOS, a verified genuine API ABI, or a successful game title-screen boot.**

## 1. Three more project-owned DEV APIs

The following routines entered main since the previous post:

| Candidate slot | Project-defined behavior | Merged PR |
| --- | --- | --- |
| $2F EX_BGOFF | Disables the BG display bit using the DEV VDC CR-shadow contract | [#1146](https://github.com/mao2009/oss-pce-cd-bios/pull/1146) |
| $30 EX_SPRON | Enables the sprite display SB bit via the same shadow | [#1198](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) |
| $31 EX_SPROFF | Clears the SB bit via the shadow | [#1198](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) |

The $30/$31 routines follow the previously established $2E/$2F/$32 CR-family rules: validate the work-RAM initialization marker, update and publish the shadow before the VDC write, reject uninitialized state without writing, and preserve the documented registers, bank mapping, and stack state.

[PR #1198](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) reports **9,268 passing host tests**, real-core Geargrafx execution of both slots, and **12 rejected contract mutants**.

The result is genuine *development* progress: the canonical [implementation ledger](https://github.com/mao2009/oss-pce-cd-bios/blob/main/spec/dev_implementations.json) and README now report **26 implemented project-defined DEV routines and 55 fallback stubs**.

But these routines have **not** been proven to reproduce genuine System Card calling conventions, side effects, or outputs. All 81 canonical readiness entries remain NOT_READY, and owner-approved DEV_CALLABLE entries remain zero.

## 2. Relieving Bank0 pressure through multibank placement

The PC Engine firmware image is 256 KiB, but the common Bank0's available API-body region is much more constrained, including a reserved diagnostic area at **$E800-$EFFF**.

The normal DEV build already moved **$3F MA_MUL8U** to Bank1 and **$45 MA_SIN** to Bank3 in the earlier migration. This round adds two further migrations specifically to the **experimental multibank profile**.

| API | New experimental location | Reported free Bank0 bytes before / after |
| --- | --- | --- |
| [#1215](https://github.com/mao2009/oss-pce-cd-bios/pull/1215) $42 MA_DIV16S | Bank4 | **0 → 203 B** |
| [#1219](https://github.com/mao2009/oss-pce-cd-bios/pull/1219) $44 MA_SQRT | Bank5 | **203 → 246 B** |

These are measured figures for the stated experimental layouts, **not a claim that every normal DEV API has moved to an extra bank**.

$42 is a particularly interesting example. Moving a signed division routine requires more than relocating object code: the quotient, remainder, flags, caller-frame write-back, stack depth, and MPR restore all matter.

[PR #1215](https://github.com/mao2009/oss-pce-cd-bios/pull/1215) reports **17 passing real-core cases** and an intentionally broken old-stack-reference mutant correctly detected as an MPR6 restore leak. The measured domain includes **I=1, D=1**. T=1 entry, IRQ reentrancy, and other unmeasured flag conditions are **not** silently promoted to verified.

[PR #1219](https://github.com/mao2009/oss-pce-cd-bios/pull/1219) then introduces the experimental Bank5 MA_SQRT body and dispatcher. Its evidence records **44 passing real-core cases**, a low-SP contract, and a stack-corruption negative check. That PR also reports the incremental **43-byte** Bank0 release, from 203 to 246 bytes.

Both changes help establish a scalable layout direction, while still keeping the 256 KiB image and reserved regions intact.

Supporting infrastructure matters, too. [PR #1202](https://github.com/mao2009/oss-pce-cd-bios/pull/1202) adds resolution of shared Bank0 routine symbols from banked bodies. [PR #1182](https://github.com/mao2009/oss-pce-cd-bios/pull/1182) binds every used bank's SHA-256 to its map, manifest, and linked-image evidence instead of trusting superficially well-formed fields.

The aim is not merely to make the ROM link, but to **prove which bank bytes were actually built and exercised**.

## 3. OVERRIDES_HI: a useful segment with an important capacity correction

[PR #1206](https://github.com/mao2009/oss-pce-cd-bios/pull/1206) introduced an optional Bank0 tail section called **OVERRIDES_HI**, intended for new DEV API bodies.

Its first normal-build layout offered a nominal **4,081 bytes**. However, G5 loader profiles occupy different amounts of the surrounding boot area, so a location that works for the normal image can overlap another profile.

[PR #1217](https://github.com/mao2009/oss-pce-cd-bios/pull/1217) therefore fixes the shared OVERRIDES_HI start at **$FF7A**, leaving a common region of **$FF7A-$FFF5 = 124 bytes** before the vectors.

That is a major reporting distinction: **4,081 B is a historical capacity measurement, not the shared available space after the fix**.

The related G5 loader issue is not all resolved just because the position is fixed. [PR #1218](https://github.com/mao2009/oss-pce-cd-bios/pull/1218) proposes explicitly excluding unrelated DEV-only bodies from G5 loader builds and **remains unmerged at this snapshot**.

Also still unmerged are the normal DEV implementation branches for [#1204 $47 MA_ATNI](https://github.com/mao2009/oss-pce-cd-bios/pull/1204) and [#1193 $33 EX_DSPOFF](https://github.com/mao2009/oss-pce-cd-bios/pull/1193).

The [#1212 $50 MA_DIV8U](https://github.com/mao2009/oss-pce-cd-bios/pull/1212) branch is only a prepared, **unlinked** body, with capacity and unresolved contract/slot-identity blockers. None of these branches counts toward the **26/81** current main inventory.

## 4. The first retail boot blocker is still $4A

A central blocker remains the behavior of candidate slot **$4A**, historically labeled KEY_BIOS / EX_MEMOPEN.

[PR #1179](https://github.com/mao2009/oss-pce-cd-bios/pull/1179) re-observed a bounded, authorized local commercial-media run using the project's experimental G5 image and the pinned Geargrafx core.

The observed table-entry progression was the same in the cold and warm runs:

    $02 → $33 → $4A (nonreturning unimplemented stub)

The important result is the **first confirmed stop at the $4A stub**, not a working game. The observation was an API-entry-and-halt finding; no retail title screen was reached.

Meanwhile, [PR #1177](https://github.com/mao2009/oss-pce-cd-bios/pull/1177) and [PR #1188](https://github.com/mao2009/oss-pce-cd-bios/pull/1188) report external observation of **genuine System Card firmware executing naturally**, without patching the ROM or issuing a directly authored call to a reference slot.

In those conditions, naturally reached $4A entries were correlated with candidate continuation points at the original caller. The recorded observations include stack restoration, matching MPR maps before and after, and repeated A/X/P values.

That is meaningful information about the **external behavior of a specific natural call path**. But the exact JSR/RTS instruction identity was not established by this observer, and the meaning of the returned values and success/failure rules remain unknown. Neither the project-defined DEV $4A behavior nor a universal genuine ABI can be derived from those repeated values alone.

[PR #1208](https://github.com/mao2009/oss-pce-cd-bios/pull/1208) adds validity-aware read-trace work, and [PR #1214](https://github.com/mao2009/oss-pce-cd-bios/pull/1214) investigates address-membership probing.

One limitation is particularly significant: the pinned Geargrafx breakpoint API exposes the **reading instruction's opcode address**, not necessarily the data address being read. A zero-hit result for a particular target address is therefore **INCONCLUSIVE without a firing positive control**. It must not be presented as proof that the API never accesses that address.

In short: **observing natural execution of $4A is not the same as knowing its contract**. The experimental G5 first-stop blocker remains unresolved.

## 5. Treating unknown contracts and case verdicts conservatively

The project has also strengthened the rules for saying what is known.

[PR #1200](https://github.com/mao2009/oss-pce-cd-bios/pull/1200) adds a pre-development evidence package for **$29 EX_VSYNC** without inventing a callable routine. Reading VDC status changes latch/IRQ state, while the genuine API's inputs, return values, wait semantics, and interrupt contract remain unknown. Its implementation stays blocked.

[PR #1197](https://github.com/mao2009/oss-pce-cd-bios/pull/1197) separates public VDC facts, the project-defined experimental **$34 EX_DMAMOD** contract, and still-unknown reference semantics. The existing experimental Bank2 body is not thereby promoted into the ordinary DEV inventory.

[PR #1189](https://github.com/mao2009/oss-pce-cd-bios/pull/1189) establishes a canonical seven-state model for individual black-box cases, with strict fail-closed interpretation. [PR #1201](https://github.com/mao2009/oss-pce-cd-bios/pull/1201) additionally requires BLOCKED results to carry the matching reason category.

A **case-level PASS does not automatically promote an API to genuine-ABI VERIFIED**. Runner evidence and canonical compatibility claims remain separate axes.

CI diagnostics improved too: [PR #1187](https://github.com/mao2009/oss-pce-cd-bios/pull/1187) and [PR #1199](https://github.com/mao2009/oss-pce-cd-bios/pull/1199) preserve partial output from timed-out subprocesses, including the serial executor path. No new end-to-end CI acceleration figure is claimed here.

## December 14 snapshot

The latest main revision inspected for this entry was **12c71af5f92f**.

| Evidence axis | Status |
| --- | --- |
| Canonical ordinary DEV implementations | **26/81** |
| Remaining default stubs | **55/81** |
| Experimental extra-bank migrations in this update | **$42 → Bank4; $44 → Bank5** |
| Genuine reference ABI VERIFIED | **0/81** |
| Permitted reference-firmware JSR entries | **0/81** |
| Owner-approved DEV_CALLABLE | **0** |
| Retail title-screen success | **Not demonstrated; G5_OBSERVED=false** |
| Release eligibility | **false** |

This round genuinely added three development routines and recovered measurable Bank0 space through bank placement. It also provided more external evidence about the natural execution of a central genuine-firmware API—without inventing what the returned values mean.

The main challenge remains converting those limited observations into a justified, testable compatibility contract and ultimately removing the **$4A boot blocker**.

Project repository: https://github.com/mao2009/oss-pce-cd-bios

Key merged PRs: [#1198 DEV routines](https://github.com/mao2009/oss-pce-cd-bios/pull/1198) · [#1215 Bank4 migration](https://github.com/mao2009/oss-pce-cd-bios/pull/1215) · [#1219 Bank5 migration](https://github.com/mao2009/oss-pce-cd-bios/pull/1219) · [#1217 OVERRIDES_HI placement](https://github.com/mao2009/oss-pce-cd-bios/pull/1217) · [#1179 G5 first stop](https://github.com/mao2009/oss-pce-cd-bios/pull/1179) · [#1188 natural $4A observations](https://github.com/mao2009/oss-pce-cd-bios/pull/1188).

*This independent project is unaffiliated with NEC, Hudson Soft, Konami, or other rights holders. It does not publish or redistribute proprietary BIOS code, commercial media contents, or private media identifiers. Genuine-firmware observations were limited to authorized, local, read-only execution.*
