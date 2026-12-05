---
title: "Why I Could Not Replace Windows GUI Testing with LiberNT and Wine"
published: true
tags: [dotnet, wpf, testing, linux]
devto_id: 5194386
---

## Why I tried alternatives
Parallel AI-assisted development can turn Windows GUI test sessions into a scarce shared resource. For a .NET 10 WPF application using Codeer.Friendly, I explored LiberNT under QEMU and Wine under Linux instead of assuming that more Windows instances were the only answer.

## What happened
The following is a summary of my experiment notes, not a general compatibility matrix. Exact build numbers and reproduction logs are not included.

| Check | LiberNT | Wine 10 | Wine 11 |
|---|---|---|---|
| .NET 10 console startup | Failed | Passed | Passed |
| WPF startup | Not tested | Passed | Failed |
| Codeer.Friendly | Not tested | Communication failed | Not tested |

A native Win32 application started on LiberNT, but self-contained .NET startup failed. The notes mention error 0x8007007F and investigation of the CopyContext export in KERNEL32. Self-contained deployment does not eliminate OS API dependencies.

In a Linux setup involving WSL2, Ubuntu, Xvfb and Openbox, Wine 10 could launch the WPF application, but Friendly reported `Communication with the application failed`. With Wine 11, the notes record a startup UriFormatException. The underlying causes are not fully established; this does not establish a universal regression in Wine.

## Launching is not testing
GUI automation also needs process attachment, communication, focus, input, window control and reliable cleanup. A visible window is only the first milestone. A test environment that introduces unrelated failures can make regressions harder to diagnose.

## What I chose instead
I retained Windows for GUI validation. Ordinary development makes GUI tests opt-in, while high-risk GUI changes require targeted validation. Periodic regression and release validation remain necessary. Untested changes must never be labeled GUI-validated.

The lesson is to optimize the demand for expensive tests as well as their execution environment. I have not quantified the savings yet.

Related reading: [When to stop AI agents](https://github.com/mao2009/zenn-articles/blob/main/articles-en/ai-agents-when-to-stop.md).
