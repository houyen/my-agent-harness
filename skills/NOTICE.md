# Third-party notice

The skills in this directory are vendored, with path adjustments, from
<https://github.com/rheinmir/setup> at commit `5c5cca9b0ebdd560a99809f740d48eaf127792ca`
(branch `orca`), where they were authored by Rheinmir and published under the MIT License:

- `impact-check`, `safe-change`, `playwright-verify`, `web-crawl` (`impact-check`, `safe-change`: Output Report bỏ 2026-11-27, không ghi `llmwiki/`)
- `web-crawl/scripts/web-crawl.py`, `web-crawl/scripts/bnal_config.py`

Changes from upstream: script paths in `SKILL.md` point to the installed location
(`~/.claude/skills/<name>/scripts/...`) instead of the upstream repo layout.

The remaining skills are vendored from their ORIGINAL upstream (not via the repository above):

- `caveman`, `caveman-commit` — from <https://github.com/JuliusBrussee/caveman> (`caveman-commit` modified 2026-11-27: trailers, commit language, length cap)
  at tag `v4.0.1` (commit `d262ab3882952a59312ff3537cd86d894523c5ab`), licensed under the
  Apache License 2.0, Copyright 2026 Julius Brussee. Both guides now include local output-language guidance. `caveman` modified 2026-12-20: `SKILL.md` and `README.md` no longer point to the sibling skills `ultracave` and `megacave`, which are not bundled here. `caveman-commit` also carries a modification notice in its SKILL.md and README.md.
- Added 2026-11-27, from <https://github.com/rheinmir/setup> (branch `orca`, installed via `npx skills`,
  MIT License, Copyright (c) 2026 Rheinmir — same license text as the first section below):
  - `propose` (upstream folder tree `d762bb8b93ded6a0e6274c18b8094938317d2b7a`)
  - `plan` (upstream folder tree `c4c9aded0e8ccc6e70a138c36196eed2a90489bc`)
  - `verify-before-commit` (upstream folder tree `c494cb858c71b1253c0a2b19986ad91cbc3daf73`)
  - `orca-issue` (upstream folder tree `5a858efb74751920503a395a8707e8787e2724b7`)
  - `build-now-adapt-later` (upstream folder tree `c105f65f80a45a08488595551c8a5a3b8200cc5d`)
  - `wayfinder` (upstream folder tree `85917b68aff51fade00be865129e4e6322506040`)
  - `qc-code` (upstream folder tree `9e46f4ee49f908d9fc940ffd6bf66c74be24da29`)
  - `graph-mode` (upstream folder tree `3e60c65e94371887359e46b36fe1d7b823fae830`)
  - `teach-me` (upstream folder tree `7efb341590cabdb98eb106d056818468f6e0b761`)
  - `fable5` (upstream folder tree `b869cddc8fff45c106b8826d71d44d2dec54c68b`)
  - `orca-handover` (upstream folder tree `35538130d92da6845b55a9b33e9df7a04577392a`)
  - `scroll-effects` (upstream folder tree `cb6f4fb33a6460c76fcfff4595b18b6513b51758`)
  Ten of these skills were rewritten on 2026-11-27 to drop the
  `llmwiki/` wiki, task-ledger, validator and `harness/scripts` dependencies; each carries a
  `metadata.origin` line describing the change. Some of them credit ideas distilled upstream from
  `obra/superpowers` (MIT; `orca-issue`, `qc-code`), `mattpocock/skills` (`wayfinder`),
  `garrytan/gstack` (`qc-code`) and `dreambigou/eli5` (MIT; `teach-me`); no code from those
  projects is copied here.

- Added 2026-11-27, from <https://github.com/mattpocock/skills> at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`
  (installed via `npx skills`, MIT License, Copyright (c) 2026 Matt Pocock — license text in the last section below),
  without the `agents/openai.yaml` files: `grilling`, `grill-me`, `to-questionnaire`, `domain-modeling`,
  `grill-with-docs`, `wait-what`, `tdd`, `research`, `writing-for-agents`, `to-spec`, `to-tickets`
  (modified: with no issue tracker configured they default to local files under `.scratch/<feature-slug>/`
  instead of asking for `/setup-matt-pocock-skills`, which is not vendored).

- `agent-reach` — from <https://github.com/Panniantong/Agent-Reach> (MIT License, see the last section below; installed via
  `npx skills`, the exact upstream commit was not recorded at install time). Modified 2026-11-27: added
  `agents/openai.yaml` with `allow_implicit_invocation: false` so Codex runs it only when asked. The English distribution adapts `SKILL.md` and its reference guides.

