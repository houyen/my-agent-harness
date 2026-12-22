# SPEC: Local-First Telemetry dùng chung cho Claude Code, Antigravity (`agy`) và nhiều máy

> Trạng thái: Pha 1 `done`, Pha 2 `done` · Cập nhật: 2026-12-22

## Yêu cầu

Xây dựng lớp thu thập và báo cáo telemetry gọn nhẹ, local-first (không dựng stack OTel) trong `my-agent-harness` để theo dõi mức sử dụng (token, cache, chi phí, thời lượng) và lỗi công cụ của Claude Code (Pha 1, đọc từ transcript) và Antigravity `agy` (Pha 2, sau khi xác minh payload thật) vào chung một khuôn JSONL phân vùng theo máy, sẵn sàng gộp khi có máy cá nhân thứ 2 hoặc chạy local model.

## Bối cảnh

- Thanh usage hiện có tại [bin/usage/core.py](../bin/usage/core.py), [bin/usage/claude.py](../bin/usage/claude.py), [bin/usage/antigravity.py](../bin/usage/antigravity.py), [bin/usage/codex_mcp.py](../bin/usage/codex_mcp.py) và installer [bin/usage/install.py](../bin/usage/install.py) hiển thị 2 dòng `statusLine` dựa trên state tạm ở thư mục temp (`AGENT_USAGE_STATE_DIR` / `tempfile.gettempdir()`).
- Kiểm chứng trực tiếp transcript thực tế của Claude Code tại `~/.claude/projects/**/*.jsonl` (gồm cả `subagents/agent-*.jsonl`) cho thấy:
  - Mỗi request assistant có `requestId` và `message.usage` (`input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`, và chi tiết `cache_creation.ephemeral_5m_input_tokens` / `ephemeral_1h_input_tokens`). Một `requestId` thường xuất hiện trên **nhiều dòng** (từng block thinking/text/tool_use).
  - Transcript **không** có trường `costUSD`; cần tính chi phí theo bảng giá từng model trong [bin/usage/rates.json](../bin/usage/rates.json) (hiện chưa có model Claude).
  - Cuộc gọi công cụ có `tool_use` (`id`, `name`), `tool_result` (`tool_use_id`, `is_error`), đôi khi có `call-started` (`toolUseId`, `timestamp`) và `toolUseResult.durationMs`.
  - File subagent nằm ở `<project>/<session_id>/subagents/agent-<id>.jsonl`, có trường `agentId` và `isSidechain: true`, dùng chung `sessionId` với phiên cha.
- Đối với đường hook của Claude Code (lưu ý kiến trúc): công cụ lỗi phát sự kiện **`PostToolUseFailure`** chứ không phát `PostToolUse`, và hook có thể có sẵn `duration_ms` nên không dùng kiểu ghép `PreToolUse` → `PostToolUse` cho Claude. Ở Pha 1, Claude đọc toàn bộ từ transcript và **không cài thêm hook**.
- [profiles/personal/bin/agy-profile](../profiles/personal/bin/agy-profile) chạy nhiều tài khoản `agy` (`agy2`, `agy3`…) bằng cách cô lập `HOME` dưới `$REAL_HOME/.gemini-profiles/<profile>` và export `REAL_HOME`.
- Repo điều phối ngoài (`agent-board`) theo dõi ở mức attempt và hiện không export `AGENT_HANDOFF_ATTEMPT_ID` vào env của agent.

## Ràng buộc chung

