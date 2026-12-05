---
title: Enforcing C# Architecture Rules at Compile Time with a Roslyn Analyzer
published: true
description: I built ArchitectureAnalyzer to turn layered architecture rules into compile-time diagnostics.
tags: [csharp, dotnet, roslyn, architecture]
canonical_url: https://zenn.dev/loach/articles/architecture-analyzer
devto_id: 4623363
---

When a C# project adopts layered architecture or Clean Architecture, we often define rules such as:

- the Domain layer must not depend on the Application layer
- the Domain layer must not call I/O APIs such as `Console` or `File` directly
- interop entry points must stay inside a specific boundary

The problem is that rules written only in README files, ADRs, or design documents are still easy to violate.

A review can miss a dependency. A temporary shortcut can become permanent. Over time, the implementation slowly drifts away from the architecture described in the documentation.

To make these rules executable, I built **ArchitectureAnalyzer**, a Roslyn Analyzer that validates architecture rules during normal C# compilation.

GitHub: https://github.com/mao2009/ArchitectureAnalyzer

Project site: https://mao2009.github.io/ArchitectureAnalyzer/

## Define the architecture as data

ArchitectureAnalyzer keeps project-specific rules outside the analyzer itself. They live in an `architecture.contract.json` file.

For example:

```json
{
  "layers": [
    {
      "name": "Domain",
      "namespaceRoots": ["MyApp.Domain"]
    },
    {
      "name": "Application",
      "namespaceRoots": ["MyApp.Application"]
    }
  ],
  "forbiddenDependencies": [
    {
      "from": "Domain",
      "to": "Application",
      "reason": "Domain must not depend on the outer Application layer."
    }
  ]
}
```

With this contract, any type below `MyApp.Domain` is classified as Domain and any type below `MyApp.Application` as Application.

If Domain references Application, the build fails with a Roslyn diagnostic such as:

```text
error AARC002: 'MyApp.Domain.Order' (Domain) must not depend on
'MyApp.Application.OrderService' (Application):
Domain must not depend on the outer Application layer.
```

This means the compiler catches the violation before a human reviewer has to.

## Forbidden APIs

Architecture rules are not limited to layer-to-layer dependencies.

You can also block specific APIs from a layer. For example, to keep console I/O out of Domain:

```json
{
  "forbiddenApis": [
    {
      "layer": "Domain",
      "type": "System.Console",
      "reason": "Console I/O must be abstracted behind an Infrastructure adapter."
    }
  ]
}
```

Then code like this can be rejected at compile time:

```csharp
namespace MyApp.Domain;

public class Order
{
    public void Print()
    {
        Console.WriteLine("Order");
    }
}
```

## Why JSON instead of hard-coded rules?

Different projects use different architectures. Hard-coding `Domain`, `Application`, and `Infrastructure` into the analyzer would make it project-specific.

Instead, ArchitectureAnalyzer follows a simple split:

> The analyzer implements the mechanism. The project defines the policy.

That also means architecture rules can be reviewed and versioned in Git like source code.

## Attribute-based layer declarations

Version 0.1.0 also supports explicit layer markers using attributes.

A contract can map attributes to layers:

```json
{
  "layerDeclaration": {
    "required": true,
    "markerAttributes": [
      {
        "attributeFqn": "MyApp.Architecture.DomainAttribute",
        "layer": "Domain"
      },
      {
        "attributeFqn": "MyApp.Architecture.ApplicationAttribute",
        "layer": "Application"
      }
    ],
    "validateNamespaceConsistency": true,
    "markerNamespace": "MyApp.Architecture"
  }
}
```

Then a type can declare its architectural role directly:

```csharp
using MyApp.Architecture;

namespace MyApp.Domain;

[Domain]
public class Order
{
}
```

When namespace and attribute declarations disagree, the analyzer can report the mismatch.

This is useful when you want architecture to be visible both from project structure and directly in code.

## Why a Roslyn Analyzer?

The same validation could be implemented as a custom CLI or CI script, but a Roslyn Analyzer has an important advantage: it becomes part of the normal development loop.

You get diagnostics in the IDE, during `dotnet build`, and in CI without teaching developers a separate command.

Install the package and provide the contract as an additional file:

```xml
<ItemGroup>
  <PackageReference Include="loach.ArchitectureAnalyzer"
                    Version="0.1.0"
                    PrivateAssets="all" />
  <AdditionalFiles Include="architecture.contract.json" />
</ItemGroup>
```

Then the normal build is enough:

```bash
dotnet build
```

The same command naturally becomes a CI architecture gate.

## What it does not do

ArchitectureAnalyzer does not decide whether your architecture is good.

It only answers a narrower question:

> Does the implementation still obey the architecture rules this project explicitly defined?

Reflection, `dynamic`, generated code that is excluded from analysis, and some indirect access patterns are outside the guarantees of a normal static analyzer.

That limitation is intentional. The tool is designed to prevent architecture drift, not to replace architectural design.

## Closing thoughts

Architecture documentation is valuable, but documentation alone cannot stop code from drifting away from it.

By moving the rules into a machine-readable contract and validating them during compilation, architecture becomes something the build can enforce rather than something reviewers merely have to remember.

ArchitectureAnalyzer is open source, and the project is available here:

https://github.com/mao2009/ArchitectureAnalyzer

## Related articles

- [Implementing 'You Can't' for AI Coding Agents](https://dev.to/a/53pda)
- [PureSharp: Bringing Functional Safety to C# with Roslyn Analyzers](https://dev.to/a/5n13a)
- [Refactoring in the AI Era: Does Clean Code Still Matter When AI Maintains It?](https://dev.to/a/4ap8b)
