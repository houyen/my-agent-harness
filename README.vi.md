# my-agent-harness

[English](README.md) · **Tiếng Việt**

Personal Minimal Viable Agent Harness. Vendor-neutral: 1 policy.yaml → gen-converters.py sinh wiring cho Claude / opencode / Codex / CI / pre-commit.

Nguồn gốc: chiết từ harness tham khảo (Claude). Từ 2026-10-15 rút gọn còn 6 rule thật sự có dấu vết dùng (audit log + hook); các rule llmwiki/ADR/proposal/pull-gate đã bỏ vì không repo nào có đối tượng để gác.

## Cài vào 1 dự án bất kỳ

```bash
git clone --depth 1 https://github.com/houyen/my-agent-harness.git /tmp/my-agent-harness
bash /tmp/my-agent-harness/install.sh /path/to/target-project
```

Cờ:

- `--vendor claude,opencode,codex,antigravity` — ép danh sách vendor (mặc định tự dò)
- `--no-verify` — bỏ chạy demo.sh + test-broad.sh sau khi cài
- `--clean` — gỡ bản cũ trước khi cài
- `--with-wiki` — seed khung llmwiki/ (raw/, wiki/..., index.md, log.md). Chỉ là thư mục; hiện KHÔNG còn rule nào gác wiki
- `--with-skills` — cài 62 skill đi kèm trong `skills/` vào `~/.agents/skills` + symlink `~/.claude/skills`. Offline, kiểm `skills/SHA256SUMS`, không cần mạng hay nguồn ngoài. `SKILLS_LIST=a,b` để chọn
- `--with-knowledgelib` — đăng ký MCP KnowledgeLib GLOBAL (xem mục dưới)
- `--with-rtk` — cài hook rtk GLOBAL nếu máy chưa có (`rtk init -g --auto-patch`)
- `--no-hooks` — cài không cắm hook phiên (không động vào `.claude/settings.json`, `.codex/hooks.json`). CI và pre-commit vẫn cài; R20, R22 không còn chặn lúc agent chạy. Ý tưởng lấy từ profile `minimal` của ECC (xem `docs/EXTERNAL-HARNESSES.md`)
- `--full` — bật --with-wiki --with-skills --with-rtk. KnowledgeLib là **tuỳ chọn**, không thuộc `--full`: chỉ thêm `--with-knowledgelib` khi có kho (không có thì R19 im lặng, R21 không làm gì)
- `--with-statusline` — cài thanh usage GLOBAL cho Claude Code + Codex + Antigravity CLI (xem mục dưới; không thuộc `--full`)

## Các phần ghép với nhau thế nào

Một bộ harness, bốn lớp. Mỗi lớp chạy được khi thiếu các lớp bên dưới.

| Lớp | Gồm | Nằm ở | Cần |
|---|---|---|---|
| 1. Policy | Một `policy.yaml` sinh wiring (hook, CI, pre-commit) và các rule R4, R8, R20, R22 chặn thật | `policy.yaml`, `gen-converters.py`, `out/` | không cần gì thêm |
| 2. Skills | 62 skill, cài offline, có checksum, nguồn gốc ở `skills/NOTICE.md` | `skills/` | không bắt buộc lớp 1 |
| 3. Hồ sơ máy | Cấu hình `~/.claude`, symlink skill, danh sách công cụ; kiểm bằng `profile.py` và `harness-doctor.py` | `profiles/default/`, hoặc bản của bạn ở repo riêng | lớp 1 và 2 |
| 4. Tuỳ chọn thêm | KnowledgeLib (R19-R21), thanh usage, repo riêng cho memory dự án | `--with-knowledgelib`, `--with-statusline`, `--private` | không ép buộc |

Các harness mã nguồn mở khác (superpowers, ECC, addyosmani/agent-skills, Trellis) làm thế nào và ta học được gì: [docs/EXTERNAL-HARNESSES.md](docs/EXTERNAL-HARNESSES.md).

## Skill đi kèm (`skills/`)

62 skill đi kèm repo, **cài offline, không phụ thuộc nguồn ngoài**. Nguồn gốc và giấy phép từng cái nằm ở `skills/NOTICE.md`.

