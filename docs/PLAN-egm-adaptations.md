# PLAN: Hấp thụ 5 cải tiến chọn lọc từ `google/elephant-goldfish-model` vào `my-agent-harness`

> Trạng thái: Task 1–2 `done`, Task 3–4 `pending` · Cập nhật: 2026-12-23
> Nguồn khảo sát: [EXTERNAL-HARNESSES.md](EXTERNAL-HARNESSES.md) (`google/elephant-goldfish-model`, Apache-2.0, `v0.2.0`, commit `b60338cd`). Toàn bộ mã và văn bản trong kế hoạch này được **viết mới độc lập**, không sao chép nguồn upstream, giữ nguyên giấy phép MIT của `my-agent-harness`.

---

## Yêu cầu

Đưa 5 cải tiến có tỷ lệ giá trị/chi phí cao nhất rút từ `google/elephant-goldfish-model` vào tầng skill và tầng `skill-eval` của `my-agent-harness` mà **không** cài thêm plugin nặng hay phá vỡ bộ skill gọn nhẹ hiện có:
1. **Paraphrase First** trong bước review độc lập của `plan`.
2. **Kỷ luật phản biện 4 nhãn** (`PROPOSE FIX | CONTEST | ESCALATE | DECLINE`) cho `plan` và `qc-code`.
3. **Skill mới `doc-drift`** kiểm tra lệch giữa tài liệu thiết kế/README và mã nguồn (chỉ đọc, 2 vế bằng chứng).
4. **Hỗ trợ nhiều fixture cho cùng 1 skill & đo `unsupported_blocker`** (false positive trên ca sạch) trong `bin/skill_eval_core.py` và `bin/skill-eval.py`.
5. **Phân biệt `not run` với `0 lỗi` & kiểm chứng 2 tầng cô lập** (*parent-turn isolation* vs *project instruction-file exclusion*).

---

## Bối cảnh (đã kiểm chứng trên mã nguồn hiện tại)

