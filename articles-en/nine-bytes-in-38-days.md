---
title: "It Took 38 Days to Write 9 Bytes of Code"
published: true
description: "What a nine-byte compatibility BIOS routine taught me about evidence, tests, and AI-assisted development."
tags: ["programming", "ai", "opensource", "testing"]
devto_id: 5369363
---

Seven assembly instructions. Nine bytes. Thirty-eight days.

That is how long it took to integrate a single BIOS API implementation into my open-source compatibility BIOS for the PC Engine CD-ROM², measured from the first observed boot blocker to integration into the normal development BIOS.

The resulting implementation looks like this:

```asm
CLV
CLC
CLD
CLI
LDX #$83
LDA #$68
RTS
```

Writing these instructions was not the difficult part.

Knowing which instructions to write was.

## Making progress is not the same as being correct

On November 17, 2026, I encountered an unimplemented BIOS API, slot `$4A`, during boot testing.

Returning immediately could allow the caller to continue. But that would not establish whether the implementation was correct. A diagnostic stub can be useful for exploration without being suitable for integration.

What values should the API return? Which registers should it preserve? Does it modify memory or hardware state? What are its calling conventions?

Without answers to these questions, an apparently successful execution can conceal incorrect behavior.

## The work behind nine bytes

Before accepting the implementation, the project needed:

- Runtime observations and differential analysis
- A documented development contract
- Register and memory-state verification
- Emulator-core integration tests
- Regression tests and independent code review
- Careful management of limited ROM space

The nine-byte implementation ultimately increased occupied ROM space by only two bytes: five bytes were recovered by removing the old stub and two more through layout adjustments. The available space in the relevant region went from 18 to 16 bytes.

It was integrated into the normal development BIOS on December 26 (Japan time), after the required checks passed.

This does not mean that the original BIOS ABI has been fully verified. The implementation satisfies a deliberately limited development contract; unobserved cases remain unverified.

## What AI does not solve

AI-assisted development can dramatically reduce the effort required to generate code.

But generation is only one part of software engineering.

An AI can generate an implementation for an unknown interface. It cannot make an unsupported assumption become a verified fact.

The more easily we generate software, the more important it becomes to establish whether that software is correct.

## Final thoughts

It took 38 elapsed days—not 38 full days of labor—to reach a point where seven assembly instructions could be accepted.

The most important development work was not writing those instructions.

It was establishing the evidence that justified them.

**The cost of software is not necessarily proportional to its size.**

- [Project repository](https://github.com/mao2009/oss-pce-cd-bios)
- [Initial boot-blocker investigation](https://github.com/mao2009/oss-pce-cd-bios/issues/802)
- [Implementation pull request](https://github.com/mao2009/oss-pce-cd-bios/pull/1344)

## Related article

- [Implementing 'You Can't' for AI Coding Agents](https://dev.to/a/53pda)

*This article is based on actual project records and was drafted with AI assistance. No commercial game titles or private media identifiers are disclosed.*
