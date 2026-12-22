# Kiểm chứng nguồn dữ liệu Telemetry của Antigravity CLI (`agy`) — Cổng FR-009

> Trạng thái: `verified` (đạt cổng FR-009 cho Pha 2) · Phiên bản `agy` đo trực tiếp: `1.6.2` · Ngày kiểm chứng: 2026-12-22
>
> Quy ước nhãn chứng cứ trong tài liệu:
> - **`[Observed]`**: đo/bắt trực tiếp trên máy này (ghi rõ phiên bản `agy`, số hội thoại/bản ghi hoặc phiên thử nghiệm cô lập).
> - **`[Upstream]`**: công bố trong tài liệu chính thức của Antigravity (kèm liên kết).
> - **`[Proposal]`**: đề xuất thiết kế cho Pha 2 suy ra từ chứng cứ.
>
> Mọi JSON mẫu, ID và đường dẫn trong tài liệu đều dùng giá trị giả định và `$HOME` (không chứa prompt, lời đáp, lệnh, output thật, email, token hay ID phiên thật).


> **Đính chính sau khi kiểm độc lập trên 425 DB (2026-12-22), ưu tiên hơn nội dung bên dưới:**
> 1. `exit_code` có cấu trúc KHÔNG phủ hết `run_command`. Con số 4.092/4.092 chỉ tính các lệnh có exit code trong `transcript.jsonl` để so. 2.639 lệnh dùng `type_url` `gemini_coder.Step`, không có trường này; 266 lệnh trong đó thoát mã khác 0. Với chúng phải đọc dòng `The command exited with code N`. Không có cả hai thì ghi `null`, không mặc định là 0.
> 2. Lệnh kiểu cũ (`step_type = 21`) có exit code ở `step_payload.f28.f6`; vắng ở 5/107 lệnh, khi đó ghi `null`.
> 3. `gen_metadata` chỉ ghi phiên cha cho 9 DB. 10 subagent khác chỉ nhận ra được qua `conversation_summaries.db`, nên bảng này là bắt buộc, không phải tuỳ chọn.
> 4. `steps.metadata.f26` là một message; danh sách `(status, Timestamp)` nằm ở trường lặp `f1` bên trong.
> 5. Giá Gemini 4 đã có trên trang chính thức và đã cập nhật vào `bin/usage/rates.json`.

---

## Tóm tắt điều hành

- **Nguồn đề xuất duy nhất cho Pha 2 (`[Proposal]`):** Đọc chỉ-đọc các cơ sở dữ liệu SQLite lịch sử hội thoại tại `$HOME/.gemini/antigravity-cli/conversations/*.db` và mọi profile cô lập tại `$HOME/.gemini-profiles/*/.gemini/antigravity-cli/conversations/*.db` (kèm đối chiếu tùy chọn `conversation_summaries.db` cho metadata subagent ở dữ liệu cũ).
- **Không cần cài hook và không đọc telemetry từ `statusLine` (`[Proposal]`):** Giống Claude Code ở Pha 1, SQLite local của `agy` đã có đủ dữ liệu cho cả `turn_usage` lẫn `tool_call` (bao gồm phiên tương tác TUI, phiên `-p` headless, subagent và toàn bộ lịch sử cũ), nên Pha 2 **không cần** sửa `$HOME/.gemini/config/hooks.json` dùng chung giữa các profile.
- **Hai cạm bẫy lớn đã bắt được từ dữ liệu thật (`[Observed]`):**
  1. `run_command` thoát mã khác `0` (ví dụ `false`, exit `1`) **không** gắn `status = 7` (`ERROR`), **không** ghi `error_details` trong SQLite, và trong hook `PostToolUse` trường `"error"` vẫn là chuỗi rỗng `""` (trái ví dụ của tài liệu `hooks.md`). Phải đọc `exit_code` có cấu trúc từ `step_payload.f140.f2.f6` (`exa.cortex.core.tools.RunCommand`, khớp **4.092/4.092** ca).
  2. `toolCall.id` (`steps.metadata.f4.f1`) **không duy nhất toàn cục** (đo thật: **6** va chạm giữa 2 DB khác nhau và **2** va chạm trong cùng 1 DB ở dạng `call_<5–7 chữ số>`). Phải dùng `steps.metadata.f35` (UUID 32 hex) với fallback `(orig_trajectory_id, orig_step_idx)` từ `steps.metadata.f20` làm khóa `event_id`.

---

## Phạm vi & phương pháp quan sát

