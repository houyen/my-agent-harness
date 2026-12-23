---
name: learn-taste
description: "Turn the user's reactions to visual work into lasting taste rules in `~/.claude/taste/TASTE.md`. Use after the user criticises, rejects, reverts or picks between designs ('xấu quá', 'rối mắt', 'trả lại như cũ', 'thích bản B', 'too generic'), shares a page they find beautiful, or says /learn-taste. Finish the fix they asked for first."
---

# learn-taste

A correction that is not written down gets repeated next session. This skill turns reactions into rules the next session will read. It writes rules only; it never edits UI code.

## Ground rules

- Every rule traces to something the user said, chose or changed. Your own good practice does not belong here.
- When the user gave no reason, propose one marked *(suy đoán)* and ask. A wrong reason spreads the rule to cases it does not fit.
- Propose, then wait. Write only what the user approves.
- `~/.claude/taste/` is private. Never copy its content into a repository, an issue or a public page.

## Workflow

1. **Collect.** Read the conversation for five signals: a direct complaint, a silent edit of your values, a repeated nudge ("nhỏ hơn", "vẫn to"), a rejection or a pick between options, and approval of an unusual choice. Note the exact words and what was on screen. For a nudge, record where it ended.
2. **Filter.** Keep a signal when a fresh agent working on a *different* screen would make the same mistake. Drop bugs, content fixes and one-off choices.
3. **Generalise one level.** From "this card" to "raised surfaces in reading pages", not to "never use cards". Use a number, a color or a named pattern. State where the rule applies.
4. **Place it.**
   - True for one product: that project's `DESIGN.md` or `docs/UI-PROFILE.md`.
   - True for this user everywhere: `TASTE.md`. One project's evidence is not enough for this, so ask.
   - Findable by a program: also propose a lint rule or a check.
5. **Compare with existing rules.** Same meaning: tighten the old rule. Contradiction: show both and let the user pick.
6. **Propose** at most five rules in a table: what you said, rule, why, where. Add a recommended answer to each question. Then stop.
7. **Write** the approved rules and show the change.

## A page the user likes

Open it with the browser the project allows and measure it: ground, colors, faces, sizes, line length, section spacing, what dominates the first screen. Ask what they like in it, offering two or three guesses. Record the mechanism, such as "one huge photograph, very little text", never "copy site X". Save it under "Mẫu tham khảo" with the link and the date.

## Entry format

```md
- **<rule>** Áp dụng: <where>. Vì: <reason>.
  <!-- YYYY-MM-DD, project: "the user's words" -->
```

`TASTE.md` has five sections: `Thích`, `Tránh`, `Mẫu tham khảo`, `Chờ duyệt`, `Đã bỏ`. Keep it under 80 lines. When it grows past that, propose merges. A rule the user overturns moves to `Đã bỏ` with the date.

## Output language

Write `TASTE.md` in the user's language. Follow an explicit language request first, then the conversation.
