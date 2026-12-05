---
title: Preventing Accidental OpenCode Exits with Ctrl+C
published: true
description: A small OpenCode keybinding change that prevents Ctrl+C from closing the entire session.
tags: [ai, opencode, terminal, productivity]
canonical_url: https://zenn.dev/loach/articles/3134a531a303f2
devto_id: 4623729
---

OpenCode is powerful, but one default behavior kept getting in my way: pressing `Ctrl + C` could close the application itself.

If you spend a lot of time in terminals, `Ctrl + C` is muscle memory. You press it to interrupt a command, stop a long-running process, or simply because your hands move before you think.

Losing the whole OpenCode session because of that is frustrating.

The fix is simple: move the application exit action to a different keybinding.

## Change the exit keybinding

Open your OpenCode configuration file and customize the keybindings.

For example:

```json
{
  "keybinds": {
    "app_exit": "ctrl+d,<leader>q"
  }
}
```

With this configuration, `Ctrl + C` is no longer the application-exit shortcut.

You can then use `Ctrl + D` or the leader-based shortcut to exit intentionally.

## Why this small change matters

AI coding agents often stay open for long sessions with valuable context.

A keybinding that is common for interruption in terminal workflows should not unexpectedly destroy that session.

Separating "interrupt what is happening" from "close the entire application" makes the interface much harder to use incorrectly.

## Closing thoughts

This is a tiny configuration change, but it removed one of the most annoying sources of accidental session loss for me.

If you use OpenCode inside a terminal and frequently hit `Ctrl + C` out of habit, remapping `app_exit` is worth doing early.

## Related articles

- [Using Ctrl+Enter to Submit in OpenCode and Enter for New Lines](https://dev.to/a/1n13a)
