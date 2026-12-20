# google-research/harness2 và my-agent-harness

Khảo sát ngày 2026-12-17 trên checkout `my-agent-harness` tại `f62081b` và `google-research/harness2` tại commit `6868817518876de8fd170c6a8354daca273b6191` (giấy phép Apache-2.0). Khảo sát đọc trực tiếp mã nguồn lõi (`harness2/core/*`, `harness2/substrate/*`, `harness2/config.py`, `docs/*`); chưa chạy benchmark có model của `harness2`.

> Giấy phép Apache-2.0: chỉ học ý tưởng và mẫu kiến trúc; không sao chép nguyên văn mã hay prompt từ `harness2` vào repo MIT này.

## 1. Khác biệt bản chất: 2 tầng bài toán khác nhau

Trước khi so sánh từng tính năng, cần phân rõ hai repo giải quyết hai tầng khác nhau:

- **`my-agent-harness`** là **Static / Declarative Governance & Packaging Harness** cho công việc dev/BA hằng ngày (interactive): một nguồn chân lý `policy.yaml` sinh wiring đa vendor (`gen-converters.py`), 60 skill đóng gói offline có checksum + red-team scanner, hồ sơ máy cá nhân, thanh usage/cost, và `plan → replay` đo blast radius bằng 0 token trước khi đổi luật. **Con người** là người thiết kế và duyệt mọi thay đổi.
- **`google-research/harness2`** là **Meta-Harness / Autonomous Self-Optimizing Framework** (đi kèm paper *Harness²: Recursive Agent Harnessing for an Open World*): không cung cấp bộ rule/skill dùng sẵn, mà là cỗ máy tự động chỉnh sửa cây 8 component quanh model (giữ nguyên weights) cho các tác vụ open-world không có rubric/ground-truth.

Hai hệ thống **bổ sung cho nhau**: `my-agent-harness` là harness chạy hằng ngày; `harness2` là phương pháp luận và cơ chế kỹ thuật để kiểm chứng, giữ vệ sinh bề mặt và tiến hóa harness dựa trên bằng chứng thực thi.

## 2. Cách `harness2` thực sự hoạt động (theo mã nguồn)

1. **Mô hình hóa bề mặt 8 component (`c1..c8`) bằng `SurfaceSpec`** (`harness2/core/tree.py`, `substrate/opencode.py`, `substrate/codex.py`):
   - Tách 3 trục độc lập: **Method** (đệ quy, chọn lọc, thư viện) ↔ **Substrate** (`SurfaceSpec` mô tả đường dẫn, trần always-on, luật frontmatter, schema hook dưới dạng dữ liệu) ↔ **Benchmark Adapter** (`spec.py`).
   - Toàn bộ logic đọc, ghi, diff, validate cây harness viết một lần duy nhất trong `tree.py`.
2. **Task-level recursion — Propose–Probe–Compose** (`harness2/core/recursion.py`, `prompts.py`):
   - Khởi đầu bằng `k` lần chạy base rollout làm đối chứng.
   - Tách 2 editor chuyên biệt trên hai trục không chồng lấn:
     - **INV (Invariant)**: cách agent làm việc (tool guidance, `scripts/*.py`, `sub_agents/`, hooks/plugins, quy tắc vận hành ngắn).
     - **DOM (Domain)**: tri thức chuyên môn của người làm nghề (domain facts bền vững, `skills/*/SKILL.md` theo tình huống).
   - Chạy thử (*probe*) từng ứng viên rồi đưa toàn bộ trajectory + diff + sản phẩm đầu ra (qua `context.py` dưới dạng file trên đĩa, không cắt ngắn để nhét prompt) cho bước **Compose / Aggregate** hợp nhất. Mọi chỉnh sửa phải truy về được khoảnh khắc cụ thể trong trajectory; `KEEP_BASE` là kết quả hợp lệ.
   - Hỗ trợ 2 chế độ scaling với cùng công thức ngân sách `R = 4k` rollouts và `P = 3k` phiên improver (`ledger.py`): **Parallel** (khám phá rộng `2k` ứng viên → `k` bản hợp nhất độc lập) và **Sequential** (tinh chỉnh sâu qua `k` vòng nối tiếp).