- **`[Observed]` Mẫu dữ liệu lịch sử (đọc chỉ-đọc `mode=ro`):**
  - Tổng cộng **421** file SQLite `.db` trên `3` profile (`default`: 230 DB, profile phụ #1: 166 DB, profile phụ #2: 25 DB), chứa **43.293** dòng `steps` và **18.146** dòng `gen_metadata`, mở đọc không lỗi `0/421`.
  - Đối chiếu chéo với file log phẳng `brain/<id>/.system_generated/logs/transcript.jsonl` hiện có trên máy (380 file trên 2 profile lớn nhất) và `conversation_summaries.db`.
- **`[Observed]` 3 phiên thử nghiệm cách ly trên `agy 1.6.2` (trong thư mục tạm, dùng workspace-level `.agents/hooks.json` và cờ phiên `--settings`, không chỉnh sửa bất kỳ file cấu hình chung nào dưới `$HOME/.gemini`, `$HOME/.gemini-profiles`, `$HOME/.claude`, `$HOME/.agent-telemetry`):**
  1. **Phiên A (headless `-p --output-format json`):** gọi song song `run_command` mã thoát `0`, `run_command` mã thoát `1` và `read_file` file không tồn tại → bắt được **12** payload hook và đối chiếu trực tiếp với DB + JSON usage trả về.
  2. **Phiên B (`--resume` trên hội thoại Phiên A):** kiểm chứng hành vi nối tiếp DB và giữ nguyên ID.
  3. **Phiên C (TUI tương tác qua PTY với `--settings`):** gọi 1 subagent `research` + lệnh kết thúc + chạy `/fork` → bắt được **29** snapshot `statusLine`, **13** payload hook (gồm cả hook của subagent) và cặp DB gốc/fork để đối chiếu ID. *(Một lần thử TUI trước đó dừng ở màn hình xác nhận workspace trust nên chỉ ghi 7 snapshot trạng thái `authenticating`/`initializing`.)*

---

## 1. Lịch sử local (`conversations/*.db`)

### 1.1 Vị trí & cấu trúc SQLite

- **`[Observed]` Đường dẫn:**
  - Profile mặc định: `$HOME/.gemini/antigravity-cli/conversations/<cascade_id>.db`
  - Profile phụ (`agy-profile`): `$HOME/.gemini-profiles/<profile>/.gemini/antigravity-cli/conversations/<cascade_id>.db`
  - Ngoài ra mỗi profile có `$HOME/.../antigravity-cli/conversation_summaries.db` (bảng `conversation_summaries` lưu `conversation_id`, `parent_conversation_id`, `nesting_depth`, `agent_name`, `workspace_uris`) và `$HOME/.../antigravity-cli/brain/<cascade_id>/.system_generated/logs/transcript.jsonl`.
- **`[Observed]` Schema trong mỗi file `.db`** (thống nhất `1` schema duy nhất trên mẫu 60 DB mới nhất trải đều 3 profile):
  - `trajectory_meta(trajectory_id TEXT PRIMARY KEY, cascade_id TEXT, trajectory_type INTEGER, source INTEGER)` — 1 dòng/DB (`cascade_id` trùng 100% tên file trên toàn bộ 421 DB).
  - `steps(idx INTEGER PRIMARY KEY, step_type INTEGER, status INTEGER, has_subtrajectory NUMERIC, metadata BLOB, error_details BLOB, permissions BLOB, task_details BLOB, render_info BLOB, step_payload BLOB, step_format INTEGER)` — mỗi bước của hội thoại (user input, planner response, tool call, system message…).
  - `gen_metadata(idx INTEGER PRIMARY KEY, data BLOB, size INTEGER)` — metadata cho từng model request.
  - `trajectory_metadata_blob(id TEXT PRIMARY KEY, data BLOB)` — chứa URI workspace (`file://...`) trong `f1`/`f7` (có mặt trên **417/421** DB).
  - `parent_references(idx INTEGER PRIMARY KEY, data BLOB)` — ghi tham chiếu tới hội thoại cha khi dùng `/fork`.
  - `executor_metadata`, `battle_mode_infos` — metadata bổ trợ của executor.

### 1.2 Dữ liệu theo từng model request (`turn_usage`)

- **`[Observed]` Nguồn & độ phủ:**
  - Các bước phản hồi của model là `steps` có `step_type = 15` (`PLANNER_RESPONSE`, **18.106** dòng có `metadata.f9` trên 421 DB; ngoài ra có 20 dòng `step_type = 23` `CHECKPOINT` cũng mang `metadata.f9`).
  - `gen_metadata` có **18.146** dòng (trong đó **18.081** dòng có đầy đủ số token; 65 dòng còn lại là request chưa hoàn tất/bị ngắt — đã kiểm chứng trực tiếp ở Phiên C khi thoát lúc request thứ 3 đang bay, `gm[2]` có `model = null`, `resp_id = null`, token = 0).
  - `gen_metadata` **không có** wall-clock timestamp (chỉ có `Duration` tổng thời gian `f1.f11` và TTFT `f1.f12`), trong khi `steps (step_type = 15)` có đủ timestamp tạo/hoàn tất (`metadata.f1`, `metadata.f8`) nhưng chỉ lưu mã enum số của model (`metadata.f11`), không lưu chuỗi tên model.
  - **Join `steps (step_type = 15)` ↔ `gen_metadata` theo `resp_id` (`f11`)** khớp **18.101 / 18.106 (99,97%)** trên toàn bộ 421 DB → lấy được đủ đồng thời: số token, chuỗi tên model, wall-clock timestamp, và metadata subagent.
- **`[Observed]` Kết quả kiểm tra từng trường yêu cầu:**

| Trường cần cho `turn_usage` | Có trong `.db`? | Vị trí protobuf | Độ chắc chắn & bằng chứng |
| :--- | :---: | :--- | :--- |
| Input tokens (không gồm cache read) | **Có** | `steps.metadata.f9.f2` và `gen_metadata.f1.f4.f2` (`varint`) | **Cao** — khớp **10.983/10.983** (0 sai lệch) với `transcript.jsonl` (`input_tokens`) và khớp tổng `agy --output-format json` ở Phiên A (`21214 + 2637 = 23851`). |
| Cache read tokens | **Có** | `steps.metadata.f9.f5` và `gen_metadata.f1.f4.f5` (`varint`, vắng = 0) | **Cao** — khớp **10.983/10.983** với `transcript.jsonl` (`cache_read_tokens`) và Phiên A (`0 + 18932 = 18932`). Tổng token đầu vào của request là `f2 + f5`. |
| Cache write tokens | **Không** | *(không có trường riêng)* | **Cao (đã kiểm vắng mặt)** — quét toàn bộ 18.146 dòng `gen_metadata` (gồm cả **521** request dùng model `claude-*` qua `agy`): `f1.f4` chỉ xuất hiện các số trường `{1,2,3,5,6,7,8,9,10,11,12}`, không có trường `cache_write`. Ở chuỗi lượt Claude liên tiếp, lượng token ghi cache nằm gộp trong `f2` (input không hit cache). |
| Output tokens (tổng, gồm thinking) | **Có** | `steps.metadata.f9.f3` và `gen_metadata.f1.f4.f3` (`varint`) | **Cao** — khớp **10.983/10.983** với `transcript.jsonl` (`output_tokens`) và Phiên A (`262 + 16 = 278`). |
| Thinking / Answer tokens tách riêng | **Có** | `f9` (thinking) + `f10` (answer) trong `f1.f4` / `metadata.f9` (`varint`) | **Cao** — thỏa `f9 + f10 = f3` và khớp `thinking_tokens` trong `agy --output-format json` Phiên A (`118 + 14 = 132`). *(Ở model Claude qua `agy`, `f9` vắng và `f10 == f3`.)* |
| Model | **Có** | `gen_metadata.f1.f19` (mã model, vd `gemini-4-neon`, `claude-sonnet-5-5-medium`), `f1.f21` (nhãn hiển thị, vd `Gemini Neon (High)`), `f1.f4.f1` / `steps.metadata.f11` (enum số) | **Cao** — hiện diện `18.080/18.081` request hoàn tất (`f19`); khớp tên model trả về từ phiên thử nghiệm. |
| Timestamp (wall-clock UTC) | **Có** | `steps.metadata.f1` (`created_at`) và `steps.metadata.f8` (`completed_at`) dạng `google.protobuf.Timestamp` (`f1=seconds`, `f2=nanos`) | **Cao** — khớp từng giây với `created_at` trong `transcript.jsonl` và dấu thời gian hệ thống ở Phiên A/C. |
| Subagent / phiên cha | **Có** | `gen_metadata.f1.f20` map các khóa `parent_cascade_id`, `root_cascade_id`, `subagent_type` (và `conversation_summaries.db`) | **Cao** — toàn bộ **17/17** subagent trên 421 DB đều có file `.db` riêng trong `conversations/`. Xác nhận lại ở Phiên C: subagent `research` sinh `.db` riêng có `parent_cascade_id = <orig_id>`. |
| Chi phí (`cost_usd`) | **Không** | *(không tồn tại)* | **Cao (đã kiểm vắng mặt)** — không có trường chi phí nào trong `gen_metadata`, `steps`, `trajectory_metadata_blob` hay `conversation_summaries.db`. |

### 1.3 Dữ liệu theo từng lời gọi công cụ (`tool_call`)

- **`[Observed]` Nguồn & độ phủ:**
  - Mọi bước công cụ đều có submessage `steps.metadata.f4` (**23.398** bước trên 421 DB).
  - Trên `agy 1.6.2`, toàn bộ công cụ dùng chung `step_type = 132` (`GENERIC`, **23.013** bước). Dữ liệu lịch sử từ phiên bản cũ hơn còn lưu theo `step_type` riêng: `5` (`CODE_ACTION`: 19), `7` (`GREP_SEARCH`: 54), `8` (`VIEW_FILE`: 116), `9` (`LIST_DIRECTORY`: 23), `17` (`ERROR_MESSAGE` mang `f4`: 5), `21` (`RUN_COMMAND`: 107), `31` (`READ_URL_CONTENT`: 16), `33` (`SEARCH_WEB`: 6), `138` (`ASK_QUESTION`: 1).
- **`[Observed]` Giải mã các trường protobuf cho `tool_call`:**

| Trường cần cho `tool_call` | Có trong `.db`? | Vị trí protobuf | Độ chắc chắn & bằng chứng |
| :--- | :---: | :--- | :--- |
| Tool call ID (do model sinh) | **Có** | `steps.metadata.f4.f1` (`string`, vd `call_...` hoặc `toolu_...`) | **Cao** — khớp 100% với `toolCall.id` trong hook `PreToolUse`/`PostToolUse` ở Phiên A & C. Hiện diện **23.360/23.360**. *(Lưu ý: không duy nhất toàn cục, xem Mục 2.)* |
| Step UUID nội bộ | **Có** | `steps.metadata.f35` (`string`, 32 ký tự hex) | **Cao** — hiện diện **100%** ở 30 DB gần nhất (1.387/1.387), **16.626/23.398** toàn lịch sử; 0 va chạm. |
| Tham chiếu bước gốc | **Có** | `steps.metadata.f20` (`f1=orig_trajectory_id`, `f2=orig_step_idx`, `f4=orig_cascade_id`) | **Cao** — hiện diện **23.398/23.398 (100%)**, 0 va chạm và giữ nguyên qua `/fork`. |
| Tên công cụ | **Có** | `steps.metadata.f4.f2` (`string`, vd `run_command`, `read_file`, `edit_file`) | **Cao** — khớp 100% với `toolCall.name` trong hook Phiên A & C. |
| Thời điểm bắt đầu / kết thúc & loại trừ permission wait | **Có** | `steps.metadata.f1` (tạo bước), `f6` (vào hàng đợi), `f32` (lần đầu `RUNNING`), `f8` (hoàn tất), và **`steps.metadata.f26`** (danh sách `(status_enum, Timestamp)`) | **Cao** — xác minh trực tiếp trên các bước có chờ cấp quyền (`f26` ghi rõ chuỗi `1=PENDING → 2=RUNNING → 9=WAITING_FOR_USER → 2=RUNNING → 3=DONE`). Lấy mốc `status=2` sau `status=9` cuối cùng tới mốc kết thúc (`3`/`6`/`7`) cho thời lượng thực thi thật, không lẫn thời gian chờ người dùng; `f8 - f32 >= 0` đạt **23.384/23.398** (0 âm). |
| Trạng thái thành công / thất bại | **Có** | Cột `steps.status` (`int`) + `steps.error_details` (`blob`: `f2`/`f3` thông báo lỗi) + `exit_code` (với `run_command`) | **Cao** — đối chiếu với `transcript.jsonl`: `2=RUNNING`, `3=DONE`, `4=INVALID`, `5=DONE/CLEARED` (đã chuyển `1→2→3` trước đó), `6=CANCELED`, `7=ERROR` (có `error_details`). |
| `exit_code` của `run_command` | **Có** | `steps.step_payload.f140.f2.f6` là `google.protobuf.Any` có `type_url = "type.googleapis.com/exa.cortex.core.tools.RunCommand"`, trong `value` thì **`f1` (`int32` proto3)** là `exit_code` (vắng khi bằng `0`). Ngoài ra `f140.f2.f1` chứa dòng text `"Command exited with code N."`. | **Cao** — đối chiếu chéo toàn bộ 421 DB: `RunCommand Any.f1` khớp **4.092 / 4.092 (100%, 0 sai lệch, 0 thiếu)** với `exit_code` trong `transcript.jsonl`, và xác nhận trực tiếp ở Phiên A (`true` → vắng `f1`, `false` → `f1 = 1`). **Quan trọng:** 143/143 ca `run_command` có `exit_code != 0` vẫn giữ `steps.status = 3` (`DONE`) và `error_details IS NULL`. |

### 1.4 Vì sao không chọn `transcript.jsonl` thay cho `conversations/*.db`?

- **`[Observed]`** Dù `brain/<id>/.system_generated/logs/transcript.jsonl` là JSON thuần dễ đọc, đối chiếu trên toàn bộ dữ liệu thật cho thấy 4 hạn chế khiến không dùng làm nguồn chính:
  1. Thiếu số token (`0, 0, 0`) ở **7.111 / 18.094** bản ghi `PLANNER_RESPONSE` cũ trong khi `.db` lưu đủ.
  2. `tool_calls` trong `transcript.jsonl` không có `id` (`toolCall.id` luôn `None`), còn bước `GENERIC` không gắn tên công cụ hay `step_uuid`.
  3. Không có chuỗi chuyển trạng thái `f26` (nên không tách được thời gian chờ cấp quyền) và không có `parent_references` để nhận diện phiên `/fork`.
  4. Ghi không đồng bộ tuyệt đối với trạng thái cuối: **586** bước có `status = "RUNNING"` trong `transcript.jsonl` trong khi `.db` đã là `3` (`DONE`).

### 1.5 Kết luận câu hỏi 1

- **`[Observed]` + `[Proposal]`:** Nguồn lịch sử SQLite `conversations/*.db` là **đầy đủ** cho cả `turn_usage` (trừ trường `cache_write` mà bản thân `agy` cũng không lưu/xuất ở đâu) lẫn `tool_call` (đủ ID bền vững, tên, thời lượng loại permission wait, lỗi tool và `exit_code` chính xác 100%). **Pha 2 không cần cài thêm bất kỳ hook nào.**

---

## 2. Hệ thống ID, tính duy nhất, Resume và Fork

### 2.1 Số đo thực tế trên 421 DB lịch sử (`[Observed]`)

| Loại sự kiện | Ứng viên ID & vị trí | Số bản ghi có trường | Số giá trị duy nhất | Trùng trong cùng DB | Trùng giữa >1 DB | Ghi chú |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| Model request | `resp_id` (`gen_metadata.f1.f4.f11` / `steps.metadata.f9.f11`) | 18.084 (`gm`) / 18.089 (`step 15`) | 18.084 / 18.089 | **0** | **0** | Có mặt **100%** trên mọi request hoàn tất (cả Gemini lẫn Claude; chuỗi ID phản hồi từ API). |
| Model request | `gen_metadata.f1.f4.f7` | 17.615 | 17.615 | **0** | **0** | Thiếu trên 466 request Gemini cũ (trong khi `f11` có đủ). |
| Model request | `request_id` (`gen_metadata.f1.f20["request_id"]`, dạng `<trajectory_id>-<seq>`) | 17.879 | 17.879 | **0** | **0** | Thiếu trên 267/18.146 bản ghi cũ. |
| Tool call | `toolCall.id` (`steps.metadata.f4.f1`) | 23.360 | 23.352 | **2** | **6** | **KHÔNG duy nhất!** 8 va chạm đều thuộc dạng ngắn `call_<5–7 chữ số>` (độ dài 10–12 ký tự, do model/phiên bản cũ sinh ngẫu nhiên không gian nhỏ); có ca 2 tool khác hẳn nhau dùng chung 1 ID. |
| Tool call | `step_uuid` (`steps.metadata.f35`, 32 hex) | 16.626 *(28.756 mọi step)* | 16.626 *(28.756)* | **0** | **0** | Có mặt **100%** ở 30 DB mới nhất (`agy` hiện đại), thiếu ở 6.772 tool call từ phiên bản cũ hơn. |
| Tool call | `(orig_trajectory_id, orig_step_idx)` (`steps.metadata.f20.f1`, `f20.f2`) | 23.398 | 23.398 | **0** | **0** | Có mặt **100%** trên toàn lịch sử 421 DB. |
| Hội thoại | `cascade_id` / `trajectory_id` (`trajectory_meta`) | 421 | 421 | — | **0** | 1-1 với tên file `.db`. |

### 2.2 Hành vi khi Resume và Fork

- **Resume (`agy --resume <id>` / `-r` / `-c`) — `[Observed]` (Phiên B nối tiếp Phiên A):**
  - Ghi nối trực tiếp vào **cùng một file `.db`**, giữ nguyên `cascade_id`, `trajectory_id` và toàn bộ các dòng `gen_metadata` (`idx = 0, 1`) và `steps` (`idx = 0..5`) cũ; chỉ thêm `gm[2]` và `steps[6..8]`.
  - **Không** sao chép DB hay nhân bản lịch sử sang file khác.
- **Fork (`/fork` / `/branch`) — `[Upstream]` ([antigravity.google/docs/fork.md](https://antigravity.google/docs/fork.md)) + `[Observed]` (Phiên C):**
  - `[Upstream]`: `/fork` tạo một `conversation_id` mới kèm bản sao lịch sử hội thoại để nhánh mới chạy độc lập.
  - `[Observed]` trên 421 DB lịch sử sẵn có: `0/421` có bản ghi trong `parent_references` (người dùng chưa dùng `/fork` trên tập đó).
  - `[Observed]` khi chạy trực tiếp `/fork` ở Phiên C (đối chiếu 1-1 giữa DB gốc `ORIG` và DB nhánh `FORKED`):
    - `FORKED` sinh file `.db` mới với `cascade_id` mới và `trajectory_id` mới trong `trajectory_meta`.
    - `FORKED` ghi **1 dòng vào bảng `parent_references`** chứa `f1 = <orig_trajectory_id>`, `f2 = <branch_step_idx>`, `f6 = <orig_cascade_id>`.
    - **Toàn bộ lịch sử trước điểm phân nhánh ĐƯỢC SAO CHÉP NGUYÊN XI VỚI CÙNG ID:**
      - `gen_metadata` (`gm[0]`, `gm[1]`): giữ nguyên **cùng `request_id`**, **cùng `resp_id` (`f11`)**, cùng số token và cùng `root_cascade_id` của phiên gốc.
      - `steps` (`step[0..3]`): giữ nguyên **cùng `toolCall.id` (`f4.f1`)**, **cùng `step_uuid` (`f35`)**, và **cùng `metadata.f20` (`orig_trajectory_id`, `orig_step_idx`, `orig_cascade_id`)** của phiên gốc!
  - **Hệ quả thiết kế (`[Proposal]`):** Phải áp dụng đúng nguyên tắc FR-003 của Pha 1: `event_id` **không** chứa `host`, `session_id` (`cascade_id`), `agent_id`; đồng thời khi gặp trùng `event_id` ở nhiều DB thì ưu tiên DB có `COUNT(*) FROM parent_references == 0` (phiên gốc), sau đó tới `cascade_id` nhỏ nhất.

---

## 3. Hooks (`PreToolUse` & `PostToolUse`)

- **`[Upstream]`** Tài liệu chính thức [antigravity.google/docs/hooks.md](https://antigravity.google/docs/hooks.md) (và bản offline đi kèm trong builtin skill `agy-customizations/docs/hooks.md`) mô tả hỗ trợ cấu hình hook ở cấp workspace tại `<workspace>/.agents/hooks.json` ngoài cấp global `$HOME/.gemini/config/hooks.json`, với khóa JSON dạng `camelCase` (protojson).
- **`[Observed]`** Đã xác minh trực tiếp trên `agy 1.6.2`: `.agents/hooks.json` trong thư mục workspace tạm **hoạt động đầy đủ** (không chạm `$HOME/.gemini/config/hooks.json`), bắt được cả 6 loại sự kiện (`SessionStart`, `PreInvocation`, `PreToolUse`, `PostToolUse`, `PostInvocation`, `Stop`) cho cả phiên chính lẫn subagent (subagent phát sự kiện với `conversationId != rootConversationId`).

### 3.1 Khuôn payload thực tế (`[Observed]`, giá trị giả định)

**Trường chung có mặt trong mọi hook payload** *(lưu ý: `rootConversationId` có mặt trên thực tế ở `agy 1.6.2` dù chưa được liệt kê trong ví dụ Common Fields của `hooks.md`)*:
```json
{
  "conversationId": "11111111-2222-4333-8444-555555555555",
  "rootConversationId": "11111111-2222-4333-8444-555555555555",
  "cwd": "/path/to/workspace",
  "workspacePaths": ["/path/to/workspace"],
  "transcriptPath": "$HOME/.gemini/antigravity-cli/brain/11111111-2222-4333-8444-555555555555/.system_generated/logs/transcript_full.jsonl",
  "artifactDirectoryPath": "$HOME/.gemini/antigravity-cli/brain/11111111-2222-4333-8444-555555555555",
  "modelName": "gemini-4-neon-high",
  "lastUserInput": "<prompt text>",
  "hookEventName": "PreToolUse"
}
```

**1) `PreToolUse` (bổ sung lên trường chung):**
```json
{
  "hookEventName": "PreToolUse",
  "stepIdx": 2,
  "toolCall": {
    "id": "call_1000000000000000001",
    "name": "run_command",
    "args": {
      "CommandLine": "true",
      "WaitMsBeforeAsync": 5000,
      "toolSummary": "Run example command"
    }
  }
}
```

**2) `PostToolUse` — công cụ thành công (`run_command` chạy `true`, exit `0`):**
```json
{
  "hookEventName": "PostToolUse",
  "stepIdx": 2,
  "toolCall": {
    "id": "call_1000000000000000001",
    "name": "run_command",
    "args": { "CommandLine": "true", "WaitMsBeforeAsync": 5000, "toolSummary": "Run example command" }
  },
  "error": "",
  "result": "Command exited with code 0.\n\nNo output from the command."
}
```

**3) `PostToolUse` — lệnh shell thất bại (`run_command` chạy `false`, exit `1`):**
```json
{
  "hookEventName": "PostToolUse",
  "stepIdx": 3,
  "toolCall": {
    "id": "call_1000000000000000002",
    "name": "run_command",
    "args": { "CommandLine": "false", "WaitMsBeforeAsync": 5000, "toolSummary": "Run failing command" }
  },
  "error": "",
  "result": "Command exited with code 1.\n\nNo output from the command."
}
```

**4) `PostToolUse` — công cụ thất bại ở tầng tool (`read_file` file không tồn tại):**
```json
{
  "hookEventName": "PostToolUse",
  "stepIdx": 4,
  "toolCall": {
    "id": "call_1000000000000000003",
    "name": "read_file",
    "args": { "Path": "/path/to/missing.txt" }
  },
  "error": "file does not exist",
  "result": ""
}
```