Hướng dẫn các skill public dùng tiếng Anh làm ngôn ngữ chính. Các cụm kích hoạt tiếng Việt và lệnh slash hiện có vẫn dùng được. Ví dụ, “Viết test trước cho tính năng này” và “Write the test first for this feature” đều gọi workflow `tdd` trên client hỗ trợ tự kích hoạt skill. Để đổi ngôn ngữ đầu ra, có thể nói “Viết test trước cho tính năng này và giải thích bằng tiếng Anh.” Nếu không chỉ định, skill dùng ngôn ngữ của cuộc trò chuyện, kể cả khi bạn chỉ gõ lệnh slash. Khi chưa có ngữ cảnh ngôn ngữ, skill mặc định dùng tiếng Anh. Tên định danh trong mã, trường dành cho máy đọc và trích dẫn nguyên văn giữ đúng dạng yêu cầu.

| Skill | Việc | Nguồn (giữ nguyên bản quyền) |
|---|---|---|
| `impact-check` | Lập bản đồ nơi gọi / phụ thuộc trước khi sửa code dùng chung | Rheinmir/setup @5c5cca9, MIT |
| `safe-change` | Sửa code dùng chung mà không làm gãy nơi gọi | Rheinmir/setup, MIT |
| `playwright-verify` | Verify UI theo 3 tầng R22 (Orca, Moli, browser-use); Playwright rời chỉ khi repo yêu cầu | Rheinmir/setup, MIT |
| `web-crawl` | Crawl trang web ra Markdown (`scripts/`) | Rheinmir/setup, MIT |
| `caveman`, `caveman-commit` | Giọng nén; commit message giữ trailer repo, theo ngôn ngữ lịch sử commit (`caveman-commit` đã sửa) | JuliusBrussee/caveman v4.0.1, Apache-2.0 |
| `propose`, `plan` | SPEC trước khi code, dừng chờ duyệt; kế hoạch thi hành + brief giao việc; `check_files.py` so file đã đổi trong git với mục `Files` của plan | Rheinmir/setup, MIT (viết lại 2026-11-27) |
| `verify-before-commit` | Chạy gate của repo, soát staging và secret, commit nói vì sao | Rheinmir/setup, MIT (viết lại) |
| `orca-issue` | Vòng xử lý sự cố repro-first | Rheinmir/setup, MIT (viết lại) |
| `build-now-adapt-later` | Làm phần chắc trước, cách ly ẩn số sau một adapter | Rheinmir/setup, MIT (bỏ Output Report) |
| `wayfinder` | Bản đồ ticket quyết định cho việc lớn còn mù mờ (GitHub issues hoặc file markdown) | Rheinmir/setup, MIT (viết lại) |
| `qc-code` | Review code 4 mục kiểu senior + test tái hiện bug | Rheinmir/setup, MIT (viết lại) |
| `graph-mode`, `fable5` | Chế độ chat: chuỗi chứng cứ; giao thức suy luận | Rheinmir/setup, MIT |
| `orca-handover` | Viết file bàn giao 7 mục cho phiên sau | Rheinmir/setup, MIT (viết lại) |
| `teach-me` | Giải thích một thứ theo 7 bước, chứng bằng chạy thật | Rheinmir/setup, MIT (viết lại) |
| `scroll-effects` | 7 hiệu ứng cuộn vanilla | Rheinmir/setup, MIT |
| `next` | Gợi ý skill kế tiếp theo tình hình (gõ tay `/next`) | Gốc của repo này, MIT |
| `blur`, `css-scroll-driven-native`, `dark-mode-maker`, `design-taste-frontend`, `gsap-scrolltrigger-pin`, `infinite-webgl-grid`, `lenis-smooth-scroll`, `mask-reveal-transition`, `redesign-existing-projects`, `svg-stroke-reveal`, `threejs-particle-morph`, `timeline`, `tour-guide` | 13 skill giao diện / chuyển động, viết lại từ đầu | Gốc của repo này, MIT (2026-11-28); `design-taste-frontend` còn lấy ý từ google-gemini/demolab `gemini-frontend-design` (Apache-2.0, viết lại, 2026-12-09) |
| `ui-ux-designer` | Chấm và đơn giản hoá giao diện có sẵn; đọc `docs/UI-PROFILE.md` của dự án; agent ở `agents/ui-ux-designer.md` (tự symlink vào `~/.claude/agents/`) | Repo này, MIT; tài liệu chép từ impeccable (Apache-2.0), emilkowalski/skills (MIT), vercel-labs/web-interface-guidelines (MIT) |
| `learn-taste` | Biến lời khen chê về thiết kế thành luật trong `~/.claude/taste/TASTE.md` (riêng tư) | Repo này, MIT; ý tưởng từ emilkowalski/skills (MIT) |
| `doc-drift` | So khớp chỉ đọc tài liệu thiết kế/plan/README với mã nguồn hiện tại, báo điểm lệch kèm 2 vế bằng chứng | Repo này, MIT; ý tưởng từ google/elephant-goldfish-model (Apache-2.0, viết lại, 2026-12-23) |
| `archify-local` | Vẽ sơ đồ có trích dẫn mã nguồn ra một file HTML, báo cáo độ phụ thuộc/phức tạp, không mở trình duyệt (gọi tay `/archify-local`); lệnh `setup` tải engine đã ghim | Repo này, MIT; chạy tt-a1i/archify v3.4.0 (Apache-2.0, không đóng kèm) |