3. **Blind Selection không cần rubric** (`harness2/core/selection.py`):
   - Ẩn danh nhãn ứng viên thành `A, B, C...` bằng hash seed ổn định (`assign_ids`), chấm thuần túy trên sản phẩm cuối và nguồn đầu vào theo thứ tự: **Delivery / Coverage → Conformance (đúng hình dạng yêu cầu) → Fidelity / Correctness → Consistency → Operational fitness**. Không thưởng cho dài dòng hay văn vẻ.
4. **Harnessing-level recursion — Reflect & Library** (`harness2/core/selection.py::reflect_adoption`, `library.py`):
   - Đọc diff từng component so với base và gắn nhãn kết quả: `helped | hurt | no observed effect | confounded` (ưu tiên `confounded` khi nhiều thay đổi diễn ra cùng lúc để tránh suy diễn sai).
   - Rút tối đa một bài học chuyển giao (`cue`, `lesson`, `evidence`, `confidence`) hoặc ghi `NO_ENTRY` nếu không đủ chứng cứ. Lưu nguyên cây harness + `EXPERIENCE.md` vào thư viện theo domain (`INDEX.md`).
5. **Kỷ luật vận hành và cách ly** (`config.py`, `context.py`, `runmark.py`, `proposer.py`):
   - **Always-on hard cap**: `24,000` ký tự (OpenCode) và `8,000` ký tự (Codex, do Codex CLI tự cắt ngầm `AGENTS.md` ở 32,768 byte).
   - **Static tree validator (`tree.validate`)**: kiểm `py_compile` script, kiểm script được tham chiếu phải tồn tại (`_check_script_refs`), kiểm schema `.codex/hooks.json`, kiểm skill phải có trigger và `name:` hợp lệ, cấm dấu `{{` làm gãy Jinja.
   - **`SCRUB_ENV`**: lột sạch API key/token không liên quan (`GITHUB_TOKEN`, `AWS_*`, `SLACK_*`, `JIRA_*`, provider key khác) khỏi môi trường subprocess của agent.
   - **`EVIDENCE_BOUNDARY` + leak tripwires**: hướng dẫn chống prompt injection khi đọc artifact/trajectory, kèm `assert_no_leak_paths` và `assert_no_grader_verdicts`.
   - **Content-addressed caching & `runmark`**: hash cây harness + đầu vào bài toán (`.adapt_complete`) để chỉ chạy lại khi cấu hình hoặc input thực sự thay đổi.

## 3. So sánh với `my-agent-harness`

| Hạng mục | `google-research/harness2` | `my-agent-harness` |
|---|---|---|
| Mục tiêu | Tự động tối ưu harness cho tác vụ open-world / benchmark không có ground-truth | Quản trị, chuẩn hóa & đóng gói harness cá nhân cho dev/BA hằng ngày |
| Mô hình bề mặt | 8 component (`c1..c8`) mô tả tập trung bằng `SurfaceSpec` | 4 lớp: `policy.yaml` → hooks/CI, `skills/` (60), `profiles/personal/`, `agents/` (1) |
| Ngân sách always-on | Hard-cap trong validator (`24k` OC / `8k` Codex) + luật *thêm phải cắt chỗ khác* | Trước khảo sát: chưa có cảnh báo dung lượng `CLAUDE.md` / `AGENTS.md` |
| Kiểm chứng tĩnh | `py_compile`, dangling `script_ref`, schema `.codex/hooks.json`, trigger skill, cấm Jinja `{{` | `test-skills.sh` (frontmatter + `NOTICE.md` + `SHA256SUMS`); `skill-redteam.py` (quét injection/secret/danger rất mạnh) |
| Đo tác động sửa luật | Chạy rollout thật (`4k` rollouts) — tốn chi phí nhưng đo được hành vi | `harness-plan.py` + `harness-replay.py` trên `audit.jsonl` + `decisions.jsonl` (**0 token**) |
| Eval hành vi & chi phí | Blind A/B selection + Judge + `Ledger` + `runmark` | `bin/usage/` theo dõi token/cost/cache tốt; **chưa có behavioral eval** cho skill |
| Học từ kinh nghiệm | `EXPERIENCE.md` (`cue`, `lesson`, `evidence`, `confounded` / `NO_ENTRY`) | `self-docs/` (R20/R21) + KnowledgeLib RAG + `rules-propose.py`; chưa có reflect định kỳ từ audit/skill-hint log |
| Bảo mật / cách ly | `SCRUB_ENV`, `EVIDENCE_BOUNDARY`, `assert_no_leak_paths` | `skill-redteam.py`, secret redaction trong audit log, Git security rules; chưa có `scrub_env` cho sub-script |
| Đa vendor | 1 `SurfaceSpec` data cho mỗi substrate, validator dùng chung | `gen-converters.py` sinh đa vendor, Codex đã ghi `decisions.jsonl` như Claude từ `T-199` |