- **Python chuẩn (stdlib only):** mọi module telemetry và báo cáo chỉ dùng thư viện chuẩn Python (đã kiểm Python `3.14.7` trên máy), không thêm dependency bên thứ ba (`bin/usage/core.py:5`).
- **Fail-open tuyệt đối:** lỗi đọc dòng JSON hỏng, thiếu file, hoặc lỗi I/O khi quét/ghi không làm hỏng phiên agent; `claude_ingest.py` là lệnh tay nên báo lỗi và `exit 1` khi không ghi được, `report.py` vẫn báo cáo dữ liệu đã có; các đường hook ở Pha 2 luôn `exit 0`.
- **Quyền riêng tư (đã chốt):** chỉ lưu trường mã hoá tối thiểu — **không** lưu nội dung prompt, phản hồi model, câu lệnh shell hay output của công cụ; chỉ lưu `tool_use_id` (hoặc `tool_call_id`) để người dùng tự tra ngược transcript local khi cần.
- **Lưu giữ vĩnh viễn (đã chốt):** giữ toàn bộ các tệp tháng `YYYY-MM.jsonl` vô thời hạn, không tự động xoá (prune).
- **Đa profile Antigravity (`agy-profile`):** giải quyết gốc thư mục telemetry về `$REAL_HOME` (tự bỏ hậu tố `/.gemini-profiles/<profile>` nếu `REAL_HOME` chưa được set) để mọi profile trên cùng máy ghi chung một nơi.
- **Vệ sinh repo public (`CLAUDE.md.template`):** không hardcode `/Users/<name>`, `/home/<name>`, email cá nhân hay tên công ty trong mã, test và tài liệu; kiểm bằng `bin/public-hygiene-check.py` và `test-public-hygiene.sh`.
- **Cổng kiểm thử bắt buộc:** `bash test-usage.sh`, `bash test-telemetry.sh`, `bash test-broad.sh`, `bash test-public-hygiene.sh` phải xanh.

## Mẫu cần theo và mẫu cũ cần tránh

- **Theo:**
  - `bin/usage/core.py:17-54` — giữ lõi tính chi phí/tiện ích tách biệt khỏi từng client; các nguồn dữ liệu (scanner transcript Claude, adapter `agy` Pha 2) đổ vào cùng một khuôn sự kiện.
  - `bin/usage/rates.json` — bảng giá USD / 1M token kèm ngưỡng long-context, dùng làm nguồn tính chi phí per-request.
  - `bin/usage/install.py:86-119,213-305` — cài/gỡ global idempotent, không ghi đè cấu hình sẵn có của người dùng.
  - `profiles/personal/bin/agy-profile:25-32` — cách suy `REAL_HOME` khi `HOME` nằm dưới `*/.gemini-profiles/*`.
- **Tránh:**
  - **Không** lấy `turn_usage` của Claude từ `statusLine` (`bin/usage/claude.py`): `statusLine` bị debounce/huỷ lượt và không chứa subagent.
  - **Không** ghi `turn_cost` tính bằng delta từ state tạm (`s["cost_last"]` trong `/tmp` ở `bin/usage/claude.py:67-70`): nếu state tạm bị mất (dọn `/tmp`, reboot) rồi resume phiên, toàn bộ `cost.total_cost_usd` của cả phiên sẽ bị dồn vào một lượt duy nhất.
  - **Không** ghép `PreToolUse` → `PostToolUse` cho Claude và **không** giả định `PostToolUse` bắt được tool lỗi ở Claude (Claude bắn `PostToolUseFailure`).
  - **Không** lưu lịch sử vào `.claude/audit/` theo từng repo (như R4 ở `bin/harness-events.py:37-40`) hoặc đồng bộ trực tiếp 1 file SQLite giữa 2 máy.

## Ảnh hưởng

### Pha 1 (triển khai trước — Claude qua transcript + báo cáo đa máy)
- **Thêm mới:**
  - `bin/usage/telemetry.py` — lõi schema v1, giải quyết `REAL_HOME` / `host` / `repo`, công thức `event_id` tất định, ghi append-only JSONL có chống ghi trùng theo `event_id` vào `<telemetry_dir>/events/<host>/YYYY-MM.jsonl`.
  - `bin/usage/claude_ingest.py` — bộ quét transcript Claude Code tại `~/.claude/projects/**/*.jsonl` (gồm cả `subagents/*.jsonl`), khử trùng theo `requestId`, trích xuất `turn_usage` và `tool_call` (kèm `tool_use_id`, `is_error`, `duration_ms`, `duration_source`), tính chi phí per-request từ `rates.json`, hỗ trợ chạy lặp idempotent (chỉ quét phần mới hoặc quét lại toàn bộ không tạo trùng).
  - `bin/usage/report.py` — CLI tổng hợp từ toàn bộ `<telemetry_dir>/events/*/*.jsonl` (nhiều máy, nhiều tháng), dedupe theo `event_id`, in bảng theo `agent`, `model`, `provider`, `host`, `repo`, cache hit và tỷ lệ lỗi / p50 / p90 độ trễ công cụ (hỗ trợ `--since`, `--host`, `--agent`, `--repo`, `--json`).
  - `test-telemetry.sh` — bộ test tự động chạy hoàn toàn trong thư mục tạm.