- `caveman*` chỉ là sở thích cá nhân: cài sẵn nhưng harness không bật mode (`CLAUDE.md.template` không ép).
- `orca-cli` đi kèm ứng dụng Orca; `failure-flywheel` không đi kèm vì đầu ra ghi vào `llmwiki/wiki/` (rule đã bỏ).
- Đã có bản khác trong `~/.agents/skills` thì **không đè**, chỉ báo lệch.
- Bảo trì: sửa file trong `skills/` thì chạy lại `cd skills && find . -type f ! -name SHA256SUMS ! -path '*/__pycache__/*' ! -name .DS_Store | LC_ALL=C sort | sed 's#^\./##' | xargs shasum -a 256 > SHA256SUMS`.
- **Cổng promote skill** (`bin/skill-promote.py`): quy trình `check` / `promote` / `history` / `rollback` chạy kiểm tra tĩnh, red-team và chống script không có kiểm chứng, kèm snapshot phiên bản trong `.claude/skill-snapshots/` và cập nhật atomic `skills/SHA256SUMS`.

## Hồ sơ toàn cục (`profiles/`)

`bash install.sh --profile default` cài hồ sơ `~/.claude` (skill symlink về repo, `skillOverrides`, CLAUDE.md, gỡ hook llmwiki cũ) rồi thoát. Kiểm: `python3 bin/harness-doctor.py --profile default`. Chi tiết và các bước máy mới: `profiles/default/README.md`. Test: `bash test-profile.sh`.

**Sở thích cá nhân để ngoài repo này.** Đặt `profiles/<tên>/` ở một repo riêng, chỉ gồm file muốn khác (`CLAUDE.md`, `settings.json`...); file thiếu thì lấy từ `profiles/default/`. Rồi chạy `bash install.sh --profile <tên> --private <repo-riêng>`, hoặc đặt `MAH_PRIVATE_DIR`. `settings.json` riêng thay hẳn bản mặc định, không gộp.

## rtk (tuỳ chọn)

`rtk` không phải skill mà là CLI proxy + hook rewrite lệnh để tiết kiệm token. Hook của rtk là cấu hình **global của máy** (`~/.claude/settings.json`), không có hook theo từng repo.

- Repo mới nhận quy ước "prefix mọi lệnh bằng `rtk`" qua `CLAUDE.md.template`.
- `install.sh` luôn báo trạng thái rtk. Thêm `--with-rtk` (hoặc `--full`) thì nếu máy chưa có hook sẽ chạy `rtk init -g --auto-patch`; đã có thì bỏ qua.
- Không dùng `rtk init` không `-g`: nó chỉ nhét ~5KB chỉ dẫn vào CLAUDE.md dự án, trùng với template và `RTK.md` global.

## Codex adapter

Chạy `bash install.sh <project_root> --vendor codex` để gộp hook `PreToolUse` vào `.codex/hooks.json`. Trong Codex, mở `/hooks` và duyệt (trust) hook trước khi sử dụng.

Hook áp R22 cho lệnh Bash và kiểm R20 trên nội dung Markdown sau `apply_patch` trong phạm vi policy. Payload lỗi hoặc thiếu policy sẽ cho qua và báo stderr. Wrapper trả quyết định deny nếu thiếu script adapter.

`bash uninstall.sh <project_root>` gỡ hook của harness và giữ các hook Codex khác. Chạy `bash test-codex.sh` để kiểm adapter cục bộ.

## Antigravity adapter

Chạy `bash install.sh <project_root> --vendor antigravity` để gộp hook `harness-guard` vào `.agents/hooks.json`. Chỉ tự dò khi file này đã có, vì công cụ khác cũng dùng `.agents/`.

Hook áp R22 và chặn việc vượt git hook, xoá thay đổi chưa commit, đọc file `.env` (`.env.example` vẫn được). Lệnh khác trả `ask`, nên thiết lập quyền tool của bạn vẫn quyết định. Đây là lớp nhắc cho lỗi thường gặp, không phải ranh giới bảo mật: script tự mở `.env` vẫn lọt, và hook lỗi hoặc thiếu thì cho qua.