- Modified 2026-11-27 (all vendored sections above): `description` rewritten with Vietnamese trigger phrases for `impact-check`, `safe-change`, `tdd`, `grilling`, `domain-modeling`, `research`, `writing-for-agents`, `grill-me`, `grill-with-docs`, `to-questionnaire`, `to-spec`, `to-tickets`, `wait-what`; a closing `## Bước kế` section (next-skill pointer) added to `grilling`, `to-questionnaire`, `domain-modeling`, `to-spec`, `to-tickets`, `research`, `propose`, `plan`, `qc-code`, `orca-issue`, `wayfinder`, `tdd`, `impact-check`, `safe-change`.

- English distribution (2026-12-04): adapted vendored descriptions, workflow guidance and required references for English readers, retained Vietnamese invocation phrases, and documented how to choose an output language. The source and license for each adaptation are listed with its upstream entry.
- Modified 2026-12-17: added `Choosing the component` (cost ladder + INV/DOM and workspace-fact vs procedure split) to `writing-for-agents/SKILL.md`, and added an untrusted-data evidence boundary to `web-crawl/SKILL.md`, `article-digest/SKILL.md`, and `research/SKILL.md` (original wording distilled from architecture ideas in `google-research/harness2`, Apache-2.0; no text copied).
- Modified 2026-12-20 (prompt audit): dropped the `(MUST)` tags from numbered rules in 11 skills, removed references to skills and wiki steps that do not exist here, trimmed duplicated rules and written-out reasoning from `fable5/SKILL.md`, and made `playwright-verify/SKILL.md` ask before replacing Orca.
- Modified 2026-12-21: `agent-reach/SKILL.md` description triggers on explicit requests and names platforms instead of any URL; `wayfinder/SKILL.md` grilling tickets follow `grilling`; `tdd/SKILL.md` takes agreed seams from an approved plan; `impact-check/SKILL.md` drops the wiki gap step.
- Modified 2026-12-31: moved reference sections of `fable5/SKILL.md` and `teach-me/SKILL.md` into `references/` so each `SKILL.md` stays under 20,000 bytes, condensing the pointers left behind; shortened the `qc-code/SKILL.md` description.
- Modified 2026-12-26: `agent-reach/SKILL.md` description shortened to fit the 1,024-character limit (routing details stay in the body); `redesign-existing-projects/SKILL.md` description no longer contains an unquoted colon.
- Modified 2026-12-20: added a `Patterns to follow` section to the SPEC in `propose/SKILL.md`, a goal-hidden branch for researching existing code to `research/SKILL.md`, and a load-the-standards step with fresh-context review advice to `qc-code/SKILL.md`, and an optional independent plan review step to `plan/SKILL.md` (original wording; ideas from talks by Dexter Horthy and Matt Pocock and from the cross-model workflow in `shanraisshan/claude-code-best-practice`, MIT; no text copied).

- `ba-test-design` (self-authored, 2026-11-28): the workflow is based on ideas from <https://github.com/omkamal/pypict-claude-skill> (MIT, Copyright (c) 2025 pypict-claude-skill contributors). No code or text copied; `scripts/pairwise.py` is original.

- `ba-requirements` (self-authored, 2026-11-28): requirements workflow distilled from <https://github.com/Rune-kit/rune> `skills/ba` (MIT, Copyright (c) 2026 Rune Contributors) and the public EARS technique (Mavin et al.). No text or code copied; the Rune-specific orchestration was dropped.

- `po-prioritize` (self-authored, 2026-11-28): RICE, WSJF and MoSCoW are public methods; no third-party text or code. `scripts/score.py` is original.

- Added 2026-11-28, from <https://github.com/anthropics/knowledge-work-plugins> at commit `5e504ae11498f2b8daa30d86b7dab97b2ecd8092`
  (`data/skills/`, Apache License 2.0; license text is the same as the Caveman section below):
  - `validate-data` — modified 2026-11-28: removed the reference to the missing `CONNECTORS.md`; added `disable-model-invocation: true` to the frontmatter.
  - `statistical-analysis` — unmodified.

- `ba-change-request`, `ba-uat` (self-authored, 2026-11-29): scope change control and UAT practice are public methods; no third-party text or code. `scripts/cr_estimate.py` and `scripts/uat_from_ac.py` are original. Reviewed and not used: `change-request` from <https://github.com/anthropics/knowledge-work-plugins> (ITSM/CAB-style change management, not scope change).

- `ba-meeting-minutes`, `ba-raid-log`, `ba-process-map`, `ba-estimate-proposal`, `ba-release-notes` (self-authored, 2026-11-29): general project-practice knowledge, no third-party text or code. `ba-raid-log/scripts/raid_report.py` and `ba-process-map/scripts/flow_lint.py` are original.
- `article-digest` (self-authored, 2026-11-30): article summarising workflow; no third-party text or code. `article-digest/scripts/check_digest.py` is original.