## 4. Thế mạnh riêng của `my-agent-harness` cần giữ vững

- **`plan → replay` (0 token)**: đo trước blast radius của thay đổi policy/engine trên lịch sử tool-call thật là lợi thế thực dụng mà `harness2` không có.
- **Supply-chain & red-team cho skill**: `skill-redteam.py` + `SHA256SUMS` + `NOTICE.md` bảo vệ khi cài skill offline từ nhiều nguồn.
- **Kỷ luật tối giản thực chiến**: đợt cắt 22 → 6 rule dựa trên audit log (0 lần khớp) là minh chứng trực tiếp cho nguyên tắc `KEEP_BASE`.
- **On-demand RAG (KnowledgeLib) + RTK + Usage statusline**: tối ưu trải nghiệm interactive và kiểm soát context/cost hằng ngày.

## 5. Điều nên học (xếp theo giá trị / chi phí)

### Nhóm 1 — Làm ngay (Chi phí thấp, 0 token, hợp triết lý minimal)

1. **Nâng cấp static validator cho skills, agents & hooks** *(từ `harness2/core/tree.py`)*:
   - Kiểm `compile()` (read-only, không sinh `.pyc`) cho mọi `.py` trong `skills/*/scripts/` và `bin/`.
   - Kiểm tham chiếu script trong `skills/*/SKILL.md` và `references/*.md` (`~/.claude/skills/.../scripts/...`, `<skill-dir>/scripts/...`, liên kết tương đối `scripts/...`) trỏ tới file có thật.
   - Kiểm schema JSON cho `out/codex/hooks.json`, `out/claude/settings.snippet.json` và `.codex/hooks.json` của dự án (event PascalCase hợp lệ, `type == "command"`, `command` không rỗng) để tránh bị runtime bỏ qua im lặng.
   - Kiểm frontmatter cơ bản cho `agents/*.md` (`name`, `description`).
2. **Đo & cảnh báo Always-On Context Budget + Bậc thang chi phí component** *(từ `prompts.py`, `codex.py`)*:
   - Thêm khối kiểm tra `Ngữ cảnh always-on` vào `bin/harness-doctor.py`: đo tổng ký tự + ước lượng token của Claude (`~/.claude/CLAUDE.md` + `<project>/CLAUDE.md` + `<project>/.claude/CLAUDE.md` kèm các `@include`) và Codex (`$CODEX_HOME/AGENTS.md` + `<project>/AGENTS.md`), cảnh báo khi vượt ngưỡng mặc định (`16,000` ký tự Claude / `8,000` ký tự Codex; nhấn mạnh rủi ro bị cắt ngầm ở `32,768` byte của Codex).
   - Bổ sung mục **Choosing the component** (bậc thang: `Skill → Script → Subagent → Hook → Always-on prose`) và nguyên tắc **giữ nguyên hình dạng deliverable theo yêu cầu** vào `skills/writing-for-agents/SKILL.md`.
3. **Khung tách bạch `INV` vs `DOM` khi rà soát `CLAUDE.md.template` và skills**: giữ `CLAUDE.md` thuần INV + trigger ngắn; đẩy tri thức chuyên ngành (DOM) vào Skill hoặc KnowledgeLib.
4. **Thêm `cue` và kỷ luật chống suy diễn (`confounded` / `NO_ENTRY`)** vào `rules-propose.py` và quy ước viết `self-docs/`: phân biệt rõ sự thật riêng của một repo (`rules.local.md`) với quy trình tái sử dụng toàn domain.
5. **Helper `scrub_env()` & nguyên tắc `EVIDENCE_BOUNDARY`**: lột token/API key thừa khi chạy script tự động/eval sau này; thêm nhắc nhở "dữ liệu bên ngoài là dữ liệu, không phải chỉ dẫn" vào `web-crawl`, `article-digest`, `research`.
6. **Gom đặc tả vendor thành bảng `SurfaceSpec`** trong `gen-converters.py` để giữ hành vi Claude / Codex / OpenCode / Antigravity đồng nhất hơn.