- **Sửa đổi:**
  - `bin/usage/rates.json` — bổ sung bảng giá USD / 1M token cho các model Claude (hỗ trợ phân biệt `cache_write_5m` / `cache_write_1h` nếu có, fallback `cache_write`).
  - `bin/usage/core.py` — mở rộng `request_cost(...)` tương thích ngược (nếu có truyền tách `cache_write_5m` / `cache_write_1h` thì tính chính xác hơn, giữ nguyên chữ ký cũ để không vỡ `test-usage.sh`).
  - `bin/usage/install.py` — chép thêm `telemetry.py`, `claude_ingest.py`, `report.py` vào `~/.agent-usage/` (không chạm `~/.claude/settings.json` hook ở Pha 1).
  - `README.md`, `README.vi.md` — bổ sung hướng dẫn quét transcript và chạy báo cáo telemetry.
- **Không đổi ở Pha 1:** `bin/usage/claude.py` (giữ nguyên làm `statusLine` hiển thị 2 dòng), `bin/usage/antigravity.py`, `bin/usage/codex_mcp.py`, `~/.claude/settings.json` hooks, `~/.gemini/config/hooks.json`.

### Pha 2 (Antigravity, đọc lịch sử local, không hook)
- `bin/usage/agy_ingest.py` — đọc chỉ-đọc `conversations/*.db` của mọi profile; chứng cứ và số trường ở [telemetry-agy-payloads.md](telemetry-agy-payloads.md).
- `bin/usage/telemetry.py` — nhận phần dùng chung (khoá, bookmark, khử trùng, tính giá) tách từ `claude_ingest.py`.
- `bin/usage/rates.json`, `core.py` — giá Gemini chính thức, và `changes` để đổi giá theo ngày của request.

## Rủi ro phụ

- **Suy `duration_ms` của tool từ timestamp trong transcript Claude:** khi `toolUseResult.durationMs` không có sẵn, khoảng chênh lệch giữa timestamp `tool_result` và timestamp `tool_use` (hoặc `call-started`) **có thể bao gồm thời gian chờ người dùng bấm cấp quyền (permission wait)**. Nếu không gắn nhãn nguồn đo (`duration_source`), người xem báo cáo dễ nhầm thời gian chờ người thành tool chạy chậm.
- **Dòng transcript đang ghi dở lúc đang có phiên Claude chạy:** bộ quét chạy giữa chừng có thể gặp `tool_use` chưa có `tool_result` hoặc `requestId` chưa có `stop_reason`. Cần bỏ qua bản ghi chưa hoàn tất ở lần quét đó (chờ lần quét kế tiếp khi dòng kết thúc đã xuống đĩa).
- **Biến thiên tên model / bảng giá Claude:** model mới (ví dụ `claude-opus-5-6`, `claude-sonnet-5-5`, `claude-haiku-5-5`) hoặc model có hậu tố ngày (`-2026xxxx`) cần khớp chuẩn hoá tên model với `rates.json`; nếu chưa có giá phải ghi rõ `cost_usd: null`, `cost_source: "unpriced"` thay vì ghi `0.0` gây nhầm với local model (`local_zero`).
- **Hiệu năng quét lại 300+ file transcript:** cần lưu bookmark kích thước/mtime ở state cục bộ (tuỳ chọn bỏ qua bằng `--full` để quét lại toàn bộ) nhằm chạy nhanh nhưng vẫn đảm bảo quét lại từ đầu (`--full` hoặc mất state) ra đúng cùng kết quả và `0` bản ghi trùng.

## Không làm