### 3.2 Trả lời cụ thể cho câu hỏi 3 (`[Observed]`)

- **Cách nhận diện thất bại trong `PostToolUse`:**
  - Nếu là lỗi ở tầng công cụ (ví dụ `read_file` không thấy file): `"error"` là chuỗi **khác rỗng** (và `"result"` là `""`).
  - Nếu là `run_command` thoát mã khác `0`: **`"error"` vẫn là `""`** (khác với ví dụ `"error": "exit status 1"` trong tài liệu `hooks.md`!). Phải kiểm tra thêm chuỗi `"result"` (trái với ghi chú trong `hooks.md` rằng hook không nhận kết quả gốc) khớp mẫu `Command exited with code (-?\d+)` với `code != 0`.
- **Có trường duration không?** **Không.** Không có trường `duration`, `durationMs` hay timestamp thực thi nào trong payload `PreToolUse` / `PostToolUse`. (Muốn đo độ trễ qua hook buộc phải tự lưu mốc thời gian ở `PreToolUse` rồi trừ ở `PostToolUse`, và độ trễ đó sẽ lẫn cả thời gian chờ cấp quyền nếu `PreToolUse` chạy trước hộp thoại xác nhận.)
- **Thiếu token/usage:** Ngay cả `PreInvocation` / `PostInvocation` cũng chỉ có `invocationNum` và `initialNumSteps`, không có token hay chi phí.