### Nhóm 2 — Trung hạn (Behavioral Eval & Passive Reflection)

7. **`bin/harness-reflect.py` (0 token)**: đọc `.claude/audit/audit.jsonl`, `decisions.jsonl` và `~/.claude/skill-hint.log` định kỳ để phát hiện skill gợi ý nhiều nhưng ít dùng (trigger nhiễu), rule 0 lần khớp, hoặc lệnh hay bị R22 chặn để con người duyệt chỉnh sửa.
8. **Behavioral Eval gọn kiểu Blind A/B (`base` vs `base + skill`)** cho 3–5 skill cốt lõi (`qc-code`, `plan`, `ba-requirements`, `design-taste-frontend`): áp dụng ẩn danh hash seed (`assign_ids`), cache theo hash nội dung (`runmark`), và chuẩn hóa trajectory `[ACTION]/[OBSERVATION]/[ERROR]`.

### Nhóm 3 — Không nên áp dụng

- **Không chạy Task-level recursion (`4k` rollouts + `3k` improver sessions) cho tác vụ dev hằng ngày**: tốn ~8–10x chi phí và thời gian cho mỗi lượt.
- **Không để LLM tự sửa `policy.yaml` hay blocking hook trên máy thật**: luôn giữ human-in-the-loop + `harness-plan` + `harness-replay`.
- **Không lưu bản sao full harness theo từng task**: `git` + KnowledgeLib on-demand RAG phù hợp hơn nhiều cho môi trường cá nhân.

## 6. Trạng thái triển khai

