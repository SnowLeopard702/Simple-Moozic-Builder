# Simple Moozic Builder — Refactoring Plan

## Purpose

This folder contains all planning documents for the refactoring of Simple Moozic Builder.
The governing spec is `../tasklist.md`. No production code is modified by these documents.

## Document Map

| Doc | Title | Purpose |
|-----|-------|---------|
| `01-current-architecture.md` | Current Architecture | As-is codebase state; context for every agent session |
| `02-target-architecture.md` | Target Architecture | To-be package/module layout and public API surface |
| `03-task-cards.md` | Task Cards | Decomposed work items with agent persona assignments |
| `04-test-plan.md` | Test Plan | Tests needed to verify post-refactor production correctness |
| `05-documentation-plan.md` | Documentation Plan | Docs needed for maintenance and expansion post-refactor |
| `06-shared-context.md` | Shared Agent Context | Living doc injected into every delegated agent session |
| `07-interface-map.md` | Interface & Dependency Map | Cross-module contracts and import boundaries |

## Reading Order

1. **Start here** (this file) for orientation
2. **01 + 02** to understand current vs target state
3. **07** for the interface contracts that must be preserved
4. **03** for the ordered task list and agent assignments
5. **04 + 05** for test and documentation deliverables
6. **06** is not read by humans — it is injected as context into agent sessions

## Constraints

- **Do not modify existing source files** during planning
- Each task card must fit within an agent's context window (~100K tokens)
- Tasks are ordered to minimize cross-task dependencies
- Every task card names the specific OpenCode agent persona responsible