---

## 4. `statusLine`

- **`[Upstream]`** Tài liệu chính thức [antigravity.google/docs/cli/statusline.md](https://antigravity.google/docs/cli/statusline.md) mô tả `statusLine` nhận JSON qua `stdin`, bị giới hạn tần suất tối đa **1 lần / 300 ms** (timeout 5 s), và liệt kê các trường gồm `context_window`, `subagents`, `quota`, cùng đối tượng `cost` (`total_usd`, `subagent_usd`, `estimated` — *"omitted until a cost is reported"*).
- **`[Observed]`** Trên `agy 1.6.2` với cờ phiên `--settings <tmp>/settings.json`:
  - **Không** chạy ở chế độ headless `-p` (0 lần gọi ở Phiên A).
  - Chạy ở chế độ TUI tương tác (bắt được **29** snapshot ở Phiên C trong 51,5 giây, qua đầy đủ các pha `authenticating` → `idle` → `working` → gọi subagent → `idle` → `/fork`).

### 4.1 Khuôn payload thực tế (`[Observed]`, giá trị giả định)

```json
{
  "cwd": "/path/to/workspace",
  "session_id": "11111111-2222-4333-8444-555555555555",
  "conversation_id": "11111111-2222-4333-8444-555555555555",
  "conversation_title": "Example Task Title",
  "transcript_path": "$HOME/.gemini/antigravity-cli/brain/11111111-2222-4333-8444-555555555555/.system_generated/logs/transcript.jsonl",
  "model": {
    "id": "Gemini Neon (High)",
    "display_name": "Gemini Neon (High)",
    "effort": "high"
  },
  "workspace": {
    "current_dir": "/path/to/workspace",
    "project_dir": "/path/to/workspace"
  },
  "version": "1.6.2",
  "context_window": {
    "total_input_tokens": 28852,
    "total_output_tokens": 202,
    "context_window_size": 1048576,
    "used_percentage": 5.63515625,
    "remaining_percentage": 94.36484375,
    "current_usage": {
      "input_tokens": 2653,
      "output_tokens": 54,
      "cache_creation_input_tokens": 0,
      "cache_read_input_tokens": 18954
    }
  },
  "exceeds_200k_tokens": false,
  "product": "antigravity",
  "quota": {
    "3p-5h": { "remaining_fraction": 1 },
    "3p-weekly": { "remaining_fraction": 0.5, "reset_time": "2026-12-24T00:00:00Z", "reset_in_seconds": 100000 },
    "gemini-5h": { "remaining_fraction": 0.5, "reset_time": "2026-12-22T12:00:00Z", "reset_in_seconds": 7200 },
    "gemini-weekly": { "remaining_fraction": 0.7, "reset_time": "2026-12-27T00:00:00Z", "reset_in_seconds": 400000 }
  },
  "agent_state": "idle",
  "vcs": { "type": "git" },
  "cycle_mode": "auto",
  "sandbox": { "enabled": false },
  "subagents": [
    {
      "name": "research",
      "role": "Example subagent role",
      "model": "Gemini Neon (High)",
      "status": "running"
    }
  ],
  "plan_tier": "Google AI Pro",
  "email": "user@example.invalid",
  "terminal_width": 120
}
```

### 4.2 Trả lời cụ thể cho câu hỏi 4 (`[Observed]`)

1. **`cost` có mặt không?** **Không** trên tài khoản gói thuê bao `plan_tier: "Google AI Pro"` — vắng mặt ở **29/29** snapshot ngay cả sau khi hoàn tất nhiều model request và 1 subagent. *(Lưu ý kỹ thuật cho `bin/usage/antigravity.py`: mã hiện tại đang đọc `cost.total_cost_usd`, trong khi `[Upstream]` `statusline.md` đặt tên là `cost.total_usd` và `cost.subagent_usd`.)*
2. **`current_usage` là của 1 request hay cộng dồn?** **Đúng 1 request (request hoàn tất gần nhất của phiên chính).** Đối chiếu Phiên C với DB:
   - Sau request 0 (`gm[0]`): `current_usage = {input_tokens: 21220, output_tokens: 148, cache_creation_input_tokens: 0, cache_read_input_tokens: 0}`.
   - Sau request 1 (`gm[1]`): `current_usage = {input_tokens: 2653, output_tokens: 54, cache_creation_input_tokens: 0, cache_read_input_tokens: 18954}` — số giảm theo đúng lượt mới nhất, không cộng dồn.
   - **Phát hiện phụ về `total_input_tokens` và `total_output_tokens`:** `total_output_tokens` (`148 → 202 = 148 + 54`) là tổng output cộng dồn của phiên chính, còn `total_input_tokens` (`28527 → 28852`) **không phải** tổng input cộng dồn (`21220 + 2653 = 23873`) mà khớp chính xác với `gen_metadata.f1.f9.f10.f1` (ước lượng kích thước context hiện tại để chia cho ngưỡng auto-compaction `512000` ra `used_percentage = 5.635%`).
3. **Có phủ subagent không?** **Không phủ token của subagent.** Trong Phiên C, subagent `research` chạy hoàn tất 1 request (`14.856 input / 4.854 output` xác nhận qua DB riêng của subagent và hook `Stop` của subagent), nhưng trên toàn bộ snapshot `statusLine` của phiên chính, `subagents[]` chỉ liệt kê `{name, role, model, status}` mà không có token, còn `current_usage`, `total_input_tokens`, `total_output_tokens` không thay đổi dù chỉ 1 token.
4. **Kết luận cho telemetry:** Do chỉ chạy ở TUI (bỏ sót `-p`), bị throttle 300 ms (có thể bỏ sót lượt nhanh giữa 2 lần vẽ), không có token subagent và không có `cost` trên gói thuê bao, `statusLine` **không phù hợp** làm nguồn thu thập telemetry (giữ nguyên làm thanh hiển thị TUI như với Claude).

---

## 5. Đề xuất chốt cho Pha 2 (`[Proposal]`)

### 5.1 Nguồn duy nhất

- Xây dựng `bin/usage/agy_ingest.py` (stdlib only, gồm bộ giải mã protobuf wire-format tối giản ~40 dòng như chuẩn FR) quét chỉ-đọc (`sqlite3.connect(f"file:{path}?mode=ro", uri=True)`) toàn bộ:
  - `$HOME/.gemini/antigravity-cli/conversations/*.db` (`profile = "default"`)
  - `$HOME/.gemini-profiles/<profile>/.gemini/antigravity-cli/conversations/*.db` (`profile = <profile>`)
- **Không** cài thêm hook cho `agy` (`$HOME/.gemini/config/hooks.json` giữ nguyên), **không** ghi telemetry từ `bin/usage/antigravity.py` (`statusLine`).
- Giải quyết `repo` từ `trajectory_metadata_blob` (`f1`/`f7` bỏ tiền tố `file://`, đưa qua `telemetry.repo_name(...)`).
- Giải quyết `session_id` / `agent_id` / `is_sidechain`:
  - Phiên chính: `session_id = cascade_id`, `agent_id = null`, `is_sidechain = false`.
  - Subagent (khi `gen_metadata.f1.f20` có `parent_cascade_id` hoặc `root_cascade_id != cascade_id`, fallback tra `conversation_summaries.db`): `session_id = root_cascade_id` (hoặc `parent_conversation_id`), `agent_id = cascade_id`, `is_sidechain = true`.
- Xử lý bản ghi đang chạy dở (tương đương FR-010):
  - `turn_usage`: chỉ xuất khi `steps.status == 3` (`DONE`) và có `steps.metadata.f9.f11` (hoặc file `.db` đứng yên > 1 giờ). Nếu còn request/step ở `status = 2` (`RUNNING`) thì chưa lưu bookmark mtime/size của DB đó.
  - `tool_call`: chỉ xuất khi `steps.status` thuộc nhóm đã kết thúc (`3`, `5`, `6`, `7`).

### 5.2 Công thức `event_id` (tất định, không chứa `host`/`session_id`/`agent_id`, an toàn khi `/fork`)

Sử dụng `telemetry.event_id(...)` (`sha256` lấy 24 ký tự hex đầu, tiền tố `v1`):

- **`turn_usage`:**
  - Chính (phủ 100% request hoàn tất): `sha256("v1|agy|turn_usage|" + resp_id)[:24]` với `resp_id = steps.metadata.f9.f11` (trùng `gen_metadata.f1.f4.f11`).
  - Fallback nếu thiếu `f11`: `sha256("v1|agy|turn_usage_req|" + request_id)[:24]` (`gen_metadata.f1.f20["request_id"]`), sau cùng `sha256("v1|agy|turn_usage_step|" + f"{orig_trajectory_id}:{orig_step_idx}")[:24]`.
- **`tool_call`:**
  - Chính (phủ 100% `agy 1.6.2`, 0 va chạm, giữ nguyên qua `/fork`): `sha256("v1|agy|tool_call|" + step_uuid)[:24]` với `step_uuid = steps.metadata.f35`.
  - Fallback cho DB phiên bản cũ thiếu `f35` (phủ 6.772/23.398 còn lại, 0 va chạm, giữ nguyên qua `/fork`): `sha256("v1|agy|tool_call_step|" + f"{orig_trajectory_id}:{orig_step_idx}")[:24]` với cặp `(f20.f1, f20.f2)` từ `steps.metadata.f20`.
  - Trường `tool_use_id` trong sự kiện JSONL vẫn lưu `steps.metadata.f4.f1` (`toolCall.id`) để tra ngược, nhưng **không** dùng làm đầu vào `event_id`.
- **Phân giải khi trùng `event_id` do `/fork`:** giữ DB có `COUNT(*) FROM parent_references == 0` (phiên gốc), sau đó chọn `cascade_id` nhỏ nhất theo thứ tự từ điển (không phụ thuộc thứ tự duyệt file).

### 5.3 Cách nhận diện tool lỗi và đo độ trễ

- **Nhận diện thất bại (`ok`, `error_kind`, `exit_code`):**
  1. `steps.status == 7` (`ERROR`) hoặc `error_details IS NOT NULL`: `ok = false`, `error_kind = "tool_error"` (có thể tinh chỉnh `permission_denied` / `rejected` từ tiền tố `error_details.f2` mà không lưu nội dung).
  2. `steps.status == 6` (`CANCELED`): `ok = false`, `error_kind = "interrupted"`.
  3. `run_command` (`step_type = 132`, `steps.status in (3, 5)`): giải mã `step_payload.f140.f2.f6` (`type_url == "type.googleapis.com/exa.cortex.core.tools.RunCommand"`), đọc `value.f1` làm `exit_code` (mặc định `0` nếu trường vắng theo proto3; fallback regex `r"Command exited with code (-?\d+)"` trên đầu `f140.f2.f1`). Nếu `exit_code != 0` → `ok = false`, `error_kind = "exit_nonzero"`, `exit_code = N`.
  4. Các trường hợp `steps.status in (3, 5)` còn lại: `ok = true`, `error_kind = null`, `exit_code = null` (hoặc `0` với `run_command`).
- **Độ trễ (`duration_ms`, `duration_source`):**
  1. Từ chuỗi chuyển trạng thái `steps.metadata.f26`: lấy mốc vào `status = 2` (`RUNNING`) cuối cùng (sau mọi mốc `status = 9` `WAITING_FOR_USER`) tới mốc kết thúc (`3`/`6`/`7`) → `duration_source = "call_started_delta"` (không lẫn thời gian chờ cấp quyền).
  2. Fallback `steps.metadata.f8 - steps.metadata.f32` → `duration_source = "timestamp_delta"` (nếu bước có qua `status = 9` thì ghi rõ nguồn này vì có lẫn thời gian chờ).
  3. Thiếu mốc thời gian → `duration_ms = null`, `duration_source = "unknown"`.

### 5.4 Nguồn chi phí & ánh xạ token

- **Ánh xạ token vào khuôn sự kiện v1 (FR-004):**
  - `input_new = f2`, `cache_read = f5`, `cache_write = 0`, `cache_write_5m = 0`, `cache_write_1h = 0`, `tokens_in = f2 + f5`, `tokens_out = f3` (đã gồm thinking).
  - `provider`: `"google"` (hoặc `"gemini"`) khi model bắt đầu bằng `gemini-`, `"anthropic"` khi bắt đầu bằng `claude-`, `"local"` khi khớp `AGENT_TELEMETRY_LOCAL_MODELS`, ngược lại `"unknown"`.
- **Nguồn chi phí (`cost_source` theo FR-005):**
  - Vì SQLite DB không lưu chi phí và `statusLine` trên gói thuê bao cũng không phát `cost`, Pha 2 tính per-request từ token × `bin/usage/rates.json` (`cost_source = "estimated"`).
  - Model chưa có giá chính thức trong `rates.json` (vd các mã `gemini-4-hydrogen`, `gemini-4-carbon`, `gemini-4-helium` hoặc model mới) phải ghi `cost_usd = null`, `cost_source = "unpriced"` để `report.py` tự định giá lại khi bảng giá được cập nhật.
  - Chuẩn hóa tên model `gen_metadata.f1.f19` (bỏ hậu tố mức effort `-low` / `-medium` / `-high` / `-thinking` / `-tiered`) trước khi tra `rates.json`.

### 5.5 Những điểm còn chưa xác minh / giới hạn đã biết

1. **Đối tượng `cost` trong `statusLine` trên gói PAYG / Enterprise / BYOK:** chưa quan sát được trên máy này vì tài khoản chạy gói `Google AI Pro` (29/29 snapshot không có trường `cost`). Mô tả `cost.{total_usd, subagent_usd, estimated}` hiện chỉ dựa trên `[Upstream]` [statusline.md](https://antigravity.google/docs/cli/statusline.md).
2. **`cache_write` của model Claude gọi qua `agy`:** đã xác minh không có trường riêng trong 521 request Claude trên SQLite DB; phần ghi cache nằm gộp trong `input_new` (`f2`) nên chi phí ước tính cho Claude qua `agy` sẽ thấp hơn nhẹ so với giá thực (phần write 1,25× bị tính ở mức 1×).
3. **Tác động của `agy conversations compact`:** chưa chạy thử lệnh `compact` trên dữ liệu thật để tránh biến đổi DB của người dùng; chưa kiểm chứng liệu `compact` có đánh lại `steps.idx` hay giữ nguyên `metadata.f20` / `metadata.f35` (dùng `f35` làm khóa chính đã giảm rủi ro này vì là UUID gắn theo bước).
4. **Dạng `step_type = 21` (107 lời gọi `RUN_COMMAND` cũ):** chưa đối chiếu hoàn toàn vị trí trường `exit_code` bên trong `step_payload.f28` của định dạng cũ này (`agy 1.6.2` đã chuyển hoàn toàn sang `step_type = 132` với `exa.cortex.core.tools.RunCommand`).
5. **Bảng giá chính thức của dòng model Gemini 4 (`gemini-4-neon`, `gemini-4-hydrogen`, `gemini-4-carbon`, `gemini-4-helium`):** cần kiểm tra lại trước khi ghi đơn giá vào `bin/usage/rates.json` ở Pha 2 (hiện `rates.json` chỉ có một dòng `gemini-4-neon` tạm bằng giá `gemini-2.5-flash`).
6. **Đọc đồng thời DB đang ở chế độ SQLite WAL:** cần kiểm thử trong `test-telemetry.sh` của Pha 2 trường hợp mở `file:PATH?mode=ro` khi một phiên `agy` đang ghi `-wal`/`-shm` song song (nếu gặp `SQLITE_BUSY` hoặc quyền đọc WAL thì fail-open bỏ qua tới lần quét kế tiếp hoặc sao chép sang thư mục tạm).
7. **Ổn định schema protobuf nội bộ qua các bản nâng cấp `agy`:** các số trường protobuf trong `conversations/*.db` không có cam kết tương thích ngược công khai trong tài liệu `[Upstream]`; bộ quét Pha 2 cần fail-open và gắn test hồi quy bằng fixture protobuf thật ẩn danh.
