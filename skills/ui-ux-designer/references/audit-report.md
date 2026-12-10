# Audit report

## 1. Coverage

Screens, viewports, themes and states captured. List what was not captured and why.

## 2. Checks

One row per check or rule applied:

| Check | Result | Evidence |
|---|---|---|
| name | pass / fail / not checked | `file:line`, screenshot path or measured number |

`pass` needs evidence too. A check you could not observe is `not checked` with the reason.

## 3. Findings

Open with the four severity definitions from step 3 of `SKILL.md`, then one line per finding, P0 first: location, problem, evidence, proposed fix. Taste rules alone never rank above P3. A project decision that breaks a taste rule is not a finding; a decision that causes an accessibility failure is still reported, with the decision named.

## 4. Verdicts

The keep / move / merge / defer / remove table from step 4.

## 5. Feedback on the rules

- Rules that caught a real problem.
- Rules that fired wrongly, and why. Keep "the rule is wrong" apart from "the project chose to break it".
- Problems found that no rule covers.