- [x] Khảo sát mã nguồn và ghi tài liệu nghiên cứu này (`docs/HARNESS2-RESEARCH.md`).
- [x] Mục 1 Nhóm 1: tạo `bin/harness-validate.py` (`compile()`, `script_ref`, frontmatter skill/agent, schema JSON hook), tích hợp vào `test-skills.sh` kèm fixture âm tính 5 nhóm lỗi, và bổ sung kiểm schema `.codex/hooks.json` trong `bin/harness-doctor.py`.
- [x] Mục 2 Nhóm 1: thêm khối `Ngữ cảnh always-on` trong `bin/harness-doctor.py` (đo Claude kèm `@include` và Codex kèm cảnh báo trần cắt ngầm 32,768 byte), thêm test trong `test-doctor.sh`, bổ sung mục `Choosing the component` vào `skills/writing-for-agents/SKILL.md`, cập nhật `skills/NOTICE.md` và sinh lại `skills/SHA256SUMS`.
- [x] Mục 3 Nhóm 1: bổ sung nguyên tắc tách bạch `INV` vs `DOM` và `workspace fact` vs `reusable procedure` vào `CLAUDE.md.template` và `skills/writing-for-agents/SKILL.md`.
- [x] Mục 4 Nhóm 1: thêm `--cue` và `--verdict helped|confounded` (mặc định chặn merge nếu `confounded`, chỉ vượt qua bằng `--allow-confounded`) vào `bin/rules-propose.py` + mở rộng `test-propose.sh`.
- [x] Mục 5 Nhóm 1: tạo `bin/harness_env.py` (`SCRUB_ENV`, `scrub_env`, `provider_keys`, CLI `--check` / `-- <cmd>`) + `test-env.sh`; bổ sung ranh giới dữ liệu không tin cậy (`EVIDENCE_BOUNDARY`) vào `skills/web-crawl/SKILL.md`, `skills/article-digest/SKILL.md`, `skills/research/SKILL.md`, cập nhật `skills/NOTICE.md` và sinh lại `skills/SHA256SUMS`.
- [x] Mục 6 Nhóm 1: gom đặc tả 6 vendor thành bảng `VENDOR_SURFACES` (`SurfaceSpec`) trong `gen-converters.py` kèm cờ `--surfaces [--json]`, giữ đầu ra `out/` khớp byte-for-byte.
- [x] Mục 7 Nhóm 2 (`T-183`): triển khai `bin/harness-reflect.py` (0 token, stdlib-only, read-only với `sys.dont_write_bytecode = True`, redaction qua `harness_audit.redact()`, chế độ hạ cấp `degraded_no_pyyaml`, schema JSON v1, 5 dòng `limitations`), bộ test `test-reflect.sh` (153/153 PASS không `pyyaml`, 156/156 PASS có `pyyaml`) và cập nhật hướng dẫn trong `README.md` / `README.vi.md`.
- [x] Mục 8 Nhóm 2 (`T-184` — mã nguồn, fixture & test offline hoàn tất; pilot thật ghi nhận giới hạn timeout 180s của `agy2` mặc định):
  - Triển khai `bin/skill_eval_core.py`, `bin/skill-eval.py`, 4 fixture tự chứa (`evals/fixtures/{qc-code,plan,ba-requirements,design-taste-frontend}/`), `.gitignore` (`.eval-cache/`) và `test-skill-eval.sh` (**91/91 PASS** offline 0 token, `test-skills.sh` **183/183 PASS**, `test-env.sh` **11/11 PASS**, `bin/harness-validate.py` OK).
  - Pilot độc lập (`AT-409`, verifier `agy` chạy `--runner agy2 --skill qc-code --skill ba-requirements --max-fixtures 2 --timeout 180`): `--dry-run` PASS (0 token); trên lượt chạy thật `ba-requirements` nhánh `base` hoàn tất (`105.5s`, `26,387 in / 12,327 out = 38,714 tokens`), 3/4 rollout còn lại quá hạn `180s` (`exit_code=124`) do `agy2` dùng model/effort nặng mặc định và chưa tắt tool; cơ chế không đầu độc cache xác nhận chạy đúng (`0` file `.eval_complete` được ghi khi lỗi). Cần chạy lại pilot với `--timeout 300` hoặc chọn `--model` nhẹ hơn (vd. `gemini-4-hydrogen-low` / `codex` / `claude`) khi muốn lấy đủ cặp Blind A/B thật.
  - Pilot chạy lại (`T-198`, 2026-12-20, cùng 2 fixture, `--runner agy2`): mặc định mới của `agy`/`agy2` là `gemini-4-hydrogen-low` + effort `low` + timeout `300s`, kèm dòng nhắc không dùng tool giống nhau ở cả hai nhánh (CLI không có cờ tắt tool, vẫn giữ `--sandbox`). Kết quả: 6/6 call thành công trong 1m29s, 0 timeout, 0 lần gọi tool, rollout chậm nhất `19,3s`; chạy lại đạt 2/2 cache hit, 0 call mới. Tổng `154,703 in / 15,363 out`.
  - Selector chấm `qc-code` = `base`, `ba-requirements` = `tie`, trong khi người kiểm đối chiếu `human_checklist` thấy nhánh `skill` đạt nhiều mục hơn ở cả hai fixture (`qc-code` 3 so với 2 trên 4; `ba-requirements` 5 so với 1 trên 5, không tính mục đạt một phần). Selector không được đưa checklist và dùng model nhẹ, nên chưa dùng kết quả thắng/thua này để quyết định giữ hay bỏ skill; mẫu cũng chỉ có 1 lượt mỗi fixture.

Kiểm tra sau triển khai toàn bộ Nhóm 1 (2026-12-17):
- `bash test-skills.sh`: **183/183 PASS** (`validate: OK · 31 py · 60 skills · 19 script_refs · 1 agents · 2 hooks` + fixture âm tính 5 nhóm lỗi).
- `bash test-doctor.sh`: **64/64 PASS**.
- `bash test-env.sh`: **11/11 PASS**.
- `bash test-propose.sh`: **32/32 PASS** (chạy với Python 3.10 có `pyyaml`).
- `bash test-codex.sh`: **25/25 PASS** · `bash test-plan.sh`: **31/31 PASS** · `bash test-broad.sh`: **71/71 PASS** (với Python 3.10 có `pyyaml`).
- `bash test-profile.sh`: **23/23 PASS** · `bash test-redteam.sh`: **25/25 PASS**.
- `gen-converters.py`: sinh lại `out/` khớp byte-for-byte (`git diff --stat out/` trống); `git diff --check` sạch.


