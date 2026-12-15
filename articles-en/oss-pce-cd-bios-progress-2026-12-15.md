---
title: "PC Engine CD BIOS Devlog: 28/81 DEV Routines and More Trustworthy Geargrafx Evidence"
published: true
description: "Two DEV-only APIs merged, bringing the inventory to 28/81. G5 build boundaries, debugger/MCP integration, and executed-core provenance also improved; reference ABI remains unverified."
tags: [opensource, emulation, gamedev, devjournal]
devto_id: 5268066
---

I'm building [oss-pce-cd-bios](https://github.com/mao2009/oss-pce-cd-bios), an independent open-source research project working toward a PC Engine / TurboGrafx-CD System Card-compatible firmware.

In [the December 14 update](https://github.com/mao2009/zenn-articles/blob/main/articles-en/oss-pce-cd-bios-progress-2026-12-14.md), the canonical project-defined DEV implementation count stood at **26/81**, with experimental Bank4/Bank5 migrations underway and a persistent **$4A** blocker in the experimental retail-title boot path.

The December 15 snapshot brings two more merged DEV implementations, **28/81**, together with fixes to diagnostic ROM layouts and progress toward making Geargrafx execution evidence more trustworthy.

**Snapshot:** main **`3be78adc1db2`**, after PR #1235 merged at **10:27 JST on December 15, 2026**.

This remains development firmware. **Genuine System Card ABI VERIFIED is 0/81, and no retail title-screen boot or compatible release has been demonstrated.**

## Two more project-defined API bodies reached main

Two previously pending PRs merged into the ordinary development firmware:

| Candidate slot | Project-owned DEV implementation | Merged PR |
| --- | --- | --- |
| **$47 MA_ATNI** | Limited, project-specified numeric routine | [#1204](https://github.com/mao2009/oss-pce-cd-bios/pull/1204) |
| **$33 EX_DSPOFF** | VDC display control through the project's CR-shadow convention | [#1193](https://github.com/mao2009/oss-pce-cd-bios/pull/1193) |

Both use the newly formalized Bank0 **OVERRIDES_HI** area. Its cross-profile placement is constrained to **$FF7A–$FFF5**, not the much larger historical tail capacity reported before the placement fix.

The DEV EX_DSPOFF body follows the project's established CR-family rules: validate the initialized shadow marker, apply the selector-dependent mask to the low CR image, publish the updated shadow before writing VDC R05, preserve the documented caller-visible state, and reject an uninitialized shadow without performing the write.

PR #1193 records **eight real-core runs and six mutants rejected**. The entry is resolved from the real API jump table to the linked DEV body, rather than being silently credited to the experimental G5 version.

The MA_ATNI PR likewise integrated a project-defined body with checks around table-entry execution, numerical cases and low-stack-pointer behavior. The code and its associated evidence are not presented as a reconstructed original System Card contract.

The canonical [DEV implementation ledger](https://github.com/mao2009/oss-pce-cd-bios/blob/main/spec/dev_implementations.json) and README now show:

| Metric | December 14 | December 15 |
| --- | ---: | ---: |
| Project-owned DEV implementations | **26/81** | **28/81** |
| Remaining nonreturning stubs | **55/81** | **53/81** |
| Independently VERIFIED genuine ABI | **0/81** | **0/81** |
| Owner-approved DEV_CALLABLE | **0** | **0** |

Every canonical entry remains **NOT_READY**. A callable development-only routine is not an approved, compatible replacement service.

## G5 loader capacity: distinguishing required routines from irrelevant bodies

The Bank0 tail placement also exposed a practical build problem. The normal DEV ROM and experimental G5 diagnostic variants do not need the same set of bodies, and their loader/BOOT code sizes differ.

[PR #1218](https://github.com/mao2009/oss-pce-cd-bios/pull/1218) adds an explicit build contract so G5 profiles can **exclude new DEV-only API bodies that their experiment does not need**, while the ordinary DEV firmware still links those bodies.

The exclusion is narrow and checked: no original API-table address is exempted, the reserved `$E800-$EFFF` overlay remains untouched, and the protected API area's exact-identity condition is maintained. In the G5 build, the experimental $33 entry remains separate from the newly merged normal-DEV $33 body.

A related issue affected the `cdread`, `startup` and `reset_entry` diagnostic builders. Their trailing-byte checks previously expected all bytes after diagnostic code to be `$FF` through the vector area, conflicting with legitimate OVERRIDES_HI body bytes.

[PR #1228](https://github.com/mao2009/oss-pce-cd-bios/pull/1228) fixes this **without relaxing the entire tail**:

- From diagnostic code end up to **$FF7A**, padding must still be `$FF`.
- From **$FF7A up to $FFF6**, the diagnostic image must match the **previously verified normal DEV ROM byte for byte**.
- The diagnostic code cannot overlap the reserved tail, and the vector, ROM-size and API-area invariants stay in force.

The point is not merely to allow a new binary to link. It is to **authorize precisely the intended bytes and reject everything else**.

## Geargrafx 1.8.10 comparison and MCP argument correction

[PR #1223](https://github.com/mao2009/oss-pce-cd-bios/pull/1223) examined the project's pinned Geargrafx revision against release **1.8.10** and upstream development. Its scoped A/B suite covered 14 areas, including CD READ, IPL paths, IRQ behavior, RUN input and a multibank test.

For those tested areas, **behavior was the same**. No existing project blocker was resolved by simply trying 1.8.10, so the **formal test pin was retained**. The newer release may still be useful as an auxiliary comparison, but is not automatically accepted as equivalent formal evidence.

The investigation also identified a tooling bug: the project's MCP checkpoint harness used guessed argument shapes instead of the actual server schemas.

[PR #1226](https://github.com/mao2009/oss-pce-cd-bios/pull/1226) corrects those calls. For example:

```json
{"enabled": true}
```

is the server's `set_trace_log` argument, rather than the old `{"action": "start"}`. Memory requests use a SYSTEM RAM area and an offset, so CPU address `$2200` corresponds to offset `$0200` within the `$2000` SYSTEM RAM window.

The PR checked the live `initialize` and `tools/list` capabilities of the pinned and 1.8.10 binaries. **It did not claim a completed end-to-end checkpoint run within that PR**.

## Was the tested binary really the pinned core?

This is one of the more consequential infrastructure changes.

Previously, some real-core reports could repeat the Geargrafx revision declared in a configuration file without independently binding that declaration to the executable that actually ran.

[PR #1227](https://github.com/mao2009/oss-pce-cd-bios/pull/1227) adds build-time provenance records and executable-byte hash checks. The evidence can distinguish:

- **FORMAL:** an accepted local build matching the pinned core;
- **AUXILIARY:** a known separate comparison build, such as 1.8.10;
- **UNKNOWN/REFUSED:** identity or provenance is missing, contradictory, or not trusted.

That is a better basis for reproducibility, but it is not a compatibility result by itself. Local manifests are not signed attestations, and historical observations are **not retroactively upgraded** just because a new check was merged.

Two follow-ups remain unmerged as of the snapshot: [#1231](https://github.com/mao2009/oss-pce-cd-bios/pull/1231) tightens exact linked-input identity and evidence gates, and [#1232](https://github.com/mao2009/oss-pce-cd-bios/pull/1232) fixes trace re-enabling and freshness checks across MCP media loads and resets. Their PR-level test evidence is not automatically a claim about current main.

## MA_SQRT Bank5 in normal DEV is still a draft

[PR #1219](https://github.com/mao2009/oss-pce-cd-bios/pull/1219) already merged the **experimental** Bank5 migration for `$44 MA_SQRT`. That is distinct from [PR #1233](https://github.com/mao2009/oss-pce-cd-bios/pull/1233), which aims to migrate the same routine in **normal DEV**.

PR #1233 remains **Draft**. The latest reported design adds a caller-SP guard that rejects entry below **$09**, because the banked dispatcher's stack cost is greater than the old single-bank body's.

With that guard included, the candidate reports **46 bytes of Bank0 headroom and 28 net bytes freed**. Earlier figures of 51 bytes free / 43 bytes freed belong to the **pre-guard candidate** and should not be reused as current numbers.

The new default-image hash and the modified caller-SP contract require appropriate owner decisions and verification before merging. This capacity change **must not be counted as completed on main**.

Meanwhile, [PR #1212](https://github.com/mao2009/oss-pce-cd-bios/pull/1212) keeps `$50 MA_DIV8U` as an **unlinked fixture**, blocked both by capacity and by the unresolved DIV8U-versus-CBASIS slot contract. It is not the 29th implemented API.

## A project-support link is now in the repository

[PR #1235](https://github.com/mao2009/oss-pce-cd-bios/pull/1235) merged a `.github/FUNDING.yml` GitHub Sponsors entry and synchronized Japanese/English README support sections.

That makes the project-support route visible in the repository. **The configuration merge alone does not establish that a sponsorship payment has been received or that an account's payout setup has been verified.**

## Status on December 15

The inspected main head is **`3be78adc1db2`**.

| Evidence axis | Status |
| --- | --- |
| Project-defined ordinary DEV implementations | **28/81** |
| Remaining nonreturning stubs | **53/81** |
| Genuine System Card ABI VERIFIED | **0/81** |
| Direct reference BIOS JSR permitted | **0/81** |
| Owner-approved DEV_CALLABLE | **0** |
| Retail title-screen demonstration | **No — `G5_OBSERVED=false`** |
| Release eligible | **false** |

The prior bounded G5 retail-title experiment still ended at the **`$02 → $33 → $4A`** path, with **$4A hitting the unimplemented stub**. The merged work in this update does not establish the genuine $4A contract or clear that boot blocker.

Two more project-owned API bodies now exist in main, and the surrounding build and observation infrastructure is more precise. The remaining work is still substantial: the challenge is to turn limited, externally observed genuine-firmware behavior into defensible compatible contracts, not simply to increase a DEV routine counter.

Repository: https://github.com/mao2009/oss-pce-cd-bios

Key PRs: [#1204 MA_ATNI](https://github.com/mao2009/oss-pce-cd-bios/pull/1204) · [#1193 EX_DSPOFF](https://github.com/mao2009/oss-pce-cd-bios/pull/1193) · [#1218 G5 build contract](https://github.com/mao2009/oss-pce-cd-bios/pull/1218) · [#1227 executable provenance](https://github.com/mao2009/oss-pce-cd-bios/pull/1227) · [#1233 normal-DEV MA_SQRT draft](https://github.com/mao2009/oss-pce-cd-bios/pull/1233).

If you found this devlog useful or are interested in the project, please consider [⭐ starring oss-pce-cd-bios on GitHub](https://github.com/mao2009/oss-pce-cd-bios). It helps more developers discover the project.

*This independent project is unaffiliated with NEC, Hudson Soft, Konami, or other rights holders. It does not publish proprietary BIOS bytes, commercial media contents, or extracted copyrighted code. Genuine-firmware observations remain limited to authorized local, read-only use.*
