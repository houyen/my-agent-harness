---
name: wayfinder
disable-model-invocation: true
description: "Map work that is too large for one agent session and still unclear: create DECISION tickets (GitHub issues via gh, or Markdown files when the repo has no GitHub), then resolve them one by one until the route to the goal is clear. Manually invoke BEFORE /propose. Vietnamese triggers: \"lập bản đồ cho việc quá lớn\", \"còn mù mờ\"."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "mattpocock/skills wayfinder via rheinmir/setup 1.0.0; adapted 2026-11-27 to use gh issues or Markdown files instead of ledger/frontier.py"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Wayfinder — Find the route before charging at the goal

A large idea, too big for one session, is wrapped in fog. Wayfinding finds the ROUTE; it does not implement the work. Each ticket is *a question whose answer is a decision*, not a build slice. The map is done when there are no decisions left → hand off to `/propose`.

## Principles
- **Plan, do not implement** — produce decisions, not deliverables. Wanting to jump into implementation means you have reached the edge of the map.
- **One ticket per session** (except research). **Claim it before working.**
- **Refer by NAME**, never by bare ID.
- **Fog of war** — do not draw what is not yet visible. A precise question becomes a ticket, even if blocked. If it cannot yet be stated precisely, keep it under "Unknowns."
- **Out of scope** — close out-of-scope work with one line; never graduate it.
- **HITL does not answer for humans** — when a ticket needs a human, the agent must not answer on that person's behalf.

## Four ticket types
- **research** (AFK) — consult docs/API/web for a fact; resolve it with a subagent or `web-crawl`.
- **prototype** (HITL) — a rough outline, stub, or UI for a person to react to.
- **grilling** (HITL, default) — follow the `grilling` skill: ask the frontier questions in rounds, each with a recommended answer.
- **task** (HITL/AFK) — a hands-on action required to unlock a decision (grant access, register for a service).

## Where to store the map
1. **The repository has a GitHub remote and `gh` is authenticated** → use GitHub issues:
   - Map: an issue labeled `wayfinder:map`. Ticket: an issue labeled `wayfinder:ticket` and `wayfinder:<type>`, with `Map: #<map>` and `Blocked by: #a, #b` lines in its body.
   - Frontier = open tickets whose every `Blocked by` issue is closed: run `gh issue list -l wayfinder:ticket --state open --json number,title,body` and filter the results.
   - Claim by commenting `đang làm — phiên <mô tả>`; do not claim a ticket with a claim from the last 24 hours. Follow a repository-specific claim convention if one exists.
   - If the label does not exist, ask the user before the first external action to create it with `gh label create wayfinder:map`.
2. **No GitHub** → use `docs/wayfinder/<map-name>.md`; give each ticket a `### T-NN <name>` section with `Kiểu`, `Blocked by`, `Claim`, `Trạng thái`, and `Lời giải` fields.

Map body:
```markdown
## Goal
<what reaching the map's goal looks like — 1–2 lines>
## Decisions made
- [<ticket name>](link) — <one-line gist>
## Unknowns
<in-scope unknowns that are not yet precise enough to become tickets>
## Out of scope
<work excluded from this goal>
```

## HOW
### Chart (create a map) — user brings an idea
1. Grill until the **Goal** is one clear sentence.
2. Grill broadly to expose the frontier: open decisions and the first actionable step. If there is no fog, a map is unnecessary; stop and ask the user how to proceed.
3. Create the map and pin-able tickets; connect `Blocked by` in a second pass (IDs are needed first).
4. For research tickets, use a parallel subagent and record findings on the ticket.
5. Stop. Creating the map is one session’s work.

### Work (work through a map) — user brings a map
1. Load the map body, not every ticket.
2. Choose the ticket the user named, or the first frontier ticket. Claim it first.
3. Resolve it; for HITL, ask a human.
4. Record the resolution on the ticket, close it, and add one line under "Decisions made".
5. Add newly exposed tickets, promote newly precise questions, remove out-of-scope work, and revise tickets disproved by the resolution.
6. When no decisions remain, hand off to `/propose`.

## Next step

Once the map has a clear route, use `/to-tickets` for each branch.
