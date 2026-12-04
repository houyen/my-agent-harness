---
name: teach-me
description: "Explain ONE thing (file, function, feature, mechanism, concept, error, or system) using a fixed SEVEN-STEP structure—name → origin → purpose → mechanism (with system diagram and code) → trade-offs → limits → place in the wider system—adapted to the audience (engineer, manager, designer, PM, student, parent, five-year-old). Prove the mechanism with real runtime behavior: run concrete input, instrument or breakpoint, observe actual state, then remove the instrumentation. Trigger on \"teach me\", \"giải thích\", \"dạy tôi\", \"how does this work\", \"cái này chạy thế nào\", \"diagram it\", \"ELI5\", \"explain like I'm…\", \"giải thích như cho trẻ 5 tuổi\", \"explain this simply\", or requests to explain something to a manager/designer/parent. Distinct from surveying a whole project: teach-me covers one thing deeply, with diagrams and runtime evidence, and does not write a wiki. Also recognize \"sơ đồ hoá\", \"nói dễ hiểu\", \"giải thích cho sếp/manager/designer/bố mẹ/vợ tôi…\", \"làm sao nói với sếp cái này\"."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0-personal"
  origin: "rheinmir/setup teach-me, adapted 2026-11-27; removed wiki/eval/docs-site-macos/diagram"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: teach-me

## WHAT

### Purpose and context
- **Purpose:** explain ONE thing using a fixed seven-step structure adapted to the audience; prove the "How it works" section with real runtime behavior, then remove all instrumentation.
- **Trigger (when to use):**
  - The user wants to understand ONE specific thing in depth: a file, function, feature, subsystem, concept, or error message — for example, "how does this work?" or "explain this to me."
  - The user wants to explain that thing to ONE specific audience — for example, "ELI5," "how do I explain this to my manager?", "explain it to a designer," or "help my parents understand."
- **Non-goals:** do not use this to understand an unfamiliar codebase as a whole (use a codebase survey such as the Explore subagent). teach-me is narrow and deep; it does not write documentation.

### Mental model
`audience → scope + sources → runtime observation (input → state at a specific line) → Audience · TL;DR + analogy → 7 sections → So what (audience-calibrated depth) → remove instrumentation`.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | thing to explain | yes | if unclear, ask one question and suggest an interpretation |
| In | audience | no | defaults to an engineer; "ELI5" with no other audience means a five-year-old |
| Out | answer following the output frame | yes | every section, in the required order |
| Out | diagram | yes | inline Mermaid by default; HTML explainer only with user approval |
| Out | user code free of instrumentation | when instrumentation was added | confirm with `git diff` |

### Rules and capabilities
- RULE-01 (MUST): **Include every section in order; do not collapse sections** — Audience → TL;DR → seven sections → So what. If a section is missing, even because it seems "obvious" or "not applicable," explain why instead of silently omitting it.
- RULE-02 (MUST): **The audience changes the explanation, not the facts** — simplify heavily for a nontechnical reader if needed (80% of the core idea understood is better than 100% precision that loses the reader), but never state something false; mark substantial simplifications as "(simplified)." A one-sentence evidence summary for a nontechnical reader must not claim more than was observed (one case means "one case," not "always"). Recount numbers such as edits, lines, or files from git/on-disk; do not estimate them.
- RULE-03 (MUST): **Never talk down to the audience** — an explanation for a five-year-old should be engaging, not "dumbed down"; a manager should feel empowered to decide, not presumed ignorant.
- RULE-04 (MUST): **No code for a nontechnical audience, including backticks** — no code blocks or inline code for file/directory names (the eli5 evaluation showed that even a skilled answer can fail by using backticks around a directory name for a manager).
- RULE-05 (MUST): **Prove with runtime behavior; do not guess:** prioritize actually driving the code in "How it works." Explain statically only when it cannot run (missing environment or production-only dependency), and **say clearly** "this is a static explanation, not verified by running it." Record unobserved runtime-dependent claims in `[[150726-unknown-ledger]]`; do not assert them.
- RULE-06 (MUST): **Temporary instrumentation → REMOVE IT:** remove every `print`/`breakpoint`/`debugger`/`console.log` added for observation; confirm with `git diff` before finishing.
- RULE-07 (MUST): **Scope is ONE thing:** teach-me does not analyze a whole project (use a codebase survey) or write documentation.
- RULE-08 (MUST): **Do not create a new debugger** — use tools already available (pdb/debugpy · node --inspect · print/log · /run · /verify).
- RULE-09 (MUST): **Keep trade-offs and limits distinct** — a trade-off is an intentional design exchange; a limit is a boundary the thing cannot cross, often revealed in real use.
- Capabilities: read code/documentation; run local code with existing debuggers/logging; add temporary instrumentation and remove it before finishing; do not write to a wiki.