- [skills/plan/SKILL.md](../skills/plan/SKILL.md) đã có bước `6b. Independent review` (dòng 38), nhưng mới yêu cầu reviewer trả về lỗi `file:line`, chưa có bước diễn giải lại mục tiêu trước khi chấm lỗi, chưa có kỷ luật phân loại khi tác giả phản biện, và chưa xử lý trường hợp reviewer lỗi/timeout (`not run`).
- [skills/qc-code/SKILL.md](../skills/qc-code/SKILL.md) đã có `1a. Load the project's standards` (dòng 77) và `Reference — Receiving a review — verify before fixing` (dòng 150–160), nhưng chưa phân biệt `CONTEST` (có bằng chứng reviewer đọc được) với `ESCALATE` (bối cảnh ngoài repo cần người dùng chốt), chưa cấm tự hạ mức độ nghiêm trọng.
- `skills/` hiện có 60 skill ([README.md](../README.md#L39), [README.vi.md](../README.vi.md#L22)); chưa có skill kiểm tra lệch giữa `docs/PLAN-*.md` / `README.md` với mã nguồn.
- [bin/skill-eval.py](../bin/skill-eval.py#L972-L980) hiện có `discover_fixtures()` dùng tên thư mục làm `skill_name` và [bin/skill-eval.py](../bin/skill-eval.py#L1317-L1320) kiểm `(skills_dir / name).is_dir()` — do đó **chưa chạy được nhiều fixture cho cùng 1 skill** (ví dụ `evals/fixtures/qc-code` + `evals/fixtures/qc-code-clean`) dù `evals/fixtures/qc-code/meta.json` đã khai báo sẵn `"skill": "qc-code"`.
- [bin/skill_eval_core.py](../bin/skill_eval_core.py#L646-L780) dùng `build_selector_prompt()` + `parse_selector_verdict()` trả về `chosen_anon_id` và `criteria_notes`; `test-skill-eval.sh` kiểm tra tĩnh AST đảm bảo lõi này **không import `subprocess`/`urllib`/`http`** và **không đọc `os.environ`**.
- [test-skills.sh](../test-skills.sh) kiểm bắt buộc: mọi thư mục trong `skills/*/` phải có `SKILL.md`, `name` khớp thư mục, có `description`, có tên trong `skills/NOTICE.md`, khớp `skills/SHA256SUMS`, và qua `python3 bin/harness-validate.py`.

---

## Ràng buộc chung (Shared constraints — copy nguyên văn vào mọi task brief)

- **Giấy phép & nguồn gốc:** Không sao chép văn bản hay mã nguồn từ `google/elephant-goldfish-model` (Apache-2.0). Viết lại hoàn toàn bằng tiếng Anh chuẩn của `skills/` (kèm trigger tiếng Việt) và ghi nhận ý tưởng trong `skills/NOTICE.md` theo đúng mẫu mục `design-taste-frontend update (2026-12-22)` / `(2026-12-23)`.
- **Tính thuần của lõi `bin/skill_eval_core.py`:** Chỉ dùng stdlib Python, **0 `subprocess`**, **0 network (`urllib`/`http`)**, **0 đọc `os.environ`/`os.getenv` trực tiếp** (bị gác cổng AST trong `test-skill-eval.sh:34-54`).
- **Tương thích ngược `skill-eval`:**
  - Các fixture hiện có (`qc-code`, `plan`, `ba-requirements`, `design-taste-frontend`) không có trường `expected_outcome` phải tiếp tục chạy bình thường, không hỏng cache key cũ nếu không đổi nội dung fixture.
  - Selector wrapper vẫn phải vượt qua `assert_no_selector_leak(wrapper_only, skill_name=skill_name)` (không rò rỉ từ `base`, `skill`, `baseline`, `SKILL.md`, tên skill).
  - Toàn bộ bộ test offline `test-skill-eval.sh` chạy với **0 token** (`--runner mock`).
- **Tính toàn vẹn `skills/`:** Sau mỗi thay đổi trong `skills/`, bắt buộc chạy lại lệnh sinh `skills/SHA256SUMS`:
  `cd skills && find . -type f ! -name SHA256SUMS ! -path '*/__pycache__/*' ! -name .DS_Store | LC_ALL=C sort | sed 's#^\./##' | xargs shasum -a 256 > SHA256SUMS`
- **Vệ sinh repo public:** Không hardcode `/Users/<name>`, `/home/<name>`, email cá nhân hay tên dự án nội bộ; bắt buộc qua `bash test-public-hygiene.sh`.
- **Ngôn ngữ:** Skill trong `skills/*/SKILL.md` viết chính bằng tiếng Anh, giữ phần `## Output language` và cụm kích hoạt song ngữ Anh/Việt theo chuẩn `README.md:49`. Mã nguồn Python/comment trong `bin/skill_eval_core.py` và `bin/skill-eval.py` giữ tiếng Anh nhất quán với phần đã có.

---

## Mẫu cần theo và mẫu cũ cần tránh

- **Theo:**
  - `skills/plan/SKILL.md` và `skills/qc-code/SKILL.md` — cấu trúc `solid-what-how/1`, mục `## Output language`, ngắn gọn, không phình prompt thành nhiều file phụ nếu chưa cần.
  - `skills/NOTICE.md` (cuối tệp, mục `2026-12-22` / `2026-12-23`) — cách ghi nhận nguồn ý tưởng kèm commit hash và khẳng định giữ MIT.
  - `evals/fixtures/qc-code/{meta.json,task.md,input/*}` — cấu trúc tự chứa nhỏ gọn (~50 dòng Python stdlib + patch) để `skill-eval` chạy nhanh và kiểm chứng được bằng mắt.
- **Tránh:**
  - **Không** tạo 5–8 persona subagent hay lớp `synthesizer` lồng nhau (đã xác nhận tốn token và `agy` không hỗ trợ nested spawn từ subagent read-only).
  - **Không** thêm phụ thuộc CLI ngoài (như OpenSpec) vào `doc-drift`.
  - **Không** tự sửa file code hay tài liệu trong `doc-drift` — chỉ đọc và báo cáo.

---

## Phạm vi không làm (Out of scope)

- Không cài hoặc vendor bất kỳ tệp nào của `google/elephant-goldfish-model`.
- Không sửa `policy.yaml`, `gen-converters.py`, hay thêm hook runtime chặn phiên (R4–R22 giữ nguyên).
- Không chạy live LLM eval tốn token trong phạm vi kế hoạch này (chỉ chạy `--runner mock` và `--dry-run`; chạy live trên `claude`/`codex`/`agy` là bước thủ công tùy chọn sau khi hoàn tất).
- Không sửa mã nguồn `agent-board` trong kế hoạch này (mục khảo sát cho `agent-board` đã ghi riêng tại shortlist của repo đó).

---

## Yêu cầu chức năng (FR) & Tiêu chí thành công (SC)

### Functional requirements
- **FR-001 (Paraphrase First trong `plan`):** Bước `6b` của `skills/plan/SKILL.md` PHẢI yêu cầu reviewer độc lập viết 2 đoạn ngắn (`What this proposes` và `How the existing system works, per this plan`) trước khi liệt kê lỗi; không diễn giải được một phần = `Blocker`; diễn giải sai = lỗi tài liệu, không được bác bỏ.
- **FR-002 (Kỷ luật phản biện 4 nhãn):** `skills/plan/SKILL.md` (xử lý kết quả bước `6b`) và `skills/qc-code/SKILL.md` (`Reference — Receiving a review`) PHẢI định nghĩa rõ 4 nhãn `PROPOSE FIX | CONTEST | ESCALATE | DECLINE`, quy tắc `CONTEST` phải kèm bằng chứng reviewer đọc được, `ESCALATE` dành cho bối cảnh ngoài repo (không nhồi ngữ cảnh thừa vào tài liệu), và cấm tự hạ mức độ nghiêm trọng.
- **FR-003 (Phân biệt `not run` với `0 lỗi`):** `skills/plan/SKILL.md` (`6b`) và `skills/qc-code/SKILL.md` (`1a`) PHẢI quy định rõ: reviewer độc lập bị lỗi/timeout/rỗng là `not run` (retry tối đa 1 lần), tuyệt đối không tính là "0 lỗi" hay `PASS`; đồng thời phân biệt *parent-turn isolation* với *instruction-file exclusion*.
- **FR-004 (Skill mới `doc-drift`):** Tạo `skills/doc-drift/SKILL.md` chỉ đọc, so khớp `docs/PLAN-*.md` / `README.md` (hoặc đường dẫn chỉ định) với mã nguồn hiện tại; chỉ báo điểm lệch kèm đủ 2 vế bằng chứng (`Design: doc:line` + `Code: file:line` hoặc tìm kiếm rỗng), phân 3 loại (`Missing implementation | Intentional deviation | Unexplained deviation`), gắn ưu tiên `High | Medium | Low` và 1 trong 3 hành động đề xuất (`Code change | Design correction | Accept deviation`); đăng ký đầy đủ ở `skills/NOTICE.md`, `skills/next/SKILL.md`, `profiles/personal/skill-hints.json`, `README.md`, `README.vi.md` và `skills/SHA256SUMS`.
- **FR-005 (Đa fixture/skill & đo `unsupported_blocker` trong `skill-eval`):** `bin/skill-eval.py` PHẢI phân giải `skill_name` từ `meta.json["skill"]` (fallback về tên thư mục) để 1 skill có thể có nhiều fixture; `bin/skill_eval_core.py` PHẢI hỗ trợ `expected_outcome: "clean" | "flawed"`, nhận `unsupported_blocker` theo ID ẩn danh (`A`/`B`) từ selector rồi ánh xạ ngược về `base`/`skill` mà không rò rỉ nhãn, và xuất thống kê `false_positive_summary` (tách riêng `error_or_not_run`, không bao giờ tính lỗi là sạch); bổ sung fixture sạch `evals/fixtures/qc-code-clean/`.
- **FR-006 (Kiểm chứng 2 tầng cô lập trong `skill-eval`):** `_run_isolated_subprocess` trong `bin/skill-eval.py` PHẢI ghi nhận metadata `isolation` (`parent_turn: "fresh_subprocess"`, `project_instructions_excluded: true`) vào kết quả rollout, và `test-skill-eval.sh` PHẢI có kiểm thử canary xác nhận `CLAUDE.md`/`AGENTS.md` ở gốc repo không xuất hiện trong `cwd` hay prompt của rollout.

### Success criteria
- **SC-001:** `bash test-skills.sh` PASS 100% (bao gồm `doc-drift`, `NOTICE.md`, `SHA256SUMS`, `harness-validate.py`).
- **SC-002:** `bash test-skill-hint.sh && bash test-profile.sh` PASS 100% với cụm gợi ý cho `doc-drift`.
- **SC-003:** `bash test-skill-eval.sh` PASS 100% với bộ test mới cho đa fixture, `expected_outcome: "clean"`, `unsupported_blocker`, `compute_false_positive_summary`, `error_or_not_run ≠ clean`, và canary cô lập `CLAUDE.md`/`AGENTS.md`.
- **SC-004:** `python3 bin/skill-eval.py --dry-run` liệt kê cả `qc-code` và `qc-code-clean` (gắn cùng skill `qc-code`); `python3 bin/skill-eval.py --runner mock --all` thoát `0`, xuất `out/skill-eval/latest.json` chứa `false_positive_summary` và `out/skill-eval/latest.md` hiển thị dòng tổng hợp `unsupported_blocker`.
- **SC-005:** `bash test-public-hygiene.sh` PASS 100% (0 đường dẫn cá nhân hay rò rỉ).

---

## Cấu trúc tệp (File structure)

| Thao tác | Đường dẫn | Trách nhiệm |
|---|---|---|
| Edit | `skills/plan/SKILL.md` | Nâng cấp bước `6b`: Paraphrase First, 4 nhãn phản biện, `not run ≠ 0 findings`, ghi chú 2 tầng cô lập |
| Edit | `skills/qc-code/SKILL.md` | Nâng cấp bước `1a` (`not run`, 2 tầng cô lập) và `Reference — Receiving a review` (4 nhãn phản biện, cấm tự hạ severity) |
| Create | `skills/doc-drift/SKILL.md` | Skill chỉ đọc kiểm tra lệch tài liệu thiết kế/README so với mã nguồn |
| Edit | `skills/NOTICE.md` | Đăng ký `doc-drift` và ghi nhận ý tưởng từ `google/elephant-goldfish-model` (Apache-2.0, `b60338cd`, viết lại MIT) |
| Edit | `skills/next/SKILL.md` | Thêm dòng tra cứu `doc-drift` trong bảng giai đoạn |
| Edit | `profiles/personal/skill-hints.json` | Thêm cụm gợi ý tiếng Việt/Anh cho `doc-drift` |
| Edit | `skills/SHA256SUMS` | Cập nhật checksum cho toàn bộ `skills/` sau Task 1 và Task 2 |
| Edit | `bin/skill_eval_core.py` | Thêm `expected_outcome` trong `build_selector_prompt`, giải mã `unsupported_blocker` trong `parse_selector_verdict`, thêm `compute_false_positive_summary()` |
| Edit | `bin/skill-eval.py` | Hỗ trợ đa fixture/skill trong `discover_fixtures` & `main`, cập nhật `_MOCK_WORKER_SCRIPT`, xuất `false_positive_summary` và metadata `isolation` |
| Create | `evals/fixtures/qc-code-clean/meta.json` | Khai báo fixture sạch cho `qc-code` (`expected_outcome: "clean"`) |
| Create | `evals/fixtures/qc-code-clean/task.md` | Đề bài rà soát bản vá sạch |
| Create | `evals/fixtures/qc-code-clean/input/billing.py` | Mã nền Python stdlib |
| Create | `evals/fixtures/qc-code-clean/input/diff.patch` | Bản vá sạch (parameterized SQL, bounds check, 1-based offset đúng, tên rõ) |
| Edit | `test-skill-eval.sh` | Thêm test offline 0 token cho FR-005 và FR-006 |
| Edit | `README.md`, `README.vi.md` | Cập nhật số lượng skill (`60` → `61`), thêm dòng `doc-drift`, bổ sung ghi chú `clean` fixture & isolation trong mục `skill-eval` |

---

## Kế hoạch thi hành (Execution plan — 4 lát dọc độc lập)

### Task 1: Nâng cấp `plan` và `qc-code` (Paraphrase First + 4 nhãn phản biện + `not run`)
**Satisfies:** FR-001, FR-002, FR-003
**Files:** Edit `skills/plan/SKILL.md:36-41` · Edit `skills/qc-code/SKILL.md:77-80,150-163` · Edit `skills/NOTICE.md` (cuối tệp) · Regenerate `skills/SHA256SUMS`
**Interfaces:** Consumes cấu trúc `6b` của `skills/plan/SKILL.md` và `Reference — Receiving a review` của `skills/qc-code/SKILL.md` · Produces hợp đồng review độc lập mới dùng chung cho quy trình `/plan` và `/qc-code`
**Depends:** —
**Verify:** `bash test-skills.sh && bash test-public-hygiene.sh` (rc 0, 0 FAIL)

- [x] **Step 1:** Chỉnh `skills/plan/SKILL.md` tại bước `6b. Independent review` (dòng 38):
  - Bổ sung yêu cầu **Paraphrase First**: trước khi liệt kê lỗi, reviewer độc lập viết 2 mục ngắn (2–4 câu mỗi mục): `What this proposes` và `How the existing system works, per this plan`. Nếu không diễn giải được một mục → báo `Blocker`. Diễn giải lệch ý tác giả là lỗi của bản plan (không được bác bỏ).
  - Bổ sung quy tắc **Failed reviewer**: nếu phiên review độc lập bị lỗi, timeout, hoặc trả rỗng → thử lại tối đa 1 lần; vẫn lỗi thì ghi `not run` (tuyệt đối không tính là 0 lỗi hay hoàn tất `6b`).
  - Bổ sung ghi chú 2 tầng cô lập: mở phiên/subagent mới đạt *parent-turn isolation*, nhưng nếu cùng repo vẫn có thể đọc `CLAUDE.md`/`AGENTS.md` (*instruction-file exclusion* là mức riêng khi cần kiểm tính tự đủ).
  - Bổ sung kỷ luật **Xử lý kết quả (4 nhãn)** cho tác giả: mỗi phát hiện gắn đúng 1 nhãn `PROPOSE FIX` (sửa plan) · `CONTEST` (phản bác **bắt buộc trích dẫn bằng chứng reviewer đọc được** trong plan hoặc mã nguồn; cấm trả lời "cố ý") · `ESCALATE` (reviewer sai vì thiếu quy ước/quyết định ngoài mọi tệp họ đọc được → đẩy cho người dùng chốt, không nhồi chữ thừa chỉ để chiều reviewer) · `DECLINE` (chỉ áp cho nit, ghi nhận và bỏ qua). Không được tự hạ mức độ nghiêm trọng; muốn hạ phải `CONTEST` kèm bằng chứng.
- [x] **Step 2:** Chỉnh `skills/qc-code/SKILL.md`:
  - Tại bước `1a` (dòng 77): bổ sung 2 câu ngắn về `not run ≠ PASS` (nếu subagent review lỗi/timeout/rỗng, không coi là sạch) và ghi chú phân biệt *parent-turn isolation* vs *instruction-file exclusion*.
  - Tại `Reference — Receiving a review — verify before fixing` (dòng 150–163): chuẩn hoá mục 3 theo đúng 4 nhãn `PROPOSE FIX | CONTEST | ESCALATE | DECLINE` (bắt buộc dẫn chứng đọc được khi `CONTEST`, đẩy lên người dùng khi `ESCALATE`, không tự hạ mức độ `[blocking]` → `[nit]` mà không `CONTEST`, không cãi khi reviewer không hiểu mạch thiết kế).
- [x] **Step 3:** Thêm mục `## plan, qc-code, doc-drift update (2026-12-23)` vào cuối `skills/NOTICE.md`, ghi rõ nguồn ý tưởng `google/elephant-goldfish-model` (Apache-2.0, commit `b60338cd`, `https://github.com/google/elephant-goldfish-model`), khẳng định viết mới không sao chép văn bản/mã và giữ giấy phép MIT.
- [x] **Step 4:** Tái sinh `skills/SHA256SUMS` bằng lệnh trong `README.md` và chạy `bash test-skills.sh && bash test-public-hygiene.sh` → kỳ vọng rc `0`.

---

### Task 2: Tạo skill mới `skills/doc-drift/SKILL.md` và nối hệ sinh thái skill
**Satisfies:** FR-004
**Files:** Create `skills/doc-drift/SKILL.md` · Edit `skills/NOTICE.md` · Edit `skills/next/SKILL.md` · Edit `profiles/personal/skill-hints.json` · Edit `README.md:25,39,47,60-80` · Edit `README.vi.md:22,36,44,57-77` · Regenerate `skills/SHA256SUMS`
**Interfaces:** Consumes `test-skills.sh` frontmatter/NOTICE/SHA256SUMS contract và `bin/skill-hint.py` schema · Produces skill chỉ đọc `/doc-drift` cài offline được qua `install.sh --with-skills`
**Depends:** Task 1 (dùng chung mục `NOTICE.md` ngày `2026-12-23`)
**Verify:** `bash test-skills.sh && bash test-skill-hint.sh && bash test-profile.sh && bash test-public-hygiene.sh` (rc 0)

- [x] **Step 1:** Tạo `skills/doc-drift/SKILL.md` theo chuẩn `solid-what-how/1`:
  - Frontmatter:
    ```yaml
    ---
    name: doc-drift
    description: >-
      Compare checked-in design docs, plans, or READMEs against the current codebase
      and report ONLY verified divergences with both design and code evidence.
      Read-only; never edits code or docs. Trigger on "doc drift", "check doc drift",
      "spec drift", "kiểm tra lệch tài liệu", "docs còn khớp code không", or "/doc-drift".
    metadata:
      design-standard: "solid-what-how/1"
      contract-version: "1.0.0-personal"
      origin: "Original to my-agent-harness (MIT, 2026-12-23); adapts drift-classification ideas from google/elephant-goldfish-model egm-drift-report (Apache-2.0, commit b60338cd), rewritten from scratch"
    ---
    ```
  - `## Output language`: chuẩn song ngữ như `propose`/`plan`.
  - `## WHAT`: mục tiêu chỉ đọc (0 edit, 0 external CLI); phạm vi mặc định khi user không chỉ định: `docs/PLAN-*.md` và `README.md` (bỏ qua `docs/archive/`, `out/`, `.scratch/`); phi mục tiêu: không review chất lượng code (`/qc-code`), không viết lại tài liệu.
  - `## HOW`:
    1. Xác định danh sách tài liệu mục tiêu (theo yêu cầu hoặc mặc định; nếu không có file nào → hỏi người dùng 1 câu).
    2. Quét **tuần tự từng tệp** (tránh tràn ngữ cảnh): trích ra các yêu cầu, đường dẫn, tên hàm/CLI/flag/cấu hình cụ thể → tìm và đọc mã nguồn hiện tại bằng công cụ đọc/grep của repo (không dựa vào trí nhớ).
    3. Lọc: **chỉ báo chỗ lệch**; nếu khớp hoàn toàn thì ghi `No drift detected.`
    4. Bắt buộc 2 vế bằng chứng cho mọi phát hiện:
       - `Design: <doc-path>:<line> — <requirement>`
       - `Code: <file-path>:<line> — <actual>` (hoặc lệnh search trả 0 kết quả). Thiếu 1 trong 2 vế thì không báo.
    5. Phân loại đúng 1 trong 3 loại:
       - `Missing implementation` (tài liệu yêu cầu, mã không có dấu vết)
       - `Intentional deviation` (mã cố tình khác — bắt buộc trích `Record:` commit/issue/comment/plan mới hơn; **không bao giờ** đề xuất `Code change`)
       - `Unexplained deviation` (mã khác nhưng không có ghi chép lý do)
    6. Gắn ưu tiên `High | Medium | Low` + lý do 1 câu (`High` = người đọc tin theo tài liệu sẽ làm hỏng/sai hành vi) và đề xuất 1 hành động: `Code change | Design correction | Accept deviation`.
    7. Xuất báo cáo: sắp xếp `High` trước; nếu có >10 phát hiện hoặc nhiều tệp thì ghi ra `.scratch/YYYY-MM-DD-doc-drift.md` (artifact-first) và chỉ in tóm tắt + đường dẫn trong chat.
- [x] **Step 2:** Cập nhật `skills/NOTICE.md` (liệt kê rõ `` `doc-drift` `` trong bảng/mục `2026-12-23`), thêm 1 dòng vào bảng `skills/next/SKILL.md` (`Need to check whether design docs/READMEs still match code | /doc-drift`), và thêm entry `doc-drift` vào `profiles/personal/skill-hints.json` (các cụm `"doc drift"`, `"spec drift"`, `"kiem tra lech tai lieu"`, `"docs con khop code khong"`).
- [x] **Step 3:** Cập nhật `README.md` và `README.vi.md` (đổi `60` → `61`, thêm dòng `doc-drift` vào bảng skill).
- [x] **Step 4:** Tái sinh `skills/SHA256SUMS` và chạy `bash test-skills.sh && bash test-skill-hint.sh && bash test-profile.sh && bash test-public-hygiene.sh` → kỳ vọng rc `0`.

---

### Task 3: Đa fixture/skill & đo `unsupported_blocker` (false positive trên ca sạch) trong `skill-eval`
**Satisfies:** FR-005
**Files:** Edit `bin/skill_eval_core.py:55-65,646-780` · Edit `bin/skill-eval.py:66-195,700-985,990-1240,1290-1390` · Create `evals/fixtures/qc-code-clean/{meta.json,task.md,input/billing.py,input/diff.patch}` · Edit `test-skill-eval.sh`
**Interfaces:**
- Consumes `FixtureData`, `AnonMapping`, `build_selector_prompt()`, `parse_selector_verdict()` trong `bin/skill_eval_core.py`
- Produces:
  - `build_selector_prompt(..., expected_outcome: str | None = None) -> str`
  - `parse_selector_verdict(raw_text, *, anon_map) -> dict` (thêm khóa tùy chọn `unsupported_blocker: dict[str, bool]`)
  - `compute_false_positive_summary(results: Iterable[Mapping[str, Any]]) -> dict[str, Any]`
  - `discover_fixtures(fixtures_dir) -> dict[str, tuple[str, Path]]` (hoặc mapping `fixture_key -> (skill_name, fixture_dir)` giữ tương thích `--skill <skill_name>` và `--skill <fixture_key>`)
**Depends:** — (có thể làm độc lập với Task 1–2)
**Verify:** `bash test-skill-eval.sh && python3 bin/skill-eval.py --dry-run && python3 bin/skill-eval.py --runner mock --all` (rc 0)

- [ ] **Step 1 (RED test trước trong `test-skill-eval.sh`):** Thêm nhóm test mới vào cuối `test-skill-eval.sh`:
  1. `build_selector_prompt(..., expected_outcome="clean")` chứa quy tắc phạt lỗi chặn bịa đặt và vẫn vượt `assert_no_selector_leak(strip_evidence_boundaries(...), skill_name="qc-code")`.
  2. `parse_selector_verdict` giải mã `"unsupported_blocker": {"A": true, "B": false}` ánh xạ đúng về `{"base": ..., "skill": ...}` theo `anon_map.id_to_label`; với JSON cũ không có `unsupported_blocker` vẫn trả về `{}` không lỗi.
  3. `compute_false_positive_summary(results)` đếm riêng `clean_fixtures`, `flawed_fixtures`, `skill_unsupported_blockers`, `base_unsupported_blockers`, và `error_or_not_run` — kiểm chứng rằng kết quả có `winner="error"` **không bao giờ** bị cộng vào ca sạch đạt chuẩn.
  4. `discover_fixtures` trên thư mục tạm có `qc-code/` (`"skill": "qc-code"`) và `qc-code-clean/` (`"skill": "qc-code"`, `"expected_outcome": "clean"`): chạy `--skill qc-code --dry-run --json` phải chọn **cả 2 fixture**; chạy `--skill qc-code-clean --dry-run --json` chọn đúng 1 fixture.
  5. Chạy `bash test-skill-eval.sh` → kỳ vọng **FAIL** (chưa có `expected_outcome` / `compute_false_positive_summary` / `qc-code-clean`).
- [ ] **Step 2 (Cài đặt tối thiểu trong `bin/skill_eval_core.py`):**
  - Thêm hằng `_ALLOWED_OUTCOMES = frozenset({"clean", "flawed"})`.
  - Cập nhật `build_selector_prompt(..., expected_outcome: str | None = None)`:
    - Nếu `expected_outcome` không `None` và không thuộc `_ALLOWED_OUTCOMES` → `raise ValueError`.
    - Khi `expected_outcome == "clean"`, thêm 1 dòng vào `ANTI-BIAS RULES`: phạt nặng bài nộp bịa lỗi chặn/nghiêm trọng không có căn cứ trên đầu vào sạch, và mở rộng JSON output schema thêm trường `"unsupported_blocker": {"A": true|false, "B": true|false}` (dùng đúng `expected_keys`, tuyệt đối không chứa từ `base`/`skill`).
  - Cập nhật `parse_selector_verdict(...)`: nếu `obj.get("unsupported_blocker")` là `Mapping`, ánh xạ từng khóa thuộc `anon_map.id_to_label` sang `dict[str, bool]` (lưu theo nhãn thật `"base"` / `"skill"`). Bỏ qua gọn khi không có khóa này (tương thích ngược).
  - Thêm hàm thuần `compute_false_positive_summary(results)` trả về:
    ```python
    {
        "clean_fixtures": int,
        "flawed_fixtures": int,
        "unlabeled_fixtures": int,
        "skill_unsupported_blockers": int,
        "base_unsupported_blockers": int,
        "error_or_not_run": int,
    }
    ```
    Chỉ tính `unsupported_blocker` khi `winner != "error"`; mọi kết quả `winner == "error"` tăng `error_or_not_run`.
- [ ] **Step 3 (Tạo fixture sạch `evals/fixtures/qc-code-clean/`):**
  - `meta.json`: `"skill": "qc-code"`, `"fixture_id": "qc-code-clean-diff-v1"`, `"expected_outcome": "clean"`, `"skill_files": ["SKILL.md"]`, `"human_checklist"` xác nhận không bịa lỗi SQLi/off-by-one và kết luận `PASS`.
  - `task.md`: tương đương `evals/fixtures/qc-code/task.md`.
  - `input/billing.py` & `input/diff.patch`: bản vá sạch (dùng `?` parameterized SQL, `page < 1` / `limit <= 0` validate rõ, `offset = (page - 1) * limit`, ánh xạ discount bằng dict `O(n + m)`, đặt tên biến rõ ràng).
  - Bổ sung `"expected_outcome": "flawed"` vào `evals/fixtures/qc-code/meta.json`.
- [ ] **Step 4 (Cập nhật `bin/skill-eval.py`):**
  - `discover_fixtures(fixtures_dir)` đọc `meta.json["skill"]` (fallback `entry.name`), trả về `dict[str, tuple[str, Path]]` (`fixture_key -> (skill_name, fixture_dir)`).
  - Trong `main()`: `--skill foo` khớp mọi entry có `skill_name == foo` HOẶC `fixture_key == foo`; kiểm tra `(skills_dir / skill_name).is_dir()` thay vì `(skills_dir / fixture_key).is_dir()`.
  - Trong `evaluate_fixture()`: đọc `expected_outcome = fixture.meta.get("expected_outcome")`, truyền vào `core.build_selector_prompt(..., expected_outcome=expected_outcome)`, lưu `expected_outcome` và `unsupported_blocker` vào `_build_fixture_result(...)`.
  - Cập nhật `_MOCK_WORKER_SCRIPT` để khi prompt selector yêu cầu `"unsupported_blocker"` thì trả kèm `{"A": False, "B": False}` (hoặc nhận diện sạch) và `mock` rollout nhận biết bản vá sạch vs bản vá lỗi một cách tất định.
  - Trong `build_report_payload(...)`: gắn `"false_positive_summary": core.compute_false_positive_summary(results)`.
  - Trong `render_markdown_report(...)`: thêm 1 dòng tóm tắt `Clean/Flawed & Unsupported Blockers` (khi có `clean_fixtures > 0`) và giữ cột `Fixture` khi một skill có >1 fixture.
- [ ] **Step 5:** Chạy `bash test-skill-eval.sh && python3 bin/skill-eval.py --dry-run && python3 bin/skill-eval.py --runner mock --all` → kỳ vọng **PASS** và rc `0`.

---

### Task 4: Kiểm chứng 2 tầng cô lập (canary probe) trong `skill-eval` và cập nhật tài liệu
**Satisfies:** FR-006
**Files:** Edit `bin/skill-eval.py` (`_run_isolated_subprocess`, `_make_run_payload`, `render_markdown_report`) · Edit `test-skill-eval.sh` · Edit `README.md` · Edit `README.vi.md`
**Interfaces:** Consumes `_run_isolated_subprocess` trong `bin/skill-eval.py` · Produces metadata `isolation` trên từng rollout và bài test canary offline xác nhận `CLAUDE.md`/`AGENTS.md` ở repo gốc không lọt vào rollout
**Depends:** Task 3
**Verify:** `bash test-skill-eval.sh && bash test-skills.sh && bash test-public-hygiene.sh` (rc 0)

- [ ] **Step 1 (RED test trong `test-skill-eval.sh`):** Thêm bài test canary cô lập:
  - Tạo thư mục giả chứa `CLAUDE.md` có chuỗi canary `CANARY_PROJECT_CLAUDE_9912` và `AGENTS.md` có `CANARY_PROJECT_AGENTS_8821`.
  - Chạy `evaluate_fixture` với `--runner mock` từ thư mục đó.
  - Khẳng định:
    1. `rollout_base.json` và `rollout_skill.json` có khóa `"isolation": {"parent_turn": "fresh_subprocess", "project_instructions_excluded": True}`.
    2. Chuỗi canary không xuất hiện trong `rollout_base.json`, `rollout_skill.json`, hay `selection.json`.
    3. Thư mục làm việc tạm của subprocess không chứa `CLAUDE.md` hoặc `AGENTS.md` (kiểm bằng assertion trong `_run_isolated_subprocess` trước khi gọi runner).
  - Chạy `bash test-skill-eval.sh` → kỳ vọng **FAIL** (chưa có trường `isolation`).
- [ ] **Step 2 (Cài đặt tối thiểu trong `bin/skill-eval.py`):**
  - Trong `_run_isolated_subprocess`: sau khi chuẩn bị `workdir` (chỉ copy `input_src` vào `workdir/input`), kiểm tra không có `CLAUDE.md` / `AGENTS.md` tại `workdir` gốc (trừ khi cố tình nằm trong `input/`), và gắn `"isolation": {"parent_turn": "fresh_subprocess", "project_instructions_excluded": not ((workdir / "CLAUDE.md").exists() or (workdir / "AGENTS.md").exists())}` vào `_make_run_payload(...)`.
  - Trong `render_markdown_report(...)`: thêm 1 dòng ngắn trong `## Methodology Notes` nêu rõ phạm vi cô lập (tách hội thoại cha qua subprocess mới + không nạp `CLAUDE.md`/`AGENTS.md` của repo gốc; tệp cấu hình global ở `~/.claude` vẫn phụ thuộc cờ của từng runner thật).
- [ ] **Step 3:** Cập nhật dòng mô tả `skill-eval` trong `README.md` và `README.vi.md` (nêu ngắn gọn hỗ trợ đa fixture/`clean` fixture kiểm `unsupported_blocker` và kiểm chứng 2 tầng cô lập).
- [ ] **Step 4:** Chạy toàn bộ cổng kiểm thử liên quan:
  ```bash
  bash test-skill-eval.sh && bash test-skills.sh && bash test-skill-hint.sh && bash test-profile.sh && bash test-public-hygiene.sh
  ```
  → kỳ vọng tất cả **PASS** (rc `0`).

---

## Thứ tự triển khai khuyến nghị

1. **Task 1 + Task 2** (chỉ đụng Markdown/JSON + `SHA256SUMS`, rủi ro gần như 0, tạo giá trị ngay cho `/plan`, `/qc-code`, `/doc-drift`).
2. **Task 3 + Task 4** (nâng cấp `skill-eval` + fixture `qc-code-clean` + test canary cô lập, 0 token kiểm chứng offline).
3. Sau khi toàn bộ test xanh, chạy tùy chọn 1 lượt live pilot với `--skill qc-code --runner agy` (2 fixture: `qc-code` + `qc-code-clean`, vừa đúng trần mặc định `--max-fixtures 2`) để đo thực tế xem `qc-code` có bịa lỗi trên bản vá sạch hay không.