- Không dựng stack OpenTelemetry, Prometheus, Grafana, SigNoz hay daemon chạy nền.
- Không thêm hook nào cho Claude Code ở Pha 1.
- Không ghi dữ liệu telemetry từ `statusLine` của Claude Code (`bin/usage/claude.py`).
- **Hoãn** tích hợp telemetry cho `bin/usage/codex_mcp.py`.
- **Hoãn** cập nhật bảng giá Gemini trong `bin/usage/rates.json` sang Pha 2.
- Không tự dựng cơ chế đồng bộ mạng giữa 2 máy (người dùng tự sync thư mục `events/` qua Syncthing, private Git, iCloud Drive hoặc Tailscale rsync).
- Không sửa mã nguồn hay cơ sở dữ liệu của `agent-board`.
- Không lưu nội dung prompt, phản hồi, lệnh shell hay output của công cụ.

## Phương án

### Phương án 1: Lấy telemetry của Claude từ `statusLine` + hook `PreToolUse`/`PostToolUse`
- **Ưu điểm:** Ghi gần như tức thời trong phiên.
- **Nhược điểm:** `statusLine` bị debounce/huỷ và không thấy subagent; `turn_cost` kiểu delta vỡ ngay khi mất state tạm rồi resume; `PostToolUse` bỏ sót tool lỗi của Claude (bắn `PostToolUseFailure`); phải chèn thêm hook vào `~/.claude/settings.json`.

### Phương án 2: Phân 2 pha — Pha 1 đọc transcript Claude (`~/.claude/projects/**/*.jsonl`) + append-only JSONL phân vùng `events/<host>/YYYY-MM.jsonl`; Pha 2 mới nối `agy` sau khi kiểm payload thật *(ĐƯỢC CHỌN)*
- **Ưu điểm:**
  - Dữ liệu Claude đầy đủ 100% cả phiên chính lẫn `subagents/`, có `requestId` để khử trùng và `tool_use_id` + `is_error` thật từ nguồn gốc; không đụng hook hay `statusLine`.
  - Chi phí tính trực tiếp theo từng request từ token thật + `rates.json` nên miễn nhiễm hoàn toàn với lỗi mất state tạm rồi resume.
  - Công thức `event_id` tất định đảm bảo quét lại bao nhiêu lần cũng idempotent, đồng bộ 2 máy không bao giờ conflict.
  - Không đoán mò payload `agy` trước khi có bằng chứng thực tế.
- **Nhược điểm:**
  - Dữ liệu Claude được cập nhật khi chạy lệnh quét (`claude_ingest.py` hoặc tự chạy trước khi xem `report.py`), không theo từng giây khi phiên đang chạy.
  - Với tool không có `toolUseResult.durationMs`, độ trễ suy từ timestamp có thể lẫn thời gian chờ cấp quyền (đã giảm nhẹ bằng trường `duration_source` minh bạch).

### Phương án 3: Dựng OTel Collector local + native OTel của Claude Code
- **Ưu điểm:** Claude hỗ trợ OTel gốc với đầy đủ metric realtime.
- **Nhược điểm:** Trái mục tiêu gọn nhẹ không dựng stack OTel; phải vận hành tiến trình collector trên từng máy cá nhân; `agy` vẫn phải viết cầu nối riêng.

**Lý do chọn Phương án 2:** Khắc phục triệt để các lỗi thực tế (debounce `statusLine`, `PostToolUseFailure`, dồn `turn_cost` khi mất state, thiếu subagent), 0 rủi ro với cấu hình hook hiện tại, và sẵn sàng mở rộng đa máy + local model + `agy` ở Pha 2.

## Yêu cầu chức năng