- `ba-project-setup` (self-authored, 2026-11-29): delivery-model configuration checked against the Scrum Guide 2020 (CC BY-SA 4.0, text not copied) and the Agile Manifesto principles (only paraphrased). `scripts/project_profile.py` is original.

Each section below reproduces the license that applies to its component.

---

## Rheinmir/setup skills (MIT)

MIT License

Copyright (c) 2026 Rheinmir

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## Caveman — NOTICE

Caveman
Copyright 2026 Julius Brussee

Before Caveman 3.0.0, the parts of this repository outside the Engine-linked
runtime were licensed under the MIT License (see LICENSING.md). Contributions
made to those parts before 3.0.0 were received under the MIT License and remain
available under it. Its copyright and permission notice is retained in
LICENSE-MIT.

This product includes third-party software:

- engine/pixel/ is a Go port of pxpipe (https://github.com/teamchong/pxpipe),
  used under the MIT License.
  Copyright (c) 2026 claude-image-proxy contributors

- The glyph atlases embedded in engine/pixel/assets/ are rasterized from:
  - Spleen 5x8, Copyright (c) 2018-2026, Frederic Cambus.
    BSD 2-Clause License.
  - GNU Unifont 16.0.04, dual-licensed under the SIL Open Font License 1.1 and
    the GNU GPL version 2 (or later) with the GNU font-embedding exception.

- browse/ links these MIT-licensed Go modules:
  - github.com/chromedp/chromedp, Copyright (c) 2016-2025 Kenneth Shaw
  - github.com/chromedp/cdproto, Copyright (c) 2016-2025 Kenneth Shaw
  - github.com/chromedp/sysutil, Copyright (c) 2016-2017 Kenneth Shaw

- The runtime binaries and the container image link third-party Go modules
  under the MIT, BSD-3-Clause and Apache-2.0 licenses. Their license texts, and
  the Go runtime's, ship with every binary release as
  THIRD_PARTY_GO_LICENSES.tar.gz and in the image under /licenses/third_party/.

- packages/cli/src/index.ts contains a port, with changes, of Qwen Code
  0.22.3's MCP server and permission-rule matchers and its tool-name
  normalization (https://github.com/QwenLM/qwen-code), used under the Apache
  License, Version 2.0.
  Copyright 2025 Google LLC
  Copyright 2025 Qwen

- The @caveman-ai/cli package bundles MIT-licensed npm packages
  (@clack/prompts, @clack/core, sisteransi, fast-string-width,
  fast-string-truncated-width, fast-wrap-ansi); see packages/cli/NOTICE.

- extension/fonts/ holds the Geist and Geist Mono fonts,
  Copyright (c) 2023 Vercel, in collaboration with basement.studio,
  under the SIL Open Font License 1.1.

Full license texts: engine/pixel/NOTICE, engine/pixel/assets/SPLEEN_LICENSE.txt,
engine/pixel/assets/UNIFONT_LICENSE.txt, browse/NOTICE, packages/cli/NOTICE, and
extension/fonts/GEIST_LICENSE.txt.

---

## Caveman — Apache License 2.0

Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.

---

## mattpocock/skills (MIT)

MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## Agent-Reach (MIT)

MIT License

Copyright (c) 2025 Agent Eyes

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Original skills (added 2026-11-28)

These 13 skills are original text written for this repository and released under this repository's MIT License.
They replace earlier private versions of the same names whose embedded code had unclear licenses; no text or
code was copied from those versions or from third-party sources:
`blur`, `css-scroll-driven-native`, `dark-mode-maker`, `design-taste-frontend`, `gsap-scrolltrigger-pin`,
`infinite-webgl-grid`, `lenis-smooth-scroll`, `mask-reveal-transition`, `redesign-existing-projects`,
`svg-stroke-reveal`, `threejs-particle-morph`, `timeline`, `tour-guide`.
`next` (added 2026-11-27) is also original to this repository.
They name public libraries (Three.js, GSAP, Lenis) and web platform APIs only as things to use; those libraries are not vendored.

## ui-ux-designer (added 2026-12-05)

`ui-ux-designer`: `SKILL.md` and `references/profile-template.md` are original to this repository (MIT).
`references/vendor/` holds unmodified copies, each with its upstream license: pbakaus/impeccable (Apache-2.0, with its NOTICE.md),
emilkowalski/skills `mobile-native` (MIT), vercel-labs/web-interface-guidelines (MIT). Commits and paths: `references/vendor/SOURCES.md`.

## design-taste-frontend update (2026-12-09)

`design-taste-frontend/references/format-and-clutter-rules.md` and the matching lines in its `SKILL.md` adapt design ideas from
google-gemini/demolab `skills/gemini-frontend-design` (Apache-2.0, commit `482f4ef68d6faf4daca4443aca7a63d073f8f21d`,
https://github.com/google-gemini/demolab). The text was rewritten for this repository; no text was copied. Rules that do not fit
(image generation, em-dash ban, tight display line-height) were left out. The skill stays under this repository's MIT License.
`design-taste-frontend/references/defect-checks.md`, `design-taste-frontend/scripts/check.js` and
`ui-ux-designer/references/audit-report.md` are original to this repository (MIT).

## design-taste-frontend update (2026-12-22)

The "States and edge data" table and the button-label check in `design-taste-frontend/references/defect-checks.md`, with the matching
line in its `SKILL.md`, adapt ideas from Leonxlnx/taste-skill (MIT, commit `bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb`,
https://github.com/Leonxlnx/taste-skill): `subskills/operations`, `subskills/workspace` and `references/writing.md`. The text was
rewritten; no text or code was copied, and its scripts and `Stop` hook were not installed. The header, line-length, crowded-control and
submit-position checks come from an audit made with this repository's own skill.

## testing vocabulary update (2026-12-11)

The oracle, property-test and test-purpose guidance added to `tdd` (`SKILL.md`, `tests.md`) and `ba-test-design` (`SKILL.md`)
draws on ideas from Alperen Keles, "A Better Vocabulary for Testing" (2025-08-16,
https://alperenkeles.com/posts/vocab-for-testing/). The text was written for this repository; no text was copied.

## design-taste-frontend update and learn-taste (2026-12-23)

`design-taste-frontend/references/capture-review.md` and the new skill `learn-taste` adapt ideas from the projects below. The text was
written for this repository; no text or code was copied, and none of their scripts or hooks were installed. Both skills stay under this
repository's MIT License.

- Nutlope/hallmark (MIT, commit `04977e15f3dfd6ee4b74c887dac3eb52665d6c92`): a reviewer who sees only captures.
- emilkowalski/skills `learn-taste` (MIT, commit `82d613b20ae1ef6e8c1951232d8f8edabf784f95`): corrections into rules.

## plan, qc-code, and doc-drift update (2026-12-23)

The Paraphrase First check, four-label review resolution (`PROPOSE FIX`/`CONTEST`/`ESCALATE`/`DECLINE`), and `not run` / two-tier isolation rules added to `plan/SKILL.md` and `qc-code/SKILL.md`, along with the new read-only `doc-drift` skill (`doc-drift/SKILL.md`), adapt workflow ideas from google/elephant-goldfish-model (Apache-2.0, release `v0.2.0`, commit `b60338cd`, https://github.com/google/elephant-goldfish-model): `agents/comprehension.md`, `skills/egm-resolve/SKILL.md`, `skills/egm-review-loop/SKILL.md`, `skills/egm-drift-report/SKILL.md`, and `TESTING.md`. All text was written from scratch for this repository; no text, scripts, manifests, or hooks were copied. `plan`, `qc-code`, and `doc-drift` remain under this repository's MIT License.

## archify-local (2026-12-23)

`archify-local` (self-authored, MIT License of this repository) wraps Archify, <https://github.com/tt-a1i/archify>, tag `v3.4.0`, commit `50e924bcff4a9c89feb831b3ba94539e9cd84f72`, Apache License 2.0. No Archify text or code is copied here: `archify_local.py setup` downloads that commit, with its own license files, to the user's data directory when the user asks. HTML files it renders contain Archify's viewer code under its own license.

## plan and orca-handover update (2026-12-27)

The `Do not touch` field and `plan/scripts/check_files.py`, and the state block and working-tree step in `orca-handover/SKILL.md`, adapt ideas from rohitg00/ai-engineering-from-scratch (MIT, commit `74b7f8d0`, https://github.com/rohitg00/ai-engineering-from-scratch): `phases/14-agent-engineering/36-scope-contracts` and `phases/14-agent-engineering/40-multi-session-handoff`. The text and code were written for this repository; nothing was copied.

## design-taste-frontend update (2026-12-31)

The `missingNames`, `controlOverlaps` and `unevenRows` checks in `design-taste-frontend/scripts/check.js` adapt the rules `missing-label`, `overlap` and `row-misalign` from `visual-qa/assets/route-shots.mjs` in rheinmir/setup (MIT, https://github.com/rheinmir/setup, folder tree `524ea8db581a156c86fe99c731826f40ab4a5b05`). The code was written for this repository; nothing was copied.