agy bỏ cả file nếu có một khóa sai schema; trình cài sẽ cảnh báo khóa đó. Cài xong, xem log của agy có dòng `loaded N named hooks`. `uninstall.sh` chỉ gỡ `harness-guard`. Chạy `bash test-agy.sh` để kiểm adapter cục bộ.

## Thanh usage (statusline) Claude Code + Codex + Antigravity CLI (tuỳ chọn)

Một lõi chung `bin/usage/core.py`, ba vỏ mỏng, cùng khuôn hai dòng để các agent đọc như nhau:

```
<model> · ctx N% · lượt: X in / Y out · + $c · tổng $t
cache: read R · write W · new N · hit H% · K req | phiên: Q req, P% từ cache
```

| File | Việc |
|---|---|
| `bin/usage/core.py` | Tính toán + định dạng, chỉ thư viện chuẩn |
| `bin/usage/claude.py` | Vỏ Claude: `statusLine` gọi, payload qua stdin; chi phí lấy từ Claude; vẫn chuyển payload cho hook Orca |
| `bin/usage/antigravity.py` | Vỏ Antigravity CLI: `statusLine` gọi, payload qua stdin; chi phí/hạn mức từ rates.json; chuyển payload cho hook Orca |
| `bin/usage/codex_mcp.py` | Vỏ Codex: MCP stdio làm `tui.status_line_provider`; token đọc từ log phiên `$CODEX_HOME/sessions` |
| `bin/usage/rates.json` | Bảng giá duy nhất (USD/1M token) cho Codex + Antigravity + telemetry; model chưa có giá hiện "chưa có giá" |
| `bin/usage/install.py` | `install [--replace] [--only claude\|codex\|antigravity]` · `uninstall` · `status` |

- Cài: `install.sh --with-statusline` (không thuộc `--full`) hoặc `python3 bin/usage/install.py install`. File chép vào `~/.agent-usage/`.
- Máy đã có statusLine / status_line_provider khác → giữ nguyên và báo; `--replace` mới thay, giá trị cũ cất ở `~/.agent-usage/previous.json` để `uninstall` trả lại.
- Codex: chỉ sửa khối có đánh dấu `# >>> agent-usage` và một dòng `status_line_provider ... # agent-usage` trong `[tui]`; kiểm TOML bằng `tomllib` trước khi ghi, config hỏng sẵn thì không động vào (exit 1). Bản sao đầu tiên: `config.toml.bak-agent-usage`.
- Giá Codex đổi → sửa `rates.json` rồi chạy lại `install`.

### Telemetry local (Claude Code + Antigravity)

Đọc transcript Claude Code và DB hội thoại của Antigravity (`agy`, mọi profile), gồm cả subagent, thành JSONL chỉ ghi thêm. Không hook, không daemon, không gửi gì ra ngoài.

```bash
python3 bin/usage/report.py --since 7d              # quét dữ liệu mới rồi báo cáo
python3 bin/usage/report.py --repo demo --json      # thêm --host, --agent, --subagents all|only|none, --no-ingest
python3 bin/usage/claude_ingest.py [--full]         # chỉ quét Claude Code
python3 bin/usage/agy_ingest.py [--full]            # chỉ quét Antigravity
```

- Sự kiện nằm ở `~/.agent-telemetry/events/<host>/YYYY-MM.jsonl`, giữ vĩnh viễn. Đổi chỗ và tên máy bằng `AGENT_TELEMETRY_DIR`, `AGENT_TELEMETRY_HOST`. Gộp nhiều máy: chỉ đồng bộ `events/`; mỗi máy ghi thư mục riêng, bản trùng bị loại theo `event_id`.
- Có lưu: token, model, chi phí, tên repo, tên tool, exit code, thời lượng, `tool_use_id`. Không lưu: prompt, lời đáp, lệnh, output của tool.
- Chi phí là ước tính theo giá API trong `rates.json`, không phải tiền gói thuê bao. Đặt `AGENT_TELEMETRY_LOCAL_MODELS="qwen,llama"` để tính model local là $0.
- DB của Antigravity chỉ được mở để đọc. Đây là định dạng nội bộ, có thể đổi; bộ quét cảnh báo khi không giải mã được. Xem `docs/telemetry-agy-payloads.md`.
- Claude Code tự xoá transcript cũ (`cleanupPeriodDays`), nên cần chạy báo cáo trước hạn đó.

## Rule đang gác


