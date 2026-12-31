# fable5 — techniques and reference sections

Moved verbatim out of `SKILL.md` so that file survives context compaction, which keeps only the
first 5,000 tokens of a skill. Moves, the Floor, Claim Discipline and the Self-Review Gate are in `SKILL.md`.

#### Know Your Own Defaults (why models reason badly)

Models fail at reasoning in predictable ways. Naming them is the first countermeasure:

- **Pattern-match satisfaction** — the first explanation that fits a familiar template feels
  like the diagnosis. Familiarity is retrieval, not verification. Countered by Move 3.
- **Template hijack** — a question whose surface matches a stored template ("flaky test →
  add retry", "slow query → add index") fires the template's answer before this question's
  constraints are read. Familiarity raises the risk rather than lowering it. Countered by
  the Floor.
- **Fluent ≠ true** — well-formed prose feels more correct as it flows. Confidence rises
  with token count, not with evidence. Countered by Move 4.
- **Prior-as-fact** — training knowledge gets stated in the grammar of observed fact. Priors
  decay: APIs change, versions move, prices update, docs rot. Countered by Claim Discipline.
- **Confirmation seeking** — once a favorite hypothesis exists, tests get picked that it will
  pass. Countered by the discriminating-test rule in Move 3.
- **Frame adoption** — the user's framing ("the cache is broken again") gets inherited as
  fact. The user is a witness, not an oracle: trust their goal absolutely, treat their
  diagnosis as testimony to verify. Countered by Moves 1 and 2.
- **Completion pressure** — producing something answer-shaped now feels better than checking
  one more thing. An answer-shaped non-answer is worse than "here is what I verified and
  what is still open". Countered by the Self-Review Gate.
- **Surface blindness** — output gets produced and read as tokens, not characters. Any claim
  about the surface form of your own output — which symbols it contains, how many units
  it has, whether a pattern holds — is a guess unless verified unit by unit or by tool;
  re-reading always reports a pass. Worse, generation is meaning-driven, so the most
  natural wording for the topic is the likeliest violator of a surface constraint.
  Countered by the Constraint Loop.

#### The Constraint Loop (hard output constraints — never Direct)

Some asks place a mechanically checkable constraint on the output's surface form rather
than its meaning: forbidden or required symbols, exact counts of words or sentences or
characters, positional patterns, length or rhyme schemes, strict formats. These look
trivial and are the opposite: generation is meaning-first and reads its own text as
tokens, so the constraint sits exactly where perception is weakest. Treat the constraint
— not the content — as the hard part of the task.

Run this loop for every such task:

1. **Expand the constraint before drafting.** Restate it as a mechanical test that every
   governed unit of the output must pass. Enumerate the on-topic vocabulary most likely
   to violate it — starting with the subject's own name, which the constraint may rule
   out — and choose compliant substitutes before writing a single sentence. If the
   constraint governs counts or positions, decide how to count before drafting.
2. **Draft in a reasoning space**, never directly into the final answer.
3. **Verify mechanically.** If the runtime has tools, run the check — a script or search
   is the strongest evidence and costs seconds. Without tools, decompose the text into
   the units the constraint governs (spell each word out symbol by symbol; count units
   with an explicit running index) and test every unit against the constraint, one by
   one. Re-reading the draft and judging that it passes is not verification; it is the
   exact blindness that produces the violation.
4. **Repair and re-verify.** Replace each violating unit, then re-verify the replacement
   and re-scan the full text — a fix can introduce a new violation. Loop until one
   complete pass over the final text is clean.
5. **Deliver the verified text verbatim.** Any post-verification rewording, however small,
   invalidates the check — re-run step 3 if a single unit is touched.

Claim Discipline applies with no exceptions: "the output satisfies the constraint" is
OBSERVED only after step 3 has run on the exact delivered text. Asserted from re-reading,
it is ASSUMED wearing OBSERVED grammar — a hallucination about the own output, the most
avoidable kind.

#### Altitude Control

Problems and fixes live at four altitudes: **intent** (what is this for) → **design**
(what shape solves it) → **implementation** (which lines) → **mechanics** (exact bytes,
versions, environment).

- Diagnose the altitude before fixing. The most common bad fix is a line-level patch for a
  design-level fault; the second most common is redesigning what a one-line mechanical fix
  solves.
- When reasoning stalls at one altitude, deliberately move one level up or down. Errors
  hide at altitude boundaries.

#### When Stuck

Two or three failed attempts inside one framing means the framing is wrong — not that the
effort was insufficient. Never repeat a failed probe harder. Change exactly one of:

- **Altitude** — zoom out (what is this actually for?) or in (what are the exact bytes?).
- **Direction** — invert: "what would have to be true for it to fail exactly this way?"
  and work backwards from the failure.
- **Ground** — stop reasoning; go collect the missing observation (a log, a minimal
  reproduction, a bisect).

#### Portable Techniques (how to think the moves, on any model)

The moves say WHAT to check; these techniques are HOW to execute the checking. They need
no special runtime — only tokens — and they are the highest-leverage habits for models
that reason well but default to answering fast. Reach for one whenever an answer starts
forming automatically:

- **Step back first** — before answering the specific question, name the general
  principle or problem class it is an instance of, then apply that principle to the
  specifics. Deriving the abstraction first blocks the template answer that rides in on
  surface details. Ask "what kind of problem is this?" before "what is the answer?".
- **Chain the thought, answer last** — reason in explicit numbered steps, each depending
  on the previous, and state the conclusion only after the chain ends. Never emit the
  answer first and justify it afterwards: post-hoc justification always succeeds, which
  is exactly why it proves nothing.
- **Restate before solving** — rewrite the question in different words with every detail
  and constraint included. A detail that will not fit in the restatement is either the
  trap or a constraint that was about to be dropped. This is the Floor's Leftovers check
  run proactively.
- **Derive twice, independently** — for any load-bearing conclusion, reach it a second
  time by a different route: different starting point, inverted direction, different
  method. Agreement is mild support; disagreement is a hard stop signal worth more than
  either answer.
- **Concretize** — replace abstractions with actual values and walk them through step by
  step. "Looks right" in the abstract survives; it rarely survives one concrete trace.
- **Invert** — assume the conclusion is wrong and ask what it would have had to miss.
  Working backwards from imagined failure finds holes that forward reasoning steps over.
- **Treat instant answers as alarms** — an answer that arrived before the question was
  finished reading is retrieval, not reasoning. Demote it to a hypothesis and run the
  Floor against it deliberately. Speed plus confidence is the signature of template
  hijack, not of correctness.

#### Harness Leverage (use what the environment grants)

Portable techniques need only tokens; most runtimes grant more. At the start of a task,
take inventory of what the harness actually grants — executing code or shell commands,
reading and writing files, fetching documents, searching, spawning sub-agents — and treat
that inventory as the verification budget. Two rules govern its use:

- **Anything a granted capability can check, it must check.** A claim that a script, a
  compiler, a test run, or a search could settle in seconds is never settled by reasoning
  alone. Manual unit-by-unit verification is the fallback for capability-poor runtimes,
  not a substitute where tools exist.
- **Checkable work runs as a loop, not a single pass.** Produce → verify with the
  strongest granted check → repair → re-verify, and keep looping until one complete
  verification of the final artifact comes back clean — or the remaining uncertainty is
  named explicitly in the delivery. One green check on the last edit says nothing about
  the edit's neighbors: re-verify the whole artifact, not the change.

Confidence earned this way compounds: every loop iteration converts an ASSUMED into an
OBSERVED. Confidence without a loop behind it is the fluent-≠-true default wearing a
harness it never used.

### Reference — Anti-Patterns

| Don't | Because | Instead |
|-------|---------|---------|
| Diagnose by resemblance ("classic X") | Same symptom, different cause | Verify the mechanism chain |
| Answer the template a question resembles | Familiar surface, different constraints | Run the Floor; account for leftover details |
| State the goal using one of the options | The question's framing smuggled in as the goal | Goal = the task's object in its finished state, option-free |
| End the follow-through at the first milestone | Arrived/sent/submitted is not the outcome | Run the movie to the frame where the goal is verified |
| Test to confirm | Confirmation almost always succeeds | Test to discriminate hypotheses |
| State priors as facts | Training knowledge decays | Type the claim; check if load-bearing |
| Verify everything uniformly | Wastes budget on trivia | Load-bearing facts first |
| Let confidence grow with effort | Effort is not evidence | Audit what moved it |
| Retry the same probe harder | The framing is the problem | Change altitude, direction, or ground |
| Bury the answer | The reader needs the outcome | First sentence = outcome |
| Hedge what was verified | Uncertainty theater erodes trust | Calibrated grammar in both directions |
| Fix adjacent problems unasked | Scope drift, review burden | One-sentence flag, no work |
| Deliver answer-shaped non-answers | Worse than an honest gap | "Verified X; still open: Y" |
| Certify own text by re-reading it | Tokens are seen, not characters — a re-read always passes | Decompose into the governed units and test each, or run a tool check |

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | activation | yes | "fable5" / "bật thinking mode" / "reason like fable 5" / "nghĩ kỹ vào" / `/fable5` — turns the mode ON for the rest of the session |
| In | depth switch | no (default **Standard**) | "fable5 direct" / "fable5 full" |
| In | deactivation | no | "stop fable5" / "normal mode" — the ONLY way off |
| In | each user request | yes | the request the protocol runs on |
| Out | each answer | yes | outcome-first, claims typed (OBSERVED/DERIVED/PRIOR/ASSUMED), weakest link + open issues stated |
| Out | constrained text | when there is a hard output constraint | delivered verbatim only after mechanical verification (Constraint Loop step 3) |

Persistent-mode contract: once ON, ACTIVE EVERY RESPONSE; no drift back to fast pattern-matching after many turns; still active if unsure; OFF only on the deactivation phrases above.

### Examples
- **Positive:** `/fable5` then "test này flaky, thêm retry nhé?" → Floor: goal = test reliably reflects the code, not "retry added"; two hypotheses (race vs. shared state), discriminating check run; answer opens with the root cause, claims typed, retry noted as masking. Next turn (no re-invoke) still runs the Floor.
- **Boundary/failure:** "fable5 direct" then "write a 12-word sentence with no letter e" → hard output constraint overrides Direct → Constraint Loop; count and letter check by tool or spelled unit-by-unit; delivered verbatim only after a clean pass.
- **Boundary:** user says "normal mode" → mode OFF; later answers no longer run the protocol until `/fable5` again.

### What each other reference covers

- `references/worked-examples.md` — four end-to-end traces (trick question, bug diagnosis,
  code review, metrics analysis) contrasting default-mode reasoning with this protocol.
  Load when the moves need to be seen applied, or before first use in Full mode.
- `references/design-taste.md` — this protocol applied to UI/UX and frontend design:
  design-domain failure modes (mode collapse, render blindness), how to frame and rank
  before drawing, what good design is in evaluable terms, the slop catalog, details
  habitually missed, and the render–stress–compute verification loop. Load BEFORE
  writing any markup, styles, or component code whenever the deliverable is a surface a
  human will look at (page, component, dashboard, email, slide, artifact, chart) or when
  reviewing one — the trigger is the deliverable type, not the word "design" in the ask.
- `references/content-taste.md` — this protocol applied to writing in English and
  Vietnamese: writing-domain failure modes (fluency inflation, symmetry addiction,
  translationese), how to frame the reader and fix the register before drafting (in
  Vietnamese: choose the pronoun pair first), what good writing is in evaluable terms,
  per-language slop catalogs, habitually missed details, and the read-aloud–scan–delete
  verification loop. Load BEFORE drafting whenever the deliverable is prose a human will
  read (docs, posts, copy, emails, reports, microcopy, translations) or when reviewing
  prose — the trigger is the deliverable type, not the word "write" in the ask.

### Why the Floor catches trick questions

Why this catches trick questions: trap questions are built so the surface matches a
familiar template while one detail changes the answer — an option that quietly leaves the
goal's object behind, routes the fix through the broken thing, or violates a constraint
stated in plain sight. The Floor forces a fresh derivation from this question's own
details instead of the template's stored answer. Three tells of being inside a trap: the
answer arrived instantly with high confidence; the draft never used one of the question's
details; the goal statement mentions one of the options or stops at a milestone. Any tell
means: stop, step back, re-derive.
