---
title: "Topgrade: One Command to Update Your Linux Tools"
published: true
tags: ["linux", "rust", "opensource", "productivity"]
description: "Simplify everyday Linux maintenance by coordinating updates across existing package managers with Topgrade."
devto_id: 5273792
---

## Package managers are useful. Remembering every update command is not.

A Linux desktop or development machine often uses more than one package manager.

You might have system packages managed by APT or DNF, desktop applications installed through Flatpak, a Rust toolchain managed by rustup, and Python command-line tools installed with pipx.

Each tool has its own purpose, but keeping them updated means remembering several commands.

For example:

| Tool | Example update command |
|---|---|
| APT | `sudo apt update && sudo apt upgrade` |
| DNF | `sudo dnf upgrade` |
| Flatpak | `flatpak update` |
| Rustup | `rustup update` |
| pipx | `pipx upgrade-all` |

These are examples for different environments, not a script to execute on every machine.

This is where [Topgrade](https://github.com/topgrade-rs/topgrade) becomes useful.

## What is Topgrade?

Topgrade is an open-source, Rust-based command-line tool that detects supported tools and invokes their update mechanisms.

It does not replace your package managers. It coordinates them.

The part I like most is the simplicity:

```bash
topgrade
```

One command becomes the usual entry point for routine updates.

Topgrade supports Linux, macOS, Windows, and other environments, but the available update steps depend on the platform, installed tools, configuration, and version.

## Installation

Prebuilt binaries are available from [GitHub Releases](https://github.com/topgrade-rs/topgrade/releases).

If you already have a compatible Rust toolchain, you can install it using Cargo:

```bash
cargo install topgrade --locked
```

Homebrew is another option:

```bash
brew install topgrade
```

Choose the installation method appropriate for your system. The [official README](https://github.com/topgrade-rs/topgrade#installation) lists distribution-specific options.

## Start with a dry run

Before performing updates, you can inspect the planned actions:

```bash
topgrade --dry-run
```

Dry-run mode is useful for reviewing planned updates, but it should not be treated as an isolated sandbox: detection and configuration-related operations may still take place.

When ready, run Topgrade as your normal user:

```bash
topgrade
```

It uses privilege elevation where required.

## Keep control over what gets updated

You can edit its configuration using:

```bash
topgrade --edit-config
```

On Linux, the default configuration is normally under `~/.config/topgrade.toml`, or the configured XDG configuration directory.

For example, if operating system updates are managed separately, you can exclude the system step in the existing configuration:

```toml
[misc]
disable = ["system"]
```

For a single run:

```bash
topgrade --disable system
```

To see why steps were skipped:

```bash
topgrade --show-skipped
```

See the [official configuration example](https://github.com/topgrade-rs/topgrade/blob/main/config.example.toml) for more options.

## Convenience does not eliminate update risks

Updating development tools can affect compatibility and reproducibility. Projects with pinned toolchains should keep their pinning policies.

Review failures and skipped steps, and follow appropriate backup and maintenance procedures for important systems. A convenient update command is not a substitute for production change management.

Topgrade also cannot guarantee that every installed application has an available update or a supported update mechanism.

## Conclusion

Topgrade solves a simple but recurring problem: the more package managers you use, the more update commands you need to remember.

It lets you keep the existing tools while making routine maintenance easier.

```bash
topgrade
```

That simplicity is what makes it useful.

The command examples are based on the official documentation and source, not an exhaustive cross-platform execution test.

## Related reading

- [Setting Up Japanese Input on Fedora KDE with Fcitx5 and Mozc](https://dev.to/a/hl13a)

## References

- [Topgrade](https://github.com/topgrade-rs/topgrade)
- [Configuration example](https://github.com/topgrade-rs/topgrade/blob/main/config.example.toml)