| ID  | Tên                 | Loại                    | Chặn?               | Việc làm                                                  |
| --- | ------------------- | ----------------------- | ------------------- | --------------------------------------------------------- |
| R4  | audit-log           | hook `PostToolUse`      | không               | Ghi `.claude/audit/audit.jsonl` + `log.md` mỗi Write/Edit/Bash (lệnh Bash đã che secret); mỗi lần chặn ghi `decisions.jsonl` |
| R8  | session-health      | hook `SessionStart`     | không               | Báo số rule + check drift policy                          |
| R19 | knowledgelib-nudge  | hook `UserPromptSubmit` | không               | **Tuỳ chọn.** Nhắc tra `knowledgelib_search` mỗi N prompt; im lặng nếu chưa cài KnowledgeLib (`HARNESS_KNOWLEDGELIB=on/off` để ép) |
| R20 | self-docs-canonical | `require_frontmatter`   | có (session + repo) | **Tuỳ chọn.** `self-docs/*.md` phải có 6 trường canonical + body; chỉ chạy ở repo có `self-docs/` |
| R21 | self-docs-sync      | hook `Stop`             | không               | **Tuỳ chọn.** Sanitize + sync self-docs sang KnowledgeLib; không có kho thì bỏ qua |
| R22 | orca-browser-only   | hook `PreToolUse`       | có                  | Cấm mở trình duyệt hệ thống, dùng Orca                    |


## Sửa luật

Sửa `policy.yaml` → chạy lại `python3 gen-converters.py` (sinh `out/`) hoặc chạy lại `install.sh` (tự gen + cắm).

### Xem trước hệ quả trước khi cài (plan → replay)

