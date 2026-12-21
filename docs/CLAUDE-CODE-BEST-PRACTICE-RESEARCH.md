# shanraisshan/claude-code-best-practice và my-agent-harness

Khảo sát ngày 2026-12-20, commit nguồn `f903610` (MIT, 74.264 sao, tạo 2025-10-31, push cùng ngày khảo sát). Đối chiếu với `my-agent-harness` tại `d58df5f`.

Ba agent đọc song song, chỉ đọc: tips, reports và best-practice; 8 transcript video; hook, settings và RPI. Người điều phối mở lại mã, phần lớn dòng nguồn được dẫn và docs chính thức tại `code.claude.com` trước khi xếp hạng.

## 1. Nhận xét chung

Repo là bộ ghi chú và ví dụ cấu hình, không phải thư viện để cài. Giá trị nằm ở `tips/`, `videos/` và bảng hook. Không thêm nó làm dependency.

Số liệu trong repo có chỗ đã cũ, nên phải kiểm docs chính thức trước khi dùng:

| Repo ghi | Docs chính thức ngày 2026-12-20 |
|---|---|
| Ngân sách mô tả skill mặc định 15.000 ký tự | 1% cửa sổ ngữ cảnh, mức dự phòng 8.000 ký tự; khi tràn, mô tả của skill ít dùng bị bỏ trước ([skills](https://code.claude.com/docs/en/skills), [env-vars](https://code.claude.com/docs/en/env-vars)) |
| 30 event trong README hook, 33 trong `CLAUDE.md` | 35 event trong bảng ở trang [hooks](https://code.claude.com/docs/en/hooks) |
| Đo lượt dùng skill bằng hook `PreToolUse` | `PreToolUse` bỏ sót lúc người dùng gõ thẳng `/skill`; đường đó phát event `UserPromptExpansion` ([hooks](https://code.claude.com/docs/en/hooks)) |

## 2. Nên làm

Xếp theo giá trị trên chi phí.

1. **Cập nhật danh sách event hook.** `bin/harness-validate.py:27` và `bin/harness-doctor.py:25` chỉ biết 12 event, docs có 35. Validator báo cấu hình hợp lệ là "không hợp lệ": chạy với `.claude/settings.json` của repo nguồn ra 18 lỗi sai. Tách danh sách theo client, vì Codex có tập event riêng. Chi phí nhỏ. Cần làm trước mục 2.
2. **Đo skill thật sự được gọi.** `skill-hint.log` chỉ ghi lần gợi ý; R4 chỉ khớp `Write|Edit|MultiEdit|Bash`. Ghi hai đường: tool `Skill` (model gọi) và `UserPromptExpansion` (người gõ). Chỉ lưu tên skill, thời điểm, mã phiên; không lưu prompt hay tham số. `harness-reflect.py` so gợi ý với lượt gọi. Trước khi viết, thử `/skill-doctor` có sẵn (cần Claude Code từ 2.1.252): nếu đủ thì chỉ cần phần so với gợi ý. Chi phí vừa.
3. **Thêm mục "Patterns to follow / legacy patterns to avoid" vào SPEC của `/propose`.** Chặn agent tìm trúng code cũ rồi nhân rộng. Nguồn: `videos/claude-dex-mlops-community-24-mar-26.md:113`. Chi phí nhỏ.
4. **Giấu mục tiêu khỏi agent nghiên cứu hiện trạng code.** Một ngữ cảnh sinh câu hỏi từ yêu cầu; ngữ cảnh mới chỉ nhận câu hỏi. Biết trước định xây gì thì kết quả lẫn ý kiến. Thêm thành nhánh tuỳ chọn trong `skills/research`. Nguồn: cùng file, dòng 51 và 87. Chi phí nhỏ.
5. **`qc-code` nạp quy ước repo và chạy ở ngữ cảnh mới.** Người làm tự tra quy ước khi cần; người review được đưa thẳng quy ước cùng diff. Nguồn: `videos/claude-matt-pocock-24-apr-26.md:249,327,339`. Chi phí nhỏ.
6. **Rà plan độc lập trước khi giao agent.** Chỉ áp dụng cho thay đổi nhiều hệ thống hoặc agent nhận việc thiếu ngữ cảnh. Reviewer ghi phát hiện kèm `file:dòng`; tác giả xử lý. Đổi phạm vi thì quay lại `/propose`. Khác bản gốc: reviewer không tự chèn pha vào plan. Nguồn: `development-workflows/cross-model-workflow/cross-model-workflow.md`. Chi phí nhỏ, thêm một lượt review mỗi lần dùng.

### Trạng thái triển khai (2026-12-20)

- [x] Mục 1: `harness-validate.py` có danh sách riêng cho Claude Code (35 event) và Codex (14 event), chọn theo đường dẫn file. `harness-doctor.py` dùng danh sách Codex; `test-skills.sh` kiểm hai bản khớp nhau.
- [x] Mục 2, làm khác đề xuất: không thêm hook. `/skill-doctor` và khoá `skillUsage` trong `~/.claude.json` đã có số lượt dùng, nên `harness-reflect.py` chỉ đọc khoá đó và so với `skill-hint.log`. Khoá này không có trong tài liệu: thiếu hoặc đổi dạng thì báo "không rõ", không kết luận. Chỉ có tổng tích luỹ và lần dùng cuối.
- [x] Mục 3, 4, 5: sửa `propose`, `research`, `qc-code`.
- [x] Mục 6: bước 6b tuỳ chọn trong `/plan`: reviewer chưa viết plan chỉ trả phát hiện kèm `file:dòng`, không sửa plan.

## 3. Để sau, cần bằng chứng hoặc nhu cầu

- **Đưa luật chặn `--no-verify` vào repo.** Máy đang dùng đã chặn bằng `permissions.deny` trong `~/.claude/settings.json` (gồm cả dạng `git -C` và `rtk git`), nhưng `profiles/personal/settings.json` không có khoá này, nên dựng máy mới sẽ mất. Codex chỉ có văn xuôi. Hai cách: chép danh sách deny vào hồ sơ (phải sửa `bin/profile.py` để gộp thay vì ghi đè cả khoá `permissions`), hoặc thêm rule vào `policy.yaml` dùng chung cho Claude và Codex. Docs nói rõ deny so theo chữ của lệnh, không phải ranh giới an toàn. Audit log của ba repo đang dùng harness không có lần bỏ hook thật nào, nên chưa gấp.
- **Đo ngân sách mô tả skill trong `harness-doctor`.** 38 skill tự kích hoạt có tổng khoảng 16.100 ký tự mô tả khi cài đủ; `skillOverrides` của hồ sơ cá nhân hạ còn khoảng 9.100 (số sau do lane A đo, chưa đo lại). `/doctor` và `/skill-doctor` đã đo sẵn. Việc rẻ hơn: rút gọn `agent-reach` (1.351 ký tự) và `teach-me` (1.024).
- **Mục `Gotchas` trong skill.** Chỉ 10/59 skill có. Thêm khi gặp lỗi thật, không viết hàng loạt.
- **`context: fork`** cho `impact-check`. Có trong docs, nhưng chưa biết Codex, OpenCode và Antigravity xử lý trường lạ thế nào.
- **Chọn model mạnh hơn cho selector của `skill-eval`** và chạy lặp ít nhất 3 lượt. Script đã có tham số riêng cho selector; đây là việc chạy thử, không phải viết mã.
- **Đánh dấu plan đã xong** (`status: done` hoặc chuyển vào archive) để agent sau không đọc nhầm spec cũ.
- **Dùng subagent không có quyền ghi để tóm tắt trang web lạ**; bổ sung cho RULE-05 của `web-crawl`, không thay thế.
- **Audit sau thực thi cho Codex.** Hiện Codex chỉ có `PreToolUse`, nên log chỉ có lần bị chặn.
- **`paths:` cho rule theo ngôn ngữ** do `rules-pull.py` nạp. Không dùng cho Browser Policy: rule có `paths:` chỉ nạp khi agent đọc hoặc sửa file khớp, nên sẽ vắng mặt lúc chạy lệnh mở trình duyệt.

## 4. Không áp dụng

- Playwright MCP và Chrome extension: trái R22.
- Hook phát âm thanh và ghi nguyên payload: R4 đã ghi có che bí mật.
- Gọi model từ hook: trái nguyên tắc hook 0 token.
- Hook theo skill (`/careful`, `/freeze`): Claude Code có hỗ trợ, nhưng generator chưa có khái niệm phạm vi skill, và khoá Edit/Write không chặn được ghi qua Bash.
- Bốn file bắt buộc và sơ đồ vai trò của RPI: `/propose` và `/plan` đã có yêu cầu, tiêu chí đo và lệnh kiểm.
- Skill rà kiến trúc "deep module": đã có skill `codebase-design` cài ngoài repo.
- Ngưỡng cứng 150–200 chỉ thị: diễn giả dẫn lại một bài năm 2025 và tự nói con số có thể đã tăng.

## 5. Hai quan điểm trái nhau, chưa có số đo để chọn

- **Khung chặt hay mục tiêu thoáng trong skill.** Thariq (Anthropic) khuyên nêu mục tiêu và ràng buộc, tránh từng bước cứng. Nhiều skill ở đây dùng khung `W01..W06`. Có thể so A/B bằng `skill-eval` trên 1–2 skill.
- **Model mạnh cho mọi việc hay chia vai.** Boris Cherny dùng model mạnh nhất từ đầu; Matt Pocock dùng Sonnet viết, Opus review.

## Chưa xác minh

- Chưa thử payload thật của `UserPromptExpansion` và tool `Skill` trên máy; không còn cần cho mục 2.
- Chưa đo ba skill đã sửa (mục 3, 4, 5) có cho kết quả tốt hơn không.
- Không đề xuất nào ở mục 2 có số đo hiệu quả từ nguồn; đó là kinh nghiệm của diễn giả.
- Chưa đọc: `changelog/`, `presentation/`, `video-studio/`, demo weather/time, hai báo cáo về Chrome DevTools và weather reporter, và các repo workflow được liệt kê trong README nguồn.
