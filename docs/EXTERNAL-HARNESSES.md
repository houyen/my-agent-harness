# So sánh với các harness mã nguồn mở khác

Ngày khảo sát: 2026-11-28. Số liệu lấy từ GitHub API (`gh api repos/<repo>`) và README của từng repo.
Tiêu chí chọn (theo `AGENTS.md`): nhiều sao (ngưỡng 5.000), còn cập nhật, có giấy phép rõ.
Mục "Chưa xác minh" ở cuối liệt kê những gì tôi chưa đọc, đừng coi là kết luận.

## Repo đã đọc README

| Repo | Sao | Giấy phép | Push gần nhất | Bản phát hành mới nhất | Issue mở |
|---|---|---|---|---|---|
| obra/superpowers | 328.742 | MIT | 2026-11-28 | v7.0.2 (2026-11-03) | 377 |
| affaan-m/ECC | 312.175 | MIT | 2026-11-23 | v2.2.3 (2026-10-01) | 244 |
| addyosmani/agent-skills | 120.885 | MIT | 2026-11-24 | 0.6.18 (2026-11-24) | 119 |
| mindfold-ai/Trellis | 15.200 | **AGPL-3.0** | 2026-09-29 | không có release GitHub (phát hành qua npm) | 92 |

## Cách họ làm

**superpowers** (phương pháp luận dạng skill)
- Skill tự kích hoạt từ chỉ dẫn khởi động (`using-superpowers`), người dùng không phải gõ lệnh.
- Dòng làm việc: brainstorm → spec (trình từng đoạn ngắn) → kế hoạch cho "kỹ sư junior không có ngữ cảnh" → `subagent-driven-development` với duyệt hai tầng (đúng spec, rồi chất lượng code).
- Triết lý: TDD, quy trình hơn đoán mò, giảm độ phức tạp, bằng chứng hơn lời khẳng định.
- Phân phối: plugin marketplace và cài riêng cho từng harness (Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Copilot CLI... hơn 15 mục trong README).

**ECC** ("hệ điều hành cho agent harness")
- Tách bạch 5 thứ để không nhồi context: Skills (nạp khi cần), Agents (worker có phạm vi và quyền công cụ riêng), Rules (luôn nạp nên cài có chọn lọc), Hooks (chạy ngoài context của model), Instincts (mẫu học từ phiên thật, có điểm tin cậy).
- Có profile cài đặt `minimal` bỏ hẳn `hooks-runtime`, cho ai muốn ít context và không hook.
- "Memory Vault": một định dạng Markdown cục bộ (`.ecc/memory/`) để bàn giao ngữ cảnh giữa các harness (Claude, Codex, Hermes...).
- Lưu ý chính README ghi: mỗi harness chỉ chọn một đường cài, tránh cài chồng.