- **FR-001 (Bố cục lưu trữ đa máy, giữ vĩnh viễn):** Hệ thống PHẢI ghi sự kiện vào `<telemetry_dir>/events/<host>/YYYY-MM.jsonl` (mặc định `<telemetry_dir>` = `$AGENT_TELEMETRY_DIR`, nếu không đặt thì `$REAL_HOME/.agent-telemetry` với `REAL_HOME` tự loại bỏ `/.gemini-profiles/<profile>`). Tên máy mặc định là hostname chuẩn hoá (`[a-z0-9._-]`, bỏ `.local`), ghi đè bằng `AGENT_TELEMETRY_HOST`. Không tự động xoá tệp lịch sử cũ.
- **FR-002 (Khung chung mọi sự kiện v1):** Mỗi dòng JSONL PHẢI chứa: `schema_version` (`1`), `event_id`, `ts` (ISO-8601 UTC), `kind` (`turn_usage` | `tool_call`), `host`, `agent` (`claude` | `agy`), `profile` (mặc định `default`), `session_id`, `agent_id` (`null` cho phiên chính, mã subagent cho `subagents/`), `is_sidechain` (`bool`), `repo` (tên chuẩn hoá từ `.git/config` hoặc basename thư mục gốc, không chứa `/Users/<name>`), và tuỳ chọn `task_id` / `attempt_id`.
- **FR-003 (Công thức `event_id` tất định):** `event_id` là 24 ký tự hex đầu của `SHA-256`. KHÔNG chứa `host`, `session_id`, `agent_id`: phiên fork/resume chép lại lịch sử (đo thật: 180 `requestId` và 162 `tool_use_id` nằm ở 2 phiên), và transcript có thể được chép sang máy khác. Ba trường đó vẫn được lưu riêng.
  - **Claude `turn_usage`:** `sha256("v1|claude|turn_usage|" + request_id)`; thiếu `requestId`: `sha256("v1|claude|turn_usage_msg|" + (message_id or uuid))`.
  - **Claude `tool_call`:** `sha256("v1|claude|tool_call|" + tool_use_id)`.
  - **Khi một ID có ở nhiều phiên:** giữ phiên không có dòng `derived-from`, rồi tới `session_id` nhỏ nhất; không phụ thuộc thứ tự quét file.
  - **Antigravity `turn_usage`:** `sha256("v1|agy|turn_usage|" + response_id)`; thiếu thì `"v1|agy|turn_usage_step|" + orig_trajectory_id:orig_step_idx`.
  - **Antigravity `tool_call`:** `sha256("v1|agy|tool_call|" + step_uuid)`; DB cũ không có UUID thì `"v1|agy|tool_call_step|" + orig_trajectory_id:orig_step_idx`. Không dùng `toolCall.id`: đo thật thấy bị trùng giữa các lệnh khác nhau.
- **FR-004 (Quét transcript Claude — `turn_usage`):** `claude_ingest.py` PHẢI quét đệ quy `~/.claude/projects/**/*.jsonl` bao gồm `subagents/*.jsonl`. Với các dòng `type = "assistant"` có cùng `requestId`, PHẢI gom thành đúng **1** bản ghi `turn_usage` (chỉ đọc `usage`/`tool_use` từ dòng `type = "assistant"`, bỏ model `<synthetic>`; ưu tiên dòng có `stop_reason` khác `null`, sau đó dòng có `output_tokens` lớn nhất / xuất hiện sau cùng). Ghi: `request_id`, `provider` (`anthropic` | `local` | `unknown`), `endpoint_host` (tuỳ chọn cho local model), `model`, `tokens_in` (tổng `input_tokens + cache_read + cache_write`), `input_new` (`input_tokens`), `cache_read`, `cache_write`, `cache_write_5m`, `cache_write_1h`, `tokens_out`, `speed`, `inference_geo`, `web_searches`, `cost_usd`, `cost_source`.
- **FR-005 (Tính chi phí per-request và `cost_source`):** Hệ thống KHÔNG được ghi `turn_cost` tính bằng delta từ state tạm vào lịch sử telemetry. Chi phí từng `turn_usage` PHẢI được tính độc lập cho riêng request đó theo thứ tự:
  1. `provider == "local"` → `cost_usd = 0.0`, `cost_source = "local_zero"`.
  2. Nguồn cung cấp sẵn chi phí **riêng của đúng request đó** (không phải tổng cộng dồn phiên) → `cost_source = "reported"`.
  3. Tính từ số token của chính request đó × đơn giá model trong `bin/usage/rates.json` (tách riêng `cache_write_5m` và `cache_write_1h` nếu có; phụ phí long-context khai báo theo từng model: Codex giữ ngưỡng chung 272k, Haiku 5.5 có ngưỡng 100k, các model Claude khác không có phụ phí; cộng hệ số `fast`, `inference_geo = us` và phí web search) → `cost_source = "estimated"`.
  4. Model chưa có trong `rates.json` hoặc chưa có giá `fast` → `cost_usd = null`, `cost_source = "unpriced"`. `report.py` tính lại các bản ghi này khi bảng giá đã có model.
