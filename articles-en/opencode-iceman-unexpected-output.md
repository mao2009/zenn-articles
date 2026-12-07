---
title: "Possible LLM Training Data Leakage? OpenCode Go Unexpectedly Output 12,300 Lines of Exam Papers"
published: true
tags: ["ai", "security", "llm", "opencode"]
description: "An incident report on unexpected document-like output from Iceman Contributor Free during a normal coding task, with alternative explanations and investigation steps."
devto_id: 5202545
---

## Introduction

On December 7, 2026, while using OpenCode Go for ordinary software development, I encountered an unusual incident.

Approximately 12,300 lines of text unrelated to the coding task appeared in the model output. The content appeared to contain Indian examination papers covering nursing, sociology, and other subjects, including LaTeX formatting and apparent OCR artifacts.

Could this have been an unintended reproduction of training data? I cannot establish that conclusion yet, but the incident is worth documenting.

## Environment

| Item | Details |
|---|---|
| Coding agent | OpenCode |
| Provider | OpenCode Go |
| Model | Iceman Contributor Free |
| Model ID | `opencode-go/iceman-contributor-free` |
| Date | December 7, 2026 |

This happened during an ordinary coding task, not during a deliberate training data extraction experiment.

## What happened?

The output contained approximately 12,300 lines, including what appeared to be:

- Indian examination papers
- Nursing and sociology questions
- Examination dates ranging from 2012 to 2024
- LaTeX-formatted text
- Apparent OCR recognition errors
- Long sequences of document-like content

None of this appeared relevant to the development task.

The combination of document structure and apparent OCR artifacts was particularly unusual. It looked like a collection of document text being emitted rather than an ordinary incorrect coding answer.

I am not publishing the raw output or excerpts because their origin, copyright status, and potential sensitivity have not been established.

## Could this be training data memorization?

Large language models can sometimes reproduce portions of their training data. Research by [Carlini et al.](https://arxiv.org/abs/2012.07805) and [Nasr et al.](https://arxiv.org/abs/2311.17035) has demonstrated extractable memorization in language models under certain conditions.

The incident might be related to this phenomenon, but unusual output alone does not establish training data reproduction. I have not identified the source documents or verified that they were included in the model's training corpus.

## Alternative explanations

| Hypothesis | Description |
|---|---|
| Training data memorization | The model reproduced previously learned documents |
| Context contamination | Unrelated content entered the model's input context |
| Session handling failure | A request or session was processed incorrectly |
| Response processing failure | An issue occurred in response routing, streaming, or display |
| Abnormal generation | The model generated document-like content without reproducing an actual training example |

There is no evidence establishing that another user's private data was exposed.

Distinguishing these explanations requires further investigation, potentially with the provider's assistance.

## The Contributor Free data policy

The [OpenCode Go documentation](https://opencode.ai/docs/console/go/#privacy), checked on December 7, 2026, describes Iceman Contributor Free as a temporary free offering that permits prompts and completions to be used for model improvement. It is listed as not supporting Zero Data Retention.

This is worth considering when choosing models for proprietary source code or sensitive information.

However, the policy does not establish any causal connection with this incident. Data retention, model improvement, memorization, and cross-session data exposure are separate issues.

## Why this matters for coding agents

An AI coding agent is more than a chatbot. Depending on its permissions, it can read and modify files, run commands and tests, generate documentation, create commits, or interact with external services.

Unexpected output could therefore affect subsequent actions or introduce unrelated content into repository files. These are potential risks, not confirmed consequences of this incident.

Abnormal-output detection and execution boundaries matter when agents operate autonomously.

## What should be investigated?

A useful investigation would examine:

1. Original request and response.
2. Session and request identifiers.
3. Tool execution history.
4. Whether the content was present in the input context.
5. Whether the output matches existing public documents.
6. Reproducibility in an isolated session using a benign task.
7. Whether the provider can identify a processing or inference issue.

These investigations have not established a root cause.

## Practical precautions

- Stop affected workflows when unrelated documents appear.
- Preserve diagnostic evidence securely.
- Inspect repository changes and relevant external actions.
- Avoid executing instructions contained in unexpected output.
- Avoid redistributing potentially sensitive raw logs.
- Review data retention and model improvement policies.
- Restrict autonomous execution permissions.

Instructions in AGENTS.md can help define incident handling, but they should not be the only protection. Execution limits and independent validation are also important.

## Conclusion

I observed approximately 12,300 lines of unrelated examination documents while using Iceman Contributor Free through OpenCode Go.

Unintended training data reproduction is one possible explanation, but it remains unconfirmed.

As coding agents become increasingly integrated into development workflows, their data-handling behavior and failure modes deserve attention alongside their coding capabilities.

Has anyone experienced similar behavior? I would be interested in comparing observations without redistributing potentially sensitive or copyrighted material.

This article is an incident report, not confirmation of a training data breach, cross-user data exposure, or security vulnerability.

## References

- [OpenCode Go documentation](https://opencode.ai/docs/console/go/)
- [Extracting Training Data from Large Language Models](https://arxiv.org/abs/2012.07805)
- [Scalable Extraction of Training Data from (Production) Language Models](https://arxiv.org/abs/2311.17035)

## Related articles

- [Implementing 'You Can't' for AI Coding Agents](https://dev.to/a/53pda)
- [The Overengineering Problem in AI-Driven Development: Teaching AI Agents When to Stop](https://dev.to/a/8k29b)
