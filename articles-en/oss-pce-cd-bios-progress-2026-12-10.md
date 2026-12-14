---
title: "PC Engine CD BIOS Devlog: Normal DEV Goes Multibank, 23 of 81 Routines, and Stronger Real-Core Evidence"
published: true
description: "Normal DEV multibank support is now merged, EX_DSPON raises project-defined routines to 23/81, and real-core tests grow. Genuine BIOS ABI verification remains zero."
tags: [opensource, emulation, gamedev, devjournal]
devto_id: 5227556
---

I'm developing [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios), an independent open-source project researching a future PC Engine / TurboGrafx-CD System Card replacement.

[The December 9 update](https://github.com/mao2009/zenn-articles/blob/main/articles-en/oss-pce-cd-bios-progress-2026-12-09.md) focused on external observation of genuine firmware and correcting an EDC/ECC hypothesis that had been confounded by trace output overflow.

Today's snapshot brings an architectural milestone: **the normal development ROM now has a formal multibank build path**, and a new **project-defined EX_DSPON routine raises the canonical DEV count from 22/81 to 23/81**. There is also substantially more real-core evidence for existing DEV services.

The verified snapshot is **main `062206a84bc8` on December 10, 2026, around 12:08 JST**.

These are development and test milestones, not proof of a retail-compatible BIOS. Genuine reference-firmware ABI verification remains **0/81**.

For readers following emulator or firmware development: DEV means the project-defined development ROM, not verified original firmware compatibility. Multibank layout distributes code across switchable ROM regions; ABI means the binary-level calling contract. The architectural change creates room for implementation, while real-core tests and genuine-firmware observations address separate verification questions.

## 1. Multibank is no longer only an experimental side build

Earlier progress demonstrated moving one API body into an extra ROM bank while keeping a public table entry and dispatcher in common Bank0. But the ordinary DEV firmware had not yet adopted the architecture.

[PR #1106](https://github.com/mao2009/oss-pce-cd-bios/pull/1106), merged on December 9, **formalized the normal-DEV multibank build path**.

Its explicitly migrated routines are:

| DEV API | Normal DEV placement |
| --- | --- |
| `$3F MA_MUL8U` | Body in Bank1, dispatcher in Bank0 |
| `$45 MA_SIN` | Body in Bank3, dispatcher in Bank0 |

The public API table, boot machinery and vectors remain in the common bank. The dispatcher saves MPR6, maps the target body bank, invokes the body, then restores MPR6 before returning to the original caller.

```text
Bank0 API table
    -> Bank0 dispatcher
    -> save / switch MPR6
    -> Bank1 or Bank3 API body
    -> return to Bank0 dispatcher
    -> restore MPR6
    -> return to original caller
```

The integration also addressed a real **low-stack-pointer defect**. An indexed access into the stack page could cross into unrelated work RAM when a base offset was combined with a large index. That corrupted the MPR6 restore value and even the observed MA_SIN result for some low-SP cases.

The fixed far-call trampoline keeps the post-body reads inside the proper stack page. The PR evidence includes all 256 MA_SIN angles across several caller-SP and MPR6 seeds, MA_MUL8U cases, mutants, and interleaved calls. [PR #1128](https://github.com/mao2009/oss-pce-cd-bios/pull/1128) further tests the MPR6 restore boundary and rejects a deliberately broken restore sequence.

The image remains **256 KiB**, with the reserved **`$E800-$EFFF` area untouched**. Not every routine has migrated to another bank; this is a controlled, incremental architecture.

## 2. EX_DSPON $32 brings the DEV inventory to 23/81

[PR #1103](https://github.com/mao2009/oss-pce-cd-bios/pull/1103) then merged a project-owned, development-only **`$32 EX_DSPON`** implementation.

The implementation operates under the project's own VDC CR-shadow contract. It checks the initialization marker at `$2503`, updates the BB and SB bits in the CR-low shadow, publishes the shadow to VDC R05, and restores the caller-visible state within its documented contract. A missing initialization marker causes a refusal without a VDC or shadow write.

The reported pinned-Geargrafx evidence includes **eight positive scenarios and seven distinct contract mutants rejected**. The PR also strengthens the link between an accepted ROM build and the trusted ld65 debug records used to construct mutation tests.

This adds a real DEV routine on main, not just another pending branch.

The canonical `spec/dev_implementations.json` ledger and README now show:

- **23 of 81** project-defined DEV implementations;
- **58 of 81** fallback stubs;
- every entry still **`NOT_READY`**;
- independently verified reference ABI: **0 of 81**.

This is a limited, original DEV contract, **not** confirmation of the genuine System Card EX_DSPON calling convention or hardware behavior.

## 3. More real-core checks, with explicit observation limits

Several merged PRs expand real-core and mutation evidence without changing the underlying production bodies.

| API / area | Added evidence | PR |
| --- | --- | --- |
| `EX_IRQOFF $2D` | Tests interrupt-mask behavior and register/RAM preservation; later wires the suite into dev-integration | [#1124](https://github.com/mao2009/oss-pce-cd-bios/pull/1124), [#1150](https://github.com/mao2009/oss-pce-cd-bios/pull/1150) |
| `EX_SETRCR $38`, `EX_SETDMA $3B` | Real-core VDC address-register contracts and boundary rejection | [#1113](https://github.com/mao2009/oss-pce-cd-bios/pull/1113) |
| `EX_SETRED $39` | VDC read-address path checked on the pinned core | [#1129](https://github.com/mao2009/oss-pce-cd-bios/pull/1129) |
| `EX_SCRSIZ $23` | Eight real-core cases and four mutants with expected reasons | [#1137](https://github.com/mao2009/oss-pce-cd-bios/pull/1137) |
| `EX_BGON $2E` | Initialization and low-SP boundaries; shadow-publication mutant | [#1134](https://github.com/mao2009/oss-pce-cd-bios/pull/1134) |
| `EX_SETDMA $3B` dedicated suite | Eight positive cases and two reason-specific mutants, building on earlier coverage | [#1147](https://github.com/mao2009/oss-pce-cd-bios/pull/1147) |

These are deliberately **project-defined development-contract** checks. For example, the dedicated EX_SETDMA probe exposes and checks DESR, while SOUR, LENR and DVSSR remain **unobserved** in that particular probe. There is no claim that a full DMA transfer or genuine ABI semantics have been verified.

[PR #1114](https://github.com/mao2009/oss-pce-cd-bios/pull/1114) also expanded synthetic CD-ROM RAM testing from representative samples to **the complete 64 KiB**: eight 8 KiB banks, every byte exercised with two address-derived write/read patterns, plus mapping and boundary checks. This is pinned-emulator evidence, not proof on physical hardware or via CD-DMA writes.

At the [#1134](https://github.com/mao2009/oss-pce-cd-bios/pull/1134) measurement point, Bank0's OVERRIDES ended at `$E79F`, leaving **96 bytes of space** before `$E800`. That is a configuration-specific measurement, not a promise that all future APIs will fit.

## 4. CD experiments: sequential reads and a new one-sector RAM-load helper

The synthetic CD execution path has also become more inspectable.

[PR #1127](https://github.com/mao2009/oss-pce-cd-bios/pull/1127) tested two successive READ commands, including complete buffer replacement on a successful second read and retention of the first buffer when the second read fails.

[PR #1153](https://github.com/mao2009/oss-pce-cd-bios/pull/1153) added real PC attribution for observed hits, second-read SP/MPR checks, SCSI phase ordering, a repeat-boundary case, and manifest refresh after a binary fixture mutation. The resulting CDLOAD_EXEC report covers **21 scenarios across cold and warm conditions**.

The observer still exposes only a **32-byte buffer head** between READs, so claims about the intermediate full-buffer state remain limited.

More importantly, [PR #1135](https://github.com/mao2009/oss-pce-cd-bios/pull/1135) merged an experimental **one-sector RAM-load helper**. It reuses the project's existing CD_READ one-sector transport path, validates medium, length and destination before initiating the transfer, then copies exactly 2048 bytes from the staging buffer into the approved work-RAM destination.

It **does not** connect a jump-table slot, transfer the PC to the loaded code, or implement genuine `CD_EXEC $05`.

The PR's host tests ran, but **its new real-core RAM-load test was NOT_RUN** in that development environment because the pinned emulator/toolchain was unavailable. A host PASS is not interchangeable with real-core execution evidence.

## 5. CD_EXEC and EX_VSYNC remain blocked by unknown ABI contracts

[PR #1133](https://github.com/mao2009/oss-pce-cd-bios/pull/1133) classifies CD_EXEC-related knowledge into **caller-side confirmed facts**, **unconfirmed callee behavior**, and **DEV-only synthetic fixture conventions**.

The fact that a synthetic payload can be loaded or executed by project-owned machinery cannot establish what the original System Card `CD_EXEC $05` expects, returns, preserves, or transfers control to. **Slot $05 remains unimplemented and not callable**.

[PR #1136](https://github.com/mao2009/oss-pce-cd-bios/pull/1136) similarly records **`BLOCKED_ABI` for `EX_VSYNC $29`**.

An apparently simple “wait for vertical blank” loop is not semantically neutral: reading VDC status can clear latched status and interact with IRQ state. The genuine firmware's exact inputs, return values, timing and interrupt behavior are not yet known, and the requisite VBlank IRQ/hook architecture is not implemented. Adding a convenient polling stub would create a false compatibility claim.

Here, **declining to invent an API body is a positive engineering decision**.

## 6. Genuine-BIOS TABLE-entry observation: a bounded zero, not a proof of absence

[PR #1132](https://github.com/mao2009/oss-pce-cd-bios/pull/1132) adds an optional caller-scope distinction to the read-only API-entry observer so it can consider calls originating inside genuine BIOS code as well as calls originating from WRAM.

In the recorded genuine-firmware observations using a synthetic, non-bootable disc and pinned Geargrafx, **10 million instructions per cold cycle and 10 million per warm-media cycle** were examined. The original WRAM caller scope reported **zero TABLE entries**. A pre-fix **union** of WRAM and BIOS-internal callers also reported zero TABLE entries.

There is a subtle but important correction: the union's **non-TABLE transition counts do not belong to the BIOS-internal-exclusive scope**. After fixing the exclusive caller predicate, **the genuine BIOS was not rerun with that new scope**.

Under the same bounded run conditions, zero TABLE entries in the larger union implies zero in its subset, but that is an **inference**, not an independent new exclusive-scope measurement.

The four targeted APIs—`EX_VSYNC $29`, `CD_EXEC $05`, `EX_DSPON $32`, and `EX_BGON $2E`—therefore produce **eight INCONCLUSIVE cold/warm case cells**. No API is judged MATCH or MISMATCH. Budget-limited zero observations do not establish that the calls can never happen.

The permanent reference-JSR gate remains **0/81** and no direct call into a proprietary BIOS slot was introduced.

## Status: December 10, 2026

The main revision verified for this entry is **`062206a84bc8`**, after [PR #1147](https://github.com/mao2009/oss-pce-cd-bios/pull/1147) merged.

| Evidence axis | Status |
| --- | ---: |
| Canonical ordinary DEV implementations | **23/81** |
| Remaining stubs | **58/81** |
| Normal DEV multibank path | **Merged for selected routines** |
| Genuine ABI VERIFIED | **0/81** |
| Genuine reference JSR permitted | **0/81** |
| Owner-approved `DEV_CALLABLE` | **0** |
| Retail title-screen demonstration | **No; `G5_OBSERVED=false`** |
| Release eligibility | **false** |

There are also ongoing, **unmerged** follow-ups: [PR #1146](https://github.com/mao2009/oss-pce-cd-bios/pull/1146) for a DEV `EX_BGOFF $2F` routine and [PR #1148](https://github.com/mao2009/oss-pce-cd-bios/pull/1148) for further API-entry-probe support, among others. Those branches are not counted as completed main functionality.

This update is significant because it combines an **architectural change that actually reached normal DEV**, an **additional implemented routine**, and **more precise real-core evidence for existing code**.

The unresolved genuine ABI contracts are equally important. A development routine that works on a pinned emulator remains different from an API proven compatible with the original System Card firmware. Keeping those claims separate is how the project can progress without fooling itself.

Repository: https://github.com/mao2009/oss-pce-cd-bios

Key PRs: [#1106 normal DEV multibank](https://github.com/mao2009/oss-pce-cd-bios/pull/1106) · [#1103 EX_DSPON](https://github.com/mao2009/oss-pce-cd-bios/pull/1103) · [#1132 genuine TABLE observation](https://github.com/mao2009/oss-pce-cd-bios/pull/1132) · [#1135 RAM-load helper](https://github.com/mao2009/oss-pce-cd-bios/pull/1135) · [#1136 EX_VSYNC contract](https://github.com/mao2009/oss-pce-cd-bios/pull/1136).

*This independent project is unaffiliated with NEC, Hudson Soft, Konami, or other rights holders. It does not distribute proprietary BIOS images, commercial media contents, or extracted copyrighted code. Genuine-firmware observations are limited to approved, local, read-only scope.*