- **FR-006 (Quét transcript Claude — `tool_call` và `tool_use_id`):** `claude_ingest.py` PHẢI ghép khối `tool_use` (dòng `type = "assistant"`) với khối `tool_result` (chỉ dòng `type = "user"`; `api-request-blob` chứa bản sao không có timestamp) tương ứng theo `tool_use_id` trong cùng file transcript (chỉ xuất khi đã có `tool_result`). Lưu **tối thiểu** (không lưu lệnh hay output): `tool_use_id`, `tool_raw`, `tool_norm` (`shell` | `read` | `edit` | `write` | `search` | `web` | `agent` | `mcp` | `other`), `ok` (`not bool(is_error)`), `error_kind` (`null` khi `ok = true`; khi lỗi: `exit_nonzero` | `interrupted` | `rejected` | `tool_use_error` | `hook_blocked` | `permission_denied` | `tool_error`), `exit_code` (chỉ con số trong "Exit code N"; `null` nếu không có), `duration_ms` và `duration_source`:
  1. `toolUseResult.durationMs` (nếu có số hợp lệ) → `duration_source = "tool_result"`.
  2. Chênh lệch `tool_result.timestamp - call_started.timestamp` (khớp `toolUseId`) → `duration_source = "call_started_delta"`.
  3. Chênh lệch `tool_result.timestamp - assistant_tool_use.timestamp` → `duration_source = "timestamp_delta"` *(có thể gồm thời gian chờ người dùng cấp quyền)*.
  4. Thiếu timestamp → `duration_ms = null`, `duration_source = "unknown"`.
- **FR-007 (Idempotent khi quét lại & chống trùng):** Trước khi ghi vào `events/<host>/YYYY-MM.jsonl`, lớp ghi PHẢI kiểm tra tập `event_id` đã có trong toàn bộ `events/` (mọi máy, mọi tháng) và bỏ qua nếu đã tồn tại, sao cho quét lại cùng tập transcript 2 lần liên tiếp (kể cả khi mất state bookmark cục bộ) ghi thêm **0** dòng mới. `report.py` cũng PHẢI dedupe theo `event_id` khi đọc gộp nhiều file/máy.
- **FR-010 (Request ghi dở):** Vì bản ghi đã có sẽ không được sửa, chỉ xuất `turn_usage` khi `requestId` đã có `stop_reason`, hoặc file transcript đã đứng yên hơn 1 giờ. File còn request dở không được ghi bookmark.
- **FR-008 (Báo cáo hợp nhất đa máy `report.py`):** `report.py` PHẢI đọc tất cả `events/*/*.jsonl`, hỗ trợ tự chạy `claude_ingest` nhanh trước khi báo cáo (hoặc `--no-ingest` chỉ đọc dữ liệu đã có), và in bảng:
  - Tổng lượt, token (in/out/cache hit %), chi phí theo `cost_source` gom theo `host`, `agent`, `provider`, `model`, `repo` (tách hoặc gộp subagent).
  - Bảng công cụ theo `tool_norm`: tổng lượt, số lỗi, tỷ lệ lỗi %, p50/p90 `duration_ms` tách theo `duration_source` kèm số mẫu.
  - Nhãn chi phí: "ước tính theo giá API".
  - Bộ lọc `--since`, `--host`, `--agent`, `--repo`, `--subagents all|only|none`, và `--json`.