### Failure boundaries
- Cannot run (missing environment or production access required) → give a static explanation and **say clearly** it was not verified by running; mark unobserved claims as unchecked.
- Ambiguous scope → **clarify** with one question.
- Request is to understand an entire project → **cancelled**; switch to a codebase survey.
- Instrumentation remains in `git diff` → **not done**.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | judgment | question | Identify the audience | one audience + what they care about | not stated → engineer |
| W02 | judgment | thing to explain | Define scope + read the right sources | purpose understood | unclear → ask |
| W03 | effect | code/small case | Drive runtime with concrete input + temporary instrumentation | at least one runtime observation | cannot run → B01 |
| W04 | judgment | observation + audience | Produce output using the frame and audience-depth table | every section included | — |
| W05 | deterministic | instrumented code | Remove instrumentation; run `git diff` | clean diff | instrumentation remains → remove it |

Detailed steps (authoritative procedure for W01–W05):

1. **Identify the AUDIENCE** — read the request and choose a group from the "Audience" table below. If none is stated, default to **the asker = engineer** (teach-me is a developer skill); "ELI5" or "explain it to a five-year-old" with no other audience means **a five-year-old**. Done when you have one group and know what they care about.
2. **Define scope and read sources** — use the specific thing named by the user; if unclear, ask one question and suggest an interpretation from context. Read the right source: for *code*, read the code and understand its purpose before syntax; for a *concept*, identify its core parts; for an *error message*, find the root cause instead of paraphrasing the surface text; for *documentation*, extract what matters to this audience.
3. **DRIVE runtime** (when possible) — run concrete input, add temporary instrumentation or a breakpoint, and observe real state. If instrumentation touches user code, work on a copy or remove it in step 5. Done when you have at least one concrete runtime observation (input → state at a specific line). If it cannot run, label the explanation "static" (see Rules).
4. **Produce output using the "Output frame"** — Audience line → TL;DR + analogy → seven sections IN ORDER → So what; set each section's depth using the "Audience-specific depth" table. Done when every section is present and none is blank or folded into another.
5. **REMOVE ALL instrumentation** — remove every temporary `print`/`breakpoint`/`debugger`; use `git diff` to confirm the user's code is clean. Done when no temporary instrumentation remains in the diff.

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | recovery | code cannot run (missing environment or production-only) | explain statically and state "this is a static explanation, not verified by running it" | unobserved claims → mark unchecked | W04 |
| B02 | user_optional | user wants to keep/share a polished visual | Artifact explainer (skills `artifact-design` + `artifact-diagramming`) | no approval → inline Mermaid | W05 |
| B03 | conditional_required | audience is nontechnical | no code blocks or backticks; condense evidence to one sentence | — | W05 |

### Validation and stopping
Checkable: all sections appear in order, no code/backticks for a nontechnical audience, and `git diff` contains no instrumentation. Human review: the analogy fits the audience and the tone is respectful. After changing this skill, rerun the A/B evaluation (see Reference — Eval).

### Examples
- **Positive:** the user asks, "giải thích `wiki-sync.py --check` cho tôi" ("explain `wiki-sync.py --check` to me") → engineer; run it in the real repo, print the exit code and file list → observe "exit 3, 2 pages flagged for drift" → TL;DR + seven sections with flowchart and sequence → remove `print` and confirm a clean `git diff`.
- **Boundary/failure:** the user asks, "nói với sếp vì sao trang báo cáo chậm" ("tell my manager why the report page is slow") but only production logs are available and local execution is impossible → give a clearly labeled static explanation, no code blocks/backticks, about 700 Vietnamese words, and end with a recommendation; do not claim "always" after observing one case.

### Reference — You MAY use tools to PROVE it, not only read
"How it runs" must be **proved with real runtime behavior**, not inferred from static reading. Tools in a Claude Code environment:
- **Python:** `python3 -m pdb <file>`, a temporary `breakpoint()`, or `debugpy`. Lower effort: add `print(...)`/`logging` at the point of interest and run it.
- **Node/JS:** `node --inspect`, `console.trace()`, a temporary `debugger;`, or `console.log` at the point of interest.
- **Concepts/tools (git, HTTP, SQL…):** create the smallest case in a temporary directory and run it (for example, initialize git, edit the same line on two branches, merge, and observe a real conflict).
- **Any environment:** built-in `/run` (run the real app) and `/verify` (drive a flow and observe behavior). Use **concrete input** and observe **real state at a specific line**.

