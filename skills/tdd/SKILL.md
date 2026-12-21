---
name: tdd
description: "Use test-driven development: one vertical slice at a time, following red → green → refactor. Trigger when the user says 'tdd', 'write the test first', 'red-green-refactor', 'build a feature with tests', 'fix a bug with a regression test', or asks for integration tests. Do not use for one-off scripts or visual-only UI changes. Vietnamese triggers: 'viết test trước', 'làm tính năng có test', 'sửa bug kèm test hồi quy'."
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines.

## Oracles and inputs

Decide two things separately: the **oracle** (what makes the test fail) and the **method** (where the inputs come from).

- **Oracle**: an exact expected value, or a **property** that must hold for every valid input (roundtrip, idempotence, invariant, agreement with a second implementation). See [tests.md](tests.md#property-tests).
- **Method**: hand-picked examples by default. When the input space is large (parsers, serializers, money or date arithmetic, state machines), generate inputs and check a property. Use the property-testing library the project already has (fast-check, Hypothesis, proptest, jqwik); ask before adding one.

Red before green still applies to a property test. Keep each counterexample it finds as an example test.

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Agree the seams before writing tests.** Write down the seams under test and take them from the approved plan or spec when it names them; otherwise confirm them with the user. No test is written at a seam nobody agreed. You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case.

When asking, use: "What's the public interface, and which seams should we test?" Give each proposed seam a one-line note on what it catches and what it misses.

When the shape of that interface is itself in question (how deep the module is, where the seam belongs, what the interface should expose), call the Skill tool with "codebase-design" for the vocabulary. It is the shared source of the module, interface, depth, seam, adapter, leverage and locality terms, and it is a reference to consult, not a session to run.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological**: the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec. A property the spec guarantees is also independent.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactoring is not part of the loop.** It belongs to the review stage (see the `code-review` skill), not the red → green implementation cycle.

## Output language

Use the language the user requests for explanations and test names. If no language is requested, follow the conversation language; if there is no language context, use English. Keep code, identifiers, and project-defined literals in their required form.

## Next steps

After a slice is complete, use `/qc-code`, then `/verify-before-commit`.