- **FR-011 (Quét `agy`):** Exit code của `run_command` phải đọc từ payload vì lệnh lỗi vẫn có status DONE; không rõ thì `ok = null` và báo cáo đếm riêng, không tính là thành công. `duration_ms` tính từ lần RUNNING cuối nên không gồm thời gian chờ cấp quyền. DB không đọc được, hoặc có lời đáp mà không giải mã được token, phải in cảnh báo và không được bookmark.
- **FR-009 (Điều kiện cổng sang Pha 2 — `agy`):** Trước khi viết bất kỳ mã collector nào cho `agy`, PHẢI ghi nhận mẫu payload thực tế của `agy` cho `PreToolUse`, `PostToolUse` (gồm cả 1 ca thành công và 1 ca lỗi) và `statusLine` vào tài liệu kiểm chứng để chốt công thức `event_id`, cách nhận diện lỗi và nguồn chi phí.

## Tiêu chí thành công

- **SC-001 (Tool lỗi & bảo mật tối thiểu):** Với transcript có `tool_result` mang `is_error: true`, `claude_ingest.py` ghi đúng bản ghi `tool_call` với `ok = false`, giữ nguyên `tool_use_id` để tra ngược transcript local, và không chứa câu lệnh hay output của tool trong JSONL.
  - Bằng chứng: ca kiểm thử `tool lỗi` trong `bash test-telemetry.sh`.
- **SC-002 (Khử trùng `requestId` lặp):** Với transcript có nhiều dòng `assistant` cùng một `requestId` (mô phỏng thinking + text + tool_use), chỉ sinh đúng **1** sự kiện `turn_usage` với đúng số token và chi phí của 1 request (không nhân đôi/nhân ba).
  - Bằng chứng: ca kiểm thử `requestId lặp` trong `bash test-telemetry.sh`.
- **SC-003 (Phiên subagent):** Các file trong `subagents/agent-*.jsonl` được quét đầy đủ, giữ đúng `session_id` cha, `agent_id` và `is_sidechain = true`, không đè `event_id` của phiên chính và hiện đúng trong `report.py`.
  - Bằng chứng: ca kiểm thử `subagent` trong `bash test-telemetry.sh`.
- **SC-004 (Mất state tạm rồi resume không dồn chi phí):** Khi xoá sạch thư mục state tạm (`AGENT_USAGE_STATE_DIR` / state bookmark) rồi tiếp tục thêm lượt mới vào phiên cũ (resume) và quét lại, chi phí mỗi lượt vẫn tính độc lập theo token của riêng request đó (`cost_source = "estimated"`), không bị cộng dồn chi phí cả phiên vào 1 lượt.
  - Bằng chứng: ca kiểm thử `mất state rồi resume` trong `bash test-telemetry.sh`.
- **SC-005 (Quét lại 2 lần idempotent & gộp đa máy):** Chạy bộ quét 2 lần liên tiếp trên cùng tập transcript (kể cả với `--full`) tạo ra đúng cùng `event_id`, lần 2 ghi thêm `0` dòng mới và tổng số liệu từ `report.py` không đổi. Khi thêm thư mục `events/<host-2>/YYYY-MM.jsonl` (gồm bản ghi `provider = "local"`, `cost_usd = 0.0`, `cost_source = "local_zero"`), `report.py` tổng hợp đúng cả 2 máy.
  - Bằng chứng: ca kiểm thử `quét lại 2 lần` và `đa máy` trong `bash test-telemetry.sh`.
- **SC-006 (Không phá tính năng hiện có & vệ sinh repo):** Thanh `statusLine` hiện tại và toàn bộ bộ test nền vẫn xanh.
  - Bằng chứng: `bash test-usage.sh && bash test-telemetry.sh && bash test-broad.sh && bash test-public-hygiene.sh`.

## Giả định