**addyosmani/agent-skills** (kỹ năng theo vòng đời)
- 10 lệnh gạch theo vòng đời: `/spec`, `/plan`, `/build`, `/test`, `/review`, `/ship`... mỗi lệnh kích hoạt đúng skill.
- Cài bằng `npx skills add` cho hơn 70 agent, hoặc plugin marketplace.
- Nhược điểm tự ghi trong README (issue #361): cài lẻ từng skill không mang theo thư mục `references/` dùng chung, nên checklist chung bị mất.

**Trellis** (khung kỹ thuật lưu trong repo)
- Lưu spec, task, journal ngay trong repo (`.trellis/spec`, `.trellis/tasks`, `.trellis/workspace`) để phiên sau không bắt đầu từ số 0.
- Vòng 4 pha: Plan → Implement → Verify → Finish; sub-agent riêng cho từng pha; `update-spec` đưa bài học trở lại spec.
- Giấy phép AGPL-3.0: **không sao chép mã hay văn bản vào repo MIT này**; chỉ học ý tưởng.

## So với my-agent-harness

| Hạng mục | Họ | Chúng ta |
|---|---|---|
| Nguồn chân lý luật | rải rác trong skill, hook, rule từng harness | một `policy.yaml`, sinh wiring cho từng vendor |
| Chặn thật (hook) | ECC có hook (README); superpowers chưa kiểm | R20, R22 chặn thật; có audit log và `decisions.jsonl` kèm hash để kiểm lại |
| Xem trước hệ quả | không thấy trong README | `harness-plan` và `harness-replay` |
| Nguồn gốc skill | tuỳ repo | `NOTICE.md` + `SHA256SUMS`, cài offline |
| Phân phối | plugin marketplace, `npx skills` | `install.sh`, `profile.py`; chưa có marketplace |
| Số harness hỗ trợ | 15 đến 70+ | Claude Code đầy đủ, Codex một phần, opencode, CI |
| Agent con (`agents/`) | ECC, Trellis có | chưa có |
| Bộ kiểm skill (evals) | addyosmani có thư mục `evals/` (chưa đọc nội dung) | `test-skills.sh` kiểm cấu trúc, chưa kiểm hành vi |
| Bộ nhớ dự án trong repo | Trellis, ECC | dùng memory của Claude và `orca-handover`, chưa chuẩn hoá |
| Chế độ ít context | ECC `minimal` | `install.sh --no-hooks` |

## Điều nên học (xếp theo giá trị trên chi phí)

1. **Profile `minimal` không hook** (ECC): đã làm: `install.sh --no-hooks` (có `test-install.sh`).
2. **Duyệt hai tầng** (superpowers): đã làm: `qc-code` có Tầng 1 "đúng yêu cầu" trước Tầng 2 bốn mục chấm điểm. Chưa chạy thử trên một diff thật.
3. **Thư mục `references/` dùng chung** và cách cài không làm mất nó (bài học issue #361 của addyosmani): nếu thêm tài liệu dùng chung cho nhiều skill, đặt cạnh từng skill hoặc nhân bản, không để ở gốc.
4. **Bộ kiểm skill**: đã làm: `test-skills.sh` kiểm `name` khớp thư mục, có `description`, có dòng trong `NOTICE.md`, checksum khớp. Chưa kiểm chất lượng cụm kích hoạt.
5. **Plugin marketplace** cho Claude Code: nâng độ phủ nhưng tốn bảo trì, chưa cần khi chỉ dùng cá nhân.
6. **Agent con và bộ nhớ trong repo**: chỉ làm khi có nhu cầu thật; hiện `orca-handover` đủ dùng.

## Khảo sát bổ sung: jigjoy-ai/ai-patterns (2026-12-18)

- **Thông tin cơ bản:** `jigjoy-ai/ai-patterns` (37 sao, 1 fork, website `aipatterns.io`, Next.js/TypeScript; ngoại lệ ngoài ngưỡng 5.000 sao để tham khảo thiết kế). **Không có tệp `LICENSE` ở cấp repo → tuyệt đối không sao chép mã hay văn bản vào repo MIT này**, chỉ đọc để rút bài học ý tưởng.
- **Phạm vi đã đọc:** 4 design patterns (`loop-checkpoints`, `behavior-policy`, `loop-breakpoint`, `multi-provider-llm-gateway`), 4 bài blog kỹ thuật (`memory-benchmark`, `agents-build-their-own-tools`, `applying-domain-driven-design-to-agent-collaboration`, `domain-distillation`), 3 trang glossary mẫu và `data/*`.
- **Vì sao đa số không dùng trực tiếp:** 4 pattern và hệ Mozaik/Hronika nhắm vào người tự viết *custom agent runtime loop*, lệch tầng so với `my-agent-harness` (wrapper tĩnh/policy bao quanh Claude Code, Codex, OpenCode, AGY); glossary chỉ ở mức nhập môn 101.
- **2 bài học thực nghiệm đã áp dụng độc lập trong repo:**
  1. Từ `memory-benchmark` (preload tại harness giảm độ trễ cộng thêm so với MCP tool call; lưu nguyên văn giữ độ chính xác cao hơn auto-extract): xây `bin/memory-preload.py` (nạp sẵn đoạn trích nguyên văn từ `self-docs/` theo prompt + `--check-fidelity`) và tích hợp vào `R19` trong `bin/harness-events.py` trước khi fallback sang `knowledgelib-nudge`.
  2. Từ `agents-build-their-own-tools` (tool tự tạo chỉ được tái sử dụng xuyên session khi vào startup skill catalog, nhưng *"A saved tool saves its bugs too"*): xây `bin/skill-promote.py` (`check` / `promote` / `history` / `rollback`) gác cổng tĩnh + red-team + chống script không có kiểm chứng, kèm snapshot phiên bản và rollback tức thì cùng cập nhật `SHA256SUMS`.

## Khảo sát bổ sung: google/elephant-goldfish-model (2026-12-23)

- **Thông tin cơ bản:** `google/elephant-goldfish-model` (EGM; 28.031 sao, 139 issue mở, bản phát hành `v0.2.0` ngày 2026-12-04, commit `main` `b60338cd` ngày 2026-12-22, giấy phép **Apache-2.0**). Là bộ plugin gồm 9 skill + 10 persona subagent + rubric cho quy trình thiết kế và review spec (*Elephant* giữ ngữ cảnh dài để viết/giải quyết; *Goldfish* là subagent ngữ cảnh sạch để phản biện 5 tầng).
- **Phạm vi đã đọc:** `README.md`, cây tệp repo, `docs/designs/architecture.md`, `docs/harnesses.md`, `TESTING.md`, `skills/{egm-review,egm-review-loop,egm-resolve,egm-drift-report}/SKILL.md`, `agents/{comprehension,design_critic,implementation_readiness,synthesizer}.md`, `scripts/score_review_evals.py`, `tests/integration/test_claude.py`.
- **Vì sao không cài nguyên bộ plugin:**
  - Nặng token và chậm cho quy trình cá nhân: một vòng `/egm-review` đầy đủ chạy 5 tầng với 7–8 persona subagent (còn có chế độ chạy đôi A/B mỗi reviewer).
  - Trùng vai trò trực tiếp với chuỗi skill gọn nhẹ sẵn có trong `my-agent-harness` (`grilling` / `propose` / `plan` / `qc-code`).
  - Lớp đa-manifest (6–7 harness) và `Format Modules` (`classic` vs OpenSpec) dư thừa khi repo này đã giữ `policy.yaml` → `gen-converters.py` làm nguồn chân lý duy nhất. Ngoài ra `docs/harnesses.md` của EGM cũng ghi nhận trên Antigravity CLI (`agy`) subagent mặc định chỉ đọc nên `egm-synthesizer` không tự gọi subagent lồng nhau hay ghi file được.
- **5 ý tưởng rút ra để viết lại độc lập cho `my-agent-harness`** (không sao chép văn bản hay mã; kế hoạch triển khai ở [PLAN-egm-adaptations.md](PLAN-egm-adaptations.md)):
  1. **Paraphrase First** (từ `agents/comprehension.md`): bắt reviewer ngữ cảnh sạch diễn giải lại mục tiêu + cách hệ thống hiện tại vận hành trước khi liệt kê lỗi; không diễn giải được là `Blocker`, diễn giải sai là lỗi tài liệu.
  2. **Kỷ luật phản biện 4 nhãn** (từ `egm-resolve`): `PROPOSE FIX | CONTEST | ESCALATE | DECLINE` — `CONTEST` bắt buộc dẫn chứng đọc được từ tệp, `ESCALATE` đẩy bối cảnh ngoài repo lên người dùng thay vì nhồi chữ thừa vào tài liệu, không tự hạ mức độ nghiêm trọng.
  3. **Kiểm tra lệch tài liệu–mã nguồn** (từ `egm-drift-report`): skill gọn chỉ đọc (`doc-drift`), báo duy nhất điểm lệch kèm đủ 2 vế bằng chứng (`Design: doc:line` + `Code: file:line` hoặc tìm kiếm rỗng), phân 3 loại (`Missing implementation` / `Intentional deviation` / `Unexplained deviation`).
  4. **Đo `unsupported_blocker` (false positive trên ca sạch)** (từ `scripts/score_review_evals.py`): mở rộng `bin/skill-eval.py` / `bin/skill_eval_core.py` hỗ trợ nhiều fixture cho cùng một skill và phát hiện reviewer bịa lỗi chặn trên fixture sạch.
  5. **Phân biệt `not run` với `0 lỗi` & 2 tầng cô lập** (từ `egm-review-loop`, `TESTING.md`, `tests/integration/test_claude.py`): reviewer lỗi/timeout không bao giờ tính là sạch; tách rõ *parent-turn isolation* với *instruction-file exclusion* khi kiểm chứng.

## Chưa xác minh

- `google/elephant-goldfish-model` (2026-12-23): chưa cài hay chạy thử plugin; chưa đọc `skills/{egm,egm-brainstorm,egm-draft,egm-bootstrap,egm-lite}`, `resources/document_standards/*`, `resources/formats/*`, `adapters/opencode/` và `site/`.

- `langchain-ai/deepagents` (31.648 sao, MIT), `ruvnet/ruflo` (82.579 sao), `HKUDS/OpenHarness` (16.250 sao), `agentsmd/agents.md` (25.743 sao), `anthropics/skills` (201.747 sao, GitHub không ghi giấy phép ở cấp repo): mới đọc thông tin repo, **chưa đọc README hay mã**. Chưa so sánh được.
- `Leonxlnx/taste-skill` (132.104 sao, MIT, commit `bada7b70`, kiểm 2026-12-22): không cài nguyên bộ vì trùng tên `design-taste-frontend`, tự khai báo hook `Stop` (tối đa 600 giây) và script mở Chrome headless. Mới quét bằng mẫu và đọc một phần, chưa đọc hết script. Chỉ lấy ý tưởng, viết lại vào `defect-checks.md` (xem `skills/NOTICE.md`).
- Số sao và số issue thay đổi từng ngày; bảng trên đúng tại thời điểm khảo sát.
- Tôi chưa cài hay chạy thử bất kỳ harness nào ở trên; mô tả chỉ dựa vào README.
