# Capture review

The builder overlooks faults in its own page. A separate agent that sees only pictures finds more of them.

## Run it

1. Capture the first screen, each lower screen and a phone view. Open every file yourself first: a blank, half-loaded or already scrolled capture wastes the review.
2. Start one agent with a fresh context, not a fork. Give it the prompt below, the absolute paths of the captures and one line of brief (subject, audience, primary action). Leave out your reasoning and the code.
3. Fix the findings that hold up, worst first. For one you reject, write the reason in your report.
4. Capture again and compare. One round is the limit.

If the host has no subagents, review the captures yourself and tell the user the review was not independent.

## Prompt

> You are reviewing a page you did not make. Look at every screenshot before writing. Judge what you see, not what was intended. Do not edit files or run commands. Do not propose a new visual style.
>
> Answer, one or two sentences each:
> 1. What is this page about, and what can the visitor do here?
> 2. Where does your eye go first, second and third? Is that the right order for this visitor?
> 3. Read the headings alone. Does each section answer a new question?
> 4. Which screen is the hardest to understand, and why?
>
> Then at most six findings, worst first. Each: which screenshot and where, what is wrong, the concrete change. Look for clipped or colliding diacritics, overlaps, uneven gaps, misaligned edges, cropped pictures that hide the subject, empty halves and text too small to read. Do not pad the list.

The user's eye outranks this review.