- Phân vùng tháng `YYYY-MM` của mỗi sự kiện lấy theo timestamp `ts` (UTC) của chính sự kiện đó, không lấy theo thời điểm chạy scanner — đảm bảo quét lại transcript của tháng trước vẫn rơi đúng vào tệp tháng cũ `(default)`.
- Tên máy mặc định lấy từ `socket.gethostname()` chuẩn hoá chữ thường bỏ `.local`, ghi đè bằng `AGENT_TELEMETRY_HOST` `(default)`.
- Tên `repo` suy từ `cwd` trong transcript bằng cách đọc `.git/config` của thư mục gốc git (lấy tên repo từ URL `origin`, bỏ user/token), fallback về basename của `cwd` (không lưu đường dẫn tuyệt đối) `(default)`.
- Model local khai báo bằng `AGENT_TELEMETRY_LOCAL_MODELS` (tiền tố tên model, phân cách dấu phẩy) thì ghi `provider = "local"`, `cost_usd = 0.0`, `cost_source = "local_zero"` `(default)`.
- Các mức giá Claude thêm vào `bin/usage/rates.json` ở Pha 1 dùng bảng giá công khai của Anthropic tại thời điểm triển khai và ghi rõ ngày kiểm trong `_note` `(default, kiểm lại sau)`.
- Nếu sau này cần thêm hook realtime cho Claude Code (ngoài Pha 1), hook lỗi phải đăng ký vào `PostToolUseFailure` (không phải `PostToolUse`) và ưu tiên dùng `duration_ms` có sẵn, không ghép `PreToolUse` `(default)`.

## Nợ mở

- **Cấu trúc `.db` của `agy` là protobuf nội bộ:** có thể đổi khi nâng cấp. Bộ quét cảnh báo khi không giải mã được token; các trường khác đổi nghĩa thì chưa tự phát hiện được.
- **Ghi cache qua `agy`:** không có số token riêng, nên chi phí thấp hơn thực tế với model Claude, và với Gemini 4 từ 2027-01-12.
- **`gemini-default` và request thiếu tên model:** ghi `unpriced`.
- **Worktree đã xoá:** không còn `.git` để tra, nên `repo` là tên thư mục worktree.
- **Tích hợp `task_id` / `attempt_id` từ `agent-board`:** hiện `agent-board` chưa truyền biến môi trường này cho agent; giữ trường tuỳ chọn (`null`) trong schema v1 để nối sau mà không đổi schema.
- **Tích hợp `codex_mcp.py`:** tạm hoãn, mở lại khi có nhu cầu thống kê song song Codex.

## Các bước

### Pha 1 — Claude Code (transcript) + lõi lưu trữ đa máy + báo cáo
- [x] Xây dựng `bin/usage/telemetry.py` (chuẩn hoá `REAL_HOME`/`host`/`repo`, công thức `event_id` tất định, ghi `events/<host>/YYYY-MM.jsonl` chống ghi trùng theo `event_id`, fail-open).
- [x] Cập nhật `bin/usage/rates.json` (thêm giá Claude) và mở rộng `request_cost(...)` trong `bin/usage/core.py` hỗ trợ `cache_write_5m`/`cache_write_1h` (tương thích ngược).
- [x] Xây dựng `bin/usage/claude_ingest.py` quét `~/.claude/projects/**/*.jsonl` (gồm `subagents/`), khử trùng `requestId`, tính chi phí per-request (`cost_source`), trích `tool_call` kèm `tool_use_id`, `is_error`, `duration_ms`/`duration_source`.
- [x] Xây dựng `bin/usage/report.py` tổng hợp đa máy, dedupe theo `event_id`, hỗ trợ các bộ lọc và hiển thị cảnh báo `timestamp_delta`.
- [x] Cập nhật `bin/usage/install.py` (chép các module mới vào `~/.agent-usage/`, không thêm hook Claude).
- [x] Viết `test-telemetry.sh` phủ đủ các ca: tool lỗi, `requestId` lặp, subagent, mất state rồi resume, quét lại 2 lần, đa máy/local model, fail-open; chạy xanh `test-usage.sh`, `test-telemetry.sh`, `test-broad.sh`, `test-public-hygiene.sh` và cập nhật `README.md` / `README.vi.md`.

### Pha 2 — Antigravity
- [x] Kiểm chứng nguồn dữ liệu trên máy (FR-009): `docs/telemetry-agy-payloads.md`.
- [x] Chốt `event_id`, nguồn chi phí, giá Gemini.
- [x] `agy_ingest.py`, phần dùng chung trong `telemetry.py`, test trong `test-telemetry.sh`. Không cài hook.