"This function probably returns X" is a guess. "I ran input Y, set a breakpoint at line Z, and observed state W" is **evidence**. Always prefer evidence for EVERY audience. The audience changes how evidence is PRESENTED, not whether evidence is REQUIRED.

### Reference — Audience — what they care about, analogies they know, and tone

| Group | What they care about | Analogy source | Tone |
|---|---|---|---|
| **Engineer** (default) | runtime, architecture, trade-offs, maintenance | something familiar: "like a hash map, but…", known patterns | precise and concise; use correct terminology (omitting it can feel patronizing) |
| Colleague in another discipline | effect on their work and what they need to coordinate | shared work and team process | practical: "what changes for you" |
| **Manager** | impact, risk, timing, cost, team capacity | business results, staffing, budget | lead with impact, quantify when possible, end with the decision needed |
| Director | strategy, ROI, competitive advantage | big picture and resource allocation | concise and high-level |
| Product Manager | user value, priority, scope | user stories; what to do or omit | focus on features and users |
| Designer | experience, interaction flow, accessibility | screens and visible user actions | describe what users see and click |
| Student / graduate student | theory + application; for graduate students: nuance, edge cases, deeper effects | coursework and prior knowledge | academic; briefly contextualize terms |
| Secondary-school student (≈12–17) | clear cause and effect, step by step | phones, social media, games, school | somewhat informal; do not force slang |
| Child ≈10 years / grade 5 | basic cause and effect | school, sports, group assignments, video games | like a well-liked teacher |
| **Five-year-old** (for "ELI5") | one memorable idea | toys, animals, candy, playgrounds, picture books | cheerful and enthusiastic; very short sentences |
| Parents / older adults | understanding without condescension | technology they use and household tasks | respectful, clear, patient |
| Spouse/partner, friends | a story that is easy to follow | everyday life, shared experiences, popular culture | warm and conversational; humor is welcome |

### Reference — Output frame (fixed — REQUIRED ORDER, no section omitted)

```
Audience: <group> — <what they care about>
TL;DR: <ONE sentence saying what it is> + <ONE analogy to something the audience knows>
    ↓
1. Name → 2. Origin → 3. Purpose → 4. How it works
→ 5. Trade-offs → 6. Limits → 7. Place in the wider system
    ↓
So what: <what this means for THIS audience — a decision, action, or point to remember>
```

The seven sections form one story: its name → where it came from → why it exists → how it runs → what was traded to get it → what it CANNOT do → where it fits in the larger picture. TL;DR + analogy opens the explanation (the audience immediately knows the subject); So what closes it (the audience knows what to take away). Purpose always comes before mechanism — syntax is not useful before the reader knows why the thing exists.

Keep the seven section titles the same for every audience so the user can check the frame. For a nontechnical audience, add an everyday subtitle, for example, "5. Trade-offs — what you gain and give up."

#### 1. Name
Give the exact name used in code/docs, common synonyms, and clarify here if the name is misleading or misrepresents the thing.

#### 2. Origin
Explain where it came from: which commit/PR/decision introduced it, whether it borrowed an existing idea (library/paper/pattern) or was invented here, and what first created the need. Cite real evidence (git log, file origin, ADR) when available; do not speculate.

#### 3. Purpose
What problem does it solve, and **what happens without it** — what becomes harder, breaks, or must be done manually? Answer: "Who feels the pain first if we remove this?"

#### 4. How it works (+ system and code diagrams)
Show how it RUNS at two levels:
- **SYSTEM level** — major components, who calls whom, where data goes, and process/service/OS boundaries. Diagram: boxes and flow arrows.
- **CODE level** — the concrete execution path: which function calls which, where state changes, and which branch ran for the tested input. Diagram: call flow / sequence.

**MUST be proved with real runtime behavior** — anchor the explanation to a concrete observation (line Z, state W), not generic documentation-style prose.

#### 5. Trade-offs
What was exchanged to get this — what was lost by choosing this path (for example, performance for simplicity or flexibility for type safety)? If another option was considered and rejected, explain why.

#### 6. Limits
What can it NOT do, or where does it perform poorly — scale ceiling, uncovered edge cases, or failure conditions? Unlike a trade-off (an intentional design choice), a limit is "where it stops, whether we want it to or not."

#### 7. Place in the wider system (+ flow summary diagram)
Show where it connects in the larger picture — who calls it (upstream), what it calls or affects (downstream), and which layer it belongs to. End with ONE end-to-end flow diagram: input → stages → output.

### Reference — Audience-specific depth (include all seven sections; adjust depth only)