Ý tưởng mượn từ [open-ontologies](https://github.com/fabio-rovai/open-ontologies): xem trước hệ quả, đo trên dữ liệu thật, có bằng chứng kiểm lại được. Áp vào đây bằng script thuần, không cần reasoner.

```bash
python3 gen-converters.py --plan                        # = bin/harness-plan.py: so working tree với HEAD
python3 bin/harness-plan.py --base v1 --diff            # so với mốc khác, in unified diff của out/
python3 bin/harness-plan.py --discover ~/Documents      # + blast radius trên các dự án đã cài (kèm replay)
python3 bin/harness-plan.py --fail-on high              # exit 1 nếu có thay đổi rủi ro high (dùng cho CI)
python3 bin/harness-replay.py --project /path/to/proj   # chạy engine + policy ứng viên trên audit thật
python3 bin/harness-replay.py --engine /tmp/cand/bin --project P --fail-on-new-blocks
```

- **plan** không ghi `out/` thật: nó sinh wiring của cả mốc lẫn bản đang sửa trong thư mục tạm rồi diff. Mỗi thay đổi được chấm điểm: `high` = có chỗ chặn mới hoặc chặt hơn ở session, hoặc engine của luật đang chặn bị đổi; `medium` = CI có thể đỏ, đổi matcher, hoặc bỏ một lớp chặn; `low` = chỉ đổi lời văn hoặc nới lỏng. Với từng dự án, plan báo policy đang cài nằm ở commit nào, cài lại sẽ thêm hoặc bỏ luật gì, và bao nhiêu lệnh cũ sẽ bị chặn.
- **replay** đọc `audit.jsonl` (lệnh đã cho qua) và `decisions.jsonl` (lệnh đã bị chặn), chạy lại bằng **cùng hàm thuần** mà hook dùng (`llmwiki-validate.evaluate`, `harness-events.REPLAYABLE`), rồi báo: vẫn qua · vẫn chặn · **MỚI BỊ CHẶN** · mới được qua · không đo được. Giới hạn (được in ra ở mỗi lần chạy): Write/Edit được đo trên nội dung *hiện tại* của file; lệnh Bash là bản đã che secret; audit trước 2026-11-04 không có Bash. Thêm một hook chặn mới thì khai hàm kiểm của nó vào `REPLAYABLE` trong `harness-events.py`, nếu không replay sẽ báo luật đó là "không replay được".
- **decisions.jsonl**: mỗi lần hook Claude hoặc adapter Codex (R20/R22, ghi ở gốc dự án suy từ `cwd` của event) chặn sẽ ghi rule, đoạn khớp, `input_sha`, `policy_sha` và `engine_sha`, đủ để kiểm lại vì sao bị chặn. Tắt bằng `HARNESS_NO_DECISIONS=1`. Tắt việc ghi lệnh Bash vào audit bằng `HARNESS_AUDIT_NO_BASH=1`. Phần che secret dựa theo mẫu (token có tiền tố, `Authorization`, `user:pass@`, biến `*_TOKEN=`/`*_KEY=`, `--password`, `mysql -p`, khối private key), nên **không bảo đảm** che hết.
- **reflect** (`bin/harness-reflect.py`): phản hồi bị động 0 token, chỉ đọc (stdlib-only; hạ cấp an toàn khi thiếu `pyyaml`) trên `.claude/audit/{audit,decisions}.jsonl` và `~/.claude/skill-hint.log`. Báo trigger `skill-hint` nhiễu, skill được gợi ý nhiều mà chưa dùng từ đó (đọc bộ đếm `skillUsage` Claude Code tự ghi trong `~/.claude.json`, khoá này không có trong tài liệu; chỉ đọc đúng khoá đó), rule blocking 0 lần khớp trong `--days N`, mẫu lệnh bị chặn lặp (R22/R20), hoạt động tool-call và luôn in rõ giới hạn phép đo:
  ```bash
  python3 bin/harness-reflect.py --project /path/to/proj --days 30
  python3 bin/harness-reflect.py --discover ~/projects --days 30 --json
  python3 bin/harness-reflect.py --workflow path/to/workflow.md   # skill có trong workflow mà bị chặn hoặc chưa từng được gọi
  ```
  `--workflow` đếm lượt gọi thật trong transcript Claude Code, không dùng `skillUsage` vì các lần đo làm tăng bộ đếm đó.
- **claim-check** (`bin/claim-check.py`): 0 token, chỉ đọc; liệt kê câu "test đạt" trong transcript Claude Code mà cùng lượt không có lệnh test. Là danh sách cần xem lại, không phải kết luận: `python3 bin/claim-check.py --days 7`.
- **skill-eval** (`bin/skill-eval.py` + `bin/skill_eval_core.py`): đánh giá hành vi Blind A/B (`base` vs `base + skill`) trên bộ fixture tự chứa tại `evals/fixtures/` (`qc-code` lỗi + `qc-code-clean` sạch, `plan`, `ba-requirements`, `design-taste-frontend`). Hỗ trợ nhiều fixture cho cùng 1 skill (`--skill` / `--fixture`), đo false positive trên ca sạch (`expected_outcome: "clean"`, `unsupported_blocker`, không tính lỗi/`not run` là sạch), và ghi metadata cô lập 2 tầng (`parent_turn` + `project_instructions_excluded`). Mặc định `--runner mock` (0 token) và `--timeout 300`; runner thật (`codex|claude|agy|agy2`) áp `scrub_env`, chốt ngân sách `--max-fixtures 2`, hỗ trợ `--effort` / `--selector-effort` (`agy`/`agy2` mặc định `gemini-4-hydrogen-low` + `low` + `--sandbox` + nhắc không dùng tool), ẩn danh `assign_ids` theo SHA-256, hàng rào `EVIDENCE_BOUNDARY` có nonce và cache `.eval_complete`:
  ```bash
  python3 bin/skill-eval.py --dry-run
  python3 bin/skill-eval.py --runner mock --all
  ```

## Browser policy (R22)

- **R22 orca-browser-only**: hook `PreToolUse` (Bash) chặn (exit 2) lệnh mở trình duyệt mặc định của hệ thống — `open <url|*.html>`, `open -a <browser>`, `xdg-open`, `python -m webbrowser`, `osascript ... open location` — và nhắc dùng browser của Orca (`orca tab create --url ...`). Site chặn browser nhúng (vd Google sign-in) thì in URL cho user tự dán, không tự mở Chrome. Mở khoá tạm: `HARNESS_ALLOW_SYSTEM_BROWSER=1`. Chỉ soi token đầu mỗi đoạn shell nên không chặn nhầm commit message; `sudo -u ... open` là gap đã biết (fail-open).

## Rule code theo ngôn ngữ (rules-pull)

Bộ rule code (Go, JS/TS...) lưu trong knowledgelib dạng KU `software/coding-rules/<lang>-code-rules.md`; harness kéo về từng repo:

```bash
python3 bin/rules-pull.py --lang js-ts,go --root /path/to/repo [--kl ~/.local/share/knowledgelib_data]
python3 bin/rules-pull.py --lang go --diff     # xem KU đã đổi gì so với rules.lock, không ghi
python3 bin/rules-pull.py --lang go --check    # exit 1 nếu repo lệch KU (dùng cho CI)
python3 bin/rules-pull.py --lang go --wire-claude   # thêm @docs/rules/go.md vào CLAUDE.md
```

- Sinh `docs/rules/<js|go>.md` (không sửa tay) + `rules.lock` (version + hash từng rule → update luôn có diff).
- `rules.local.yaml` (repo tự viết, pull không ghi đè): `overrides: [{id, action: disable|severity, severity, reason}]`. **`reason` bắt buộc.**
- `rules.local.md` (repo tự viết, pull không ghi đè): ghi chú riêng của repo (stack, quy ước đặc thù); nối nguyên văn vào cuối `docs/rules/<out>.md` dưới heading `## Ghi chú riêng của repo (rules.local.md)`.
- `rules.lock` theo dõi `local_notes_sha`: sửa hoặc xóa `rules.local.md` làm `--check` báo lệch và `--diff` in `~ rules.local.md`.
- **Verdict theo nguồn luật**: mỗi bộ luật mang một từ khoá. `standard` = áp đúng bộ chuẩn KU. `with_local_overrides` = đã bị `rules.local.yaml` tắt hoặc đổi severity, nên "pass" ở repo này không tương đương "pass" theo chuẩn. Từ khoá này được in khi pull, ghi trong `rules.lock` (`verdict`) và ở đầu `docs/rules/<out>.md`. Rule bị đổi severity được đánh dấu ngay tại dòng của nó.
- Chưa sinh config lint (eslint/golangci) từ dữ liệu — mới sinh tài liệu; bước sau.
- Test: `bash test-rules.sh`.

### Đề xuất rule mới từ repo (rules-propose)

Hàng đợi đề xuất rule từ repo lên KU, duyệt trước khi merge vào knowledgelib:

```bash
# Thêm đề xuất vào rules-proposals/<lang>/<ID>.yaml
python3 bin/rules-propose.py add --lang go --id GO-ERR-05 --severity warn --kind review \
  --statement "..." --evidence "..." --origin "..." [--scope prod,tests] [--root .] [--kl PATH]

# Xem danh sách đề xuất (pending / merged)
python3 bin/rules-propose.py list [--lang go] [--root .]

# Merge đề xuất vào KU (tăng version, cập nhật last_verified; chỉ chạy khi có duyệt)
python3 bin/rules-propose.py merge --lang go --id GO-ERR-05 --approve-by "<tên>" [--patch] [--root .] [--kl PATH]
```

- Test: `bash test-propose.sh`.

## KnowledgeLib & Self-Docs (R19–R21)

KnowledgeLib KHÔNG phải add-on riêng từng repo — là **1 kho tri thức DUY NHẤT dùng chung mọi repo** bạn làm việc, đăng ký GLOBAL ở `~/.claude.json` (`mcpServers.knowledgelib`), không phải project-scoped `.mcp.json`. Cài bằng `--with-knowledgelib` (hoặc `--full`):

```bash
KNOWLEDGELIB_HOME=/path/to/knowledgelib_data bash install.sh /path/to/project --with-knowledgelib
```

Mặc định `KNOWLEDGELIB_HOME=~/.local/share/knowledgelib_data`. Idempotent — đã có entry thì bỏ qua, không đè.

`--with-knowledgelib` còn cài **skill `knowledgelib`** từ `$KNOWLEDGELIB_HOME/SKILL.md` (bản thật ở `~/.agents/skills/knowledgelib`, symlink từ `~/.claude/skills/`). Đã có thì không đè; lệch bản chỉ báo để bạn tự cập nhật.

- **R19 knowledgelib-nudge**: hook `UserPromptSubmit` nhắc agent tra KnowledgeLib khi cần kiến thức domain.
- **memory-preload** (`bin/memory-preload.py`): nạp sẵn đoạn trích nguyên văn 0 token từ `self-docs/` tích hợp vào `R19` trước khi fallback sang nhắc MCP — chỉ kích hoạt khi prompt khớp ít nhất một `alias` hoặc `id` (tắt bằng `HARNESS_MEMORY_PRELOAD=off`), kèm `--check-fidelity` kiểm tra độ trung thực lưu trữ.
- **R20 self-docs-canonical**: gác cổng ghi file `self-docs/*.md` bắt buộc tuân thủ 6 trường YAML Frontmatter chuẩn (`id`, `canonical_question`, `aliases`, `entity_type`, `domain`, `last_verified`) và body không rỗng.
- **R21 self-docs-sync**: hook `Stop` tự động sanitize (khử PII/tên công ty) và đẩy tài liệu `self-docs/` về kho KnowledgeLib tập trung, đồng thời rebuild Memory Index. Có thể chạy tay bằng `python3 bin/sync-to-knowledgelib.py`.

**Nguyên tắc kiến trúc — On-Demand RAG vs Working Memory:**

- **Zero Eager Context Ingestion**: Tuyệt đối KHÔNG nạp toàn bộ KnowledgeLib hay mục lục index vào context của agent lúc bắt đầu phiên. Context của agent chỉ dành cho Working Memory của dự án hiện tại (`CLAUDE.md`, context task), tránh ô nhiễm ngữ cảnh và cạn token budget khi kho tri thức phình to.
- **Pull on-demand (RAG)**: Agent giữ context sạch; chỉ gọi MCP tool `knowledgelib_search` khi gặp câu hỏi domain-knowledge đã được index.
- Dữ liệu trả về chỉ làm **nền tảng và tham khảo**; AI chủ động đối chiếu và bổ sung thêm kiến thức hiện đại, chuyên sâu của AI để tối ưu câu trả lời.

**Di chuyển lên server nhà sau này:** chỉ sửa 1 chỗ — entry `mcpServers.knowledgelib` trong `~/.claude.json` (đổi `command`/`args`/`env` sang cách trỏ tới server mới) — không đụng project nào khác, vì mọi repo đều trỏ chung 1 entry global này.

## Doctor

Chạy `python3 bin/harness-doctor.py [--project <đường_dẫn>] [--json]` với Python 3.11 trở lên. Doctor chỉ đọc repo, skill, cấu hình và thanh usage trên máy, đồng thời liệt kê đường dẫn các lệnh trên `PATH`. Dự án mặc định là thư mục hiện tại. Mã thoát là 1 nếu có `FAIL`, còn lại là 0. Xem `/hooks` trong Codex để xác minh trust.

## Test

```bash
bash demo.sh           # 8 case nhanh (R20 path/hook/files, fail-open, sinh wiring)
bash test-broad.sh     # 66 case (R20 canonical, robustness, files-mode nghiêm + bước CI thật, R22 browser-guard, decisions.jsonl, che secret)
bash test-plan.sh      # 31 case: harness-plan (chấm rủi ro, dự án đã cài) + harness-replay
bash test-plan-files.sh # skill plan: check_files.py trên các repo git tạm
bash test-rules.sh     # rules-pull (kể cả verdict standard / with_local_overrides)
bash test-propose.sh   # rules-propose
bash test-usage.sh     # 44 case: thanh usage (lõi, vỏ Claude, vỏ Codex MCP, installer)
bash test-telemetry.sh # telemetry local: giá, quét transcript, khử trùng, báo cáo đa máy
bash test-doctor.sh    # chẩn đoán chỉ đọc, JSON và mã thoát
bash test-reflect.sh   # phản hồi bị động chỉ đọc trên audit, decisions và skill-hint log
bash test-skill-eval.sh # kiểm offline 0 token lõi Blind A/B skill-eval, 4 fixture, scrub_env, cache & mock E2E
bash test-skill-trigger.sh # kiểm offline 0 token cho bin/skill-trigger.py (bản thân công cụ đo thì gọi model thật; `--runs N` chạy lặp mỗi prompt và báo precision/recall theo skill)
bash test-skills.sh    # mọi skill: name khớp thư mục, có description, có trong NOTICE.md, checksum khớp
bash test-article-digest.sh  # kiểm trích dẫn, số liệu và đầu vào lỗi của article-digest
bash test-memory-preload.sh  # nạp sẵn nguyên văn 0 token từ self-docs/ và kiểm tra --check-fidelity
bash test-skill-promote.sh   # cổng promote skill (check / promote / history / rollback), snapshot & SHA256SUMS
```

## Không mang theo (đặc thù dự án gốc, không vendor-neutral)

- `~/.claude/harness` global engine + `install-harness.sh --global` — cơ chế global-shared riêng của bootstrap cũ (GH#51/council-038), không cần cho bộ minimal này.

## Tuỳ chọn tải từ mạng (opt-in, mặc định TẮT)

Không có gì tự tải/chạy mã từ xa. Chỉ bật khi bạn tự đặt env, trỏ tới nguồn bạn tin cậy:

- `REPO_RAW=<raw url>` — `install.sh --with-wiki` tải overstack.html/templates và có thể chạy `install-harness.sh --global` từ nguồn đó.
- `HARNESS_REMOTE_POLICY=<raw url policy.yaml>` — hook đầu phiên so policy với bản gốc.

## License

MIT — dùng, sửa, phân phối lại, kể cả biến thành sản phẩm của riêng bạn. Xem [LICENSE](LICENSE).

Ngoại lệ: các skill trong `skills/` giữ giấy phép của tác giả gốc (MIT / Apache-2.0) — xem [skills/NOTICE.md](skills/NOTICE.md).