| Audience | Section 4: How it works | Sections 5–6 use | Diagram | Code / terminology | Length |
|---|---|---|---|---|---|
| Engineer, colleague, graduate student | both levels; cite line + observed state | performance, maintenance, edge cases | flowchart + sequence | cite real code; use correct terms | detailed but focused |
| Manager, Director, PM | system level only; state runtime evidence in one sentence ("ran it: X → Y") | cost, risk, timing, team effort | ONE box-and-arrow diagram | NO code blocks or backticks — spell file names as plain text | brief — about 2 minutes (≈500 English words), end with a recommendation |
| Designer | visible user flow | experience, accessibility | screen flow | no code; UI terms are fine | moderate |
| Student, school student | cause and effect step by step; simplified code level | "choose A and give up B" through examples | one simple diagram | define each term at first use | moderate |
| Children, parents, partners, friends | tell a story with an analogy | everyday "what you gain and give up" | optional, very simple | NO jargon or raw logs; explain any unavoidable term immediately | brief; shorter for children |

#### Language calibration
- **Simple audience** (children, nontechnical readers, family): zero jargon; one idea per sentence; prefer concrete over abstract ("a server is like a waiter" over "a server handles client-server communication"); address the reader directly.
- **Technical audience** (engineers, graduate students): use correct terminology; spend words on what is *noteworthy* — trade-offs, edge cases, design decisions; compare with what they know; stay concise and respectful of their expertise.
- **Business audience** (manager, director, PM): lead with impact and outcomes; quantify when possible; omit implementation details unless asked; frame the result as a decision ("so we should…").

### Reference — Examples — one thing, three audiences (opening + So what only)
Thing to explain: **database index**.
- **Five-year-old** — TL;DR: "An index is like the table of contents in a huge book. It helps a computer find the right page quickly instead of checking every page." · So what: "Because of the index, your game can open faster!"
- **Manager** — TL;DR: "An index is a structure that finds data quickly, like a book's table of contents; in exchange, each write is a little slower and uses more storage." · So what: "The report page is slow because the orders table lacks an index; adding one takes about half a day, with low risk, so I recommend doing it this sprint."
- **Engineer** — TL;DR: "A B-tree index changes a lookup from an O(n) full-table scan to O(log n), like an ordered hash map, but each INSERT/UPDATE must also update the tree." · So what: "Check `EXPLAIN` for the slow query: if the filter column uses `Seq Scan`, consider an index, but measure write amplification first."

### Reference — Diagrams — two paths
- **Default: inline Mermaid** — a ```mermaid``` block (flowchart for structure, sequenceDiagram for behavior over time). Fast and readable as text.
- **Opt-in: web explainer** — if the user wants to KEEP/share it or needs a polished visual, publish an Artifact using `artifact-design` and `artifact-diagramming`. Default remains inline Mermaid in chat.


## Origin
- Distilled from the user's 2026-07-16 request (teach-me: two levels + a triad + summary, a diagram for each section; the skill can use breakpoints/debuggers). Grounded runtime behavior follows the built-in `/verify` philosophy.
- **Updated 2026-08-01 (Rhein feedback via `/fdk`):** changed the "four-part" frame to a **fixed seven-step** structure — Name → Origin → Purpose → How it works → Trade-offs → Limits → Place in the system. Runtime-driven content and two diagrams moved into step 4; the flow summary moved into step 7.
- **Updated 2026-09-11 (merged from [dreambigou/eli5](https://github.com/dreambigou/eli5) @ `a766623`, MIT):** added audience identification (a table of 12 age, education, role, and relationship groups, consolidated from eli5's four tables); the opening/closing frame **TL;DR + analogy → … → So what** (from "what → analogy → details → so what"); a seven-section audience-depth table; language calibration for three groups; one-subject/three-audiences examples; the rules "do not talk down / simplify without making claims false / no backticks for nontechnical readers"; and an A/B evaluation loop (eli5 `run-evals.py --a/--b` → reuse `wikieval.py` + goldens instead of copying the runner). Unlike eli5, the default audience is an engineer (not a five-year-old), the seven steps remain fixed, and runtime evidence is mandatory for every audience.
  - First A/B run (3 cases; each version answered independently by an agent; outputs in `harness/evals/teach-me-ab-110926-{old,new}.json`): deterministic assertions improved from 8/13 to 13/13; blind judge score across 4 criteria improved from 6/12 to 9/12. The new manager case still failed because it was long (~718 Vietnamese words) and one evidence sentence overstated what was observed. A Vietnamese word-count limit and evidence-compression rule were added afterward; they have not been remeasured.
- Merged through `/propose` → `160726-teach-me-skill`, task `T-260716-01`.
- **Commit:** _(fill in via verify-before-commit)_
