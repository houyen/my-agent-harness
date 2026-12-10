# Spotify Shunt và my-agent-harness

Khảo sát ngày 2026-12-10 trên checkout `main` tại `ae52cb6`. Đề xuất ưu tiên là ghi rõ cách agent tiếp tục sau khi một hook chặn, rồi thử trên R22 và R20 hiện có. Xem giảm context khi đọc hàng loạt là một thử nghiệm riêng.

## Bài viết và cách Shunt thực sự chạy

ByteByteGo mô tả việc Spotify chuyển một số tác vụ đọc và sinh boilerplate sang worker thông qua Portal. Đoạn “Hooks, Scripts and Skills” đáng áp dụng vì mô tả một đường đi hoàn chỉnh sau quyết định của hook. [ByteByteGo](https://blog.bytebytego.com/p/how-spotify-used-portal-to-reduce), [bài gốc của Spotify](https://engineering.atspotify.com/2026/9/portal-by-spotify-cut-my-claude-code-token-usage-by-90).

| Thành phần | Shunt làm gì | Bài học cho harness |
|---|---|---|
| Hook | `PreToolUse` kiểm tra lượt đọc trên ngưỡng mặc định 350 dòng rồi trả lý do và chỉ tới `/bulk-reader`. Lượt Read có offset hoặc limit được cho qua. Hook Bash nhận diện các lệnh đọc phổ biến và bỏ qua chuỗi có dấu pipe hoặc chuyển hướng đầu ra. | Mô tả rõ tool, điều kiện kích hoạt và đường tiếp tục. Phạm vi bắt được phụ thuộc adapter và mẫu lệnh. |
| Script | `bulk-read` nhận câu hỏi và đường dẫn, đóng gói nguồn rồi gọi AiKA. `code-write` nhận spec, file tham chiếu và đích tùy chọn. Wrapper xử lý response, lỗi và báo usage qua stderr. | Cho agent một CLI có tham số và đầu ra ổn định khi thao tác có nhiều bước lặp lại. Dùng CLI hiện có trước khi thêm wrapper. |
| Skill | Chỉ lúc nào nên gọi script, cách truyền tham số và lúc cần quay lại đọc nguyên văn nguồn. Code writer được gợi qua skill. Hook ép tuyến chỉ dành cho bulk reader. | Mỗi skill có thể chỉ dẫn cách phục hồi và kiểm chứng. Lệnh ngắn trong thông báo chặn vẫn cần chạy được nếu profile cài thiếu skill. |

Nguồn mã được chốt tại cùng một commit. [Hook Read](https://github.com/spotify/portal-ai-plugins/blob/aa252eb21df5bbf32b0beb45f84a2c03341ccad8/plugins/shunt/hooks/check-file-size), [hook Bash](https://github.com/spotify/portal-ai-plugins/blob/aa252eb21df5bbf32b0beb45f84a2c03341ccad8/plugins/shunt/hooks/check-bash-read), [Shunt README](https://github.com/spotify/portal-ai-plugins/blob/aa252eb21df5bbf32b0beb45f84a2c03341ccad8/plugins/shunt/README.md).

## Áp dụng trước cho hai rule đang có

README hiện chia theo policy, bundled skills và machine profile. Giữ cấu trúc đó để giải thích cách cài. Bổ sung một bảng mô tả **hành vi lúc chạy** ngay dưới mục rule trong hai README. Mỗi hàng ghi event/tool theo client, điều kiện chặn, lệnh tiếp theo, skill nếu có và bằng chứng kiểm tra. Đặt chi tiết dài trong skill hoặc tài liệu đã có. [Kiến trúc và bảng rule hiện tại](../README.md#how-the-pieces-fit), [policy](../policy.yaml).

- **R22 là pilot phù hợp nhất.** Hook Claude đã đưa ra ba tuyến gồm Moli, browser-use và Orca. Codex hiện trả một câu chỉ tới Orca. Đề xuất dùng cùng mô tả policy cho cả hai adapter và đưa lựa chọn ngắn theo mục đích. Đọc bài hoặc docs dùng `moli fetch <url> --dump markdown --wait domstable` và skill `web-crawl`. Kiểm tra UI tương tác dùng `orca tab create --url <url> --json` và skill `playwright-verify`. Luồng nhiều bước giữ hướng dẫn browser-use hiện có. Mẫu này cải thiện đường phục hồi mà không cần thêm rule. [Claude handler](../bin/harness-events.py#L276), [Codex adapter](../bin/codex-hook.py#L125), [web-crawl](../skills/web-crawl/SKILL.md), [playwright-verify](../skills/playwright-verify/SKILL.md).
- **R20 là mẫu thứ hai cho lỗi xác định được.** Validator đã trả lỗi cụ thể cho YAML/frontmatter và body. Sau khi sửa patch, agent có thể chạy `python3 <đường-dẫn-validator>/llmwiki-validate.py files <file>` trên bản đã lưu. Tài liệu mẫu nên đặt ở phần Self-Docs hiện có. Nếu KnowledgeLib được cài, có thể trỏ thêm tới phần tham chiếu của nó. Giữ một validator dùng chung cho hook/CLI và kiểm tra file qua đường dẫn phù hợp với cách cài hiện hữu. [Policy R20](../policy.yaml#L63), [validator](../bin/llmwiki-validate.py#L192), [Self-Docs](../README.vi.md#knowledgelib--self-docs-r19r21).
- **Kiểm tra đường phục hồi khi triển khai.** Dùng fixture của hai adapter để kiểm cả trường hợp hợp lệ và bị chặn. Trong phiên sạch có hook được bật, chạy fixture bị chặn rồi xác minh agent chọn được đường phục hồi đúng ngay cả khi skill chưa cài. `plan → replay` hiện dùng được để xem thay đổi phạm vi quyết định trên dữ liệu Claude lịch sử, với giới hạn nêu trong README. Adapter Codex hiện trả JSON deny nhưng không ghi quyết định qua `record_decision`, nên dùng transcript hoặc fixture của Codex cho lượt thử. Cơ chế trả lý do theo giao thức vẫn thuộc từng adapter. [Replay](../README.md#preview-the-consequences-before-installing-plan--replay), [Claude hooks](https://code.claude.com/docs/en/hooks#pretooluse), [Codex hooks](https://learn.chatgpt.com/docs/hooks#pretooluse).

## Các ý ngoài Hooks, Scripts and Skills

| Phần của bài | Áp dụng cho harness | Ưu tiên |
|---|---|---|
| Chi phí của vòng lặp agent | Một câu hỏi ngắn vẫn có thể kéo nhiều file và output tool vào context. Dùng `rg` để tìm vị trí rồi đọc đoạn nguồn, RTK để rút gọn output được hỗ trợ. Hai bước xử lý hai nguồn phình context khác nhau. | Dùng ngay trong hướng dẫn đọc repo. |
| Phân việc trong cùng phiên | Agent chính giữ câu hỏi, quyết định và sửa code. Một worker chỉ nhận tác vụ có thể mô tả bằng câu hỏi hẹp và kiểm được. Ví dụ với harness, tìm nơi R22 trả lý do ở mỗi client và nơi ghi quyết định. Thử baseline tìm kiếm trực tiếp trước vì câu này có thể giải được bằng `rg`. | Thử nghiệm khi tìm kiếm trực tiếp tốn nhiều lượt. |
| AiKA modes | Bài học là đặt tên ổn định cho một năng lực và tách cấu hình model, prompt, quyền tool khỏi bên gọi. Nếu có worker, pin phiên bản cấu hình khi đo, truyền danh sách file rõ ràng, mặc định chỉ đọc và cấp ít quyền tool nhất cần thiết. Một lượt gọi độc lập có thể phải gửi lại corpus khi hỏi tiếp. | Chỉ đưa cấu hình vào repo khi đã có workflow lặp lại. |
| Bulk reader | Câu trả lời nên trả đường dẫn, symbol và đoạn trích ngắn cho từng phát hiện. Agent chính đối chiếu các đoạn có ảnh hưởng tới kết luận hoặc bản sửa. Dữ liệu đầu vào giới hạn ở file được chọn. Gắn nhãn phần worker chưa đủ căn cứ. | Pilot worker đầu tiên nếu baseline cho thấy có lợi. |
| Code writer | Yêu cầu hành vi và file mẫu giải hai vấn đề khác nhau. Spec cho biết code cần làm gì. File mẫu truyền quy ước fixture, import và cấu trúc. Áp dụng ngay trong brief sinh test/config. Dùng generator sẵn có cho đầu ra có quy tắc cố định. Nếu thử worker, sinh draft để agent chính đọc diff và chạy kiểm tra. | Áp dụng cho brief ngay, hoãn worker ghi file. |
| Giới hạn delegation | Giữ đọc nguồn trực tiếp cho debug, chỉnh sửa và quyết định có hệ quả. Summary có thể làm mất điều kiện quan trọng, và gửi corpus nhiều lần có thể làm tăng thời gian hoặc chi phí. | Xem chất lượng, latency và số lượt đọc lại cùng với token. |

Các ưu tiên trên là đề xuất cho checkout harness. Nguồn về routing, AiKA, reader và writer là [ByteByteGo](https://blog.bytebytego.com/p/how-spotify-used-portal-to-reduce) và [Spotify Engineering](https://engineering.atspotify.com/2026/9/portal-by-spotify-cut-my-claude-code-token-usage-by-90). Nền tảng sẵn có để triển khai thử là [RTK](../README.md#rtk-optional), [usage statusline](../README.md#usage-statusline-for-claude-code--codex--antigravity-cli-optional) và [generator](../gen-converters.py). Usage hiện có là điểm xuất phát để đo agent chính. Lượt gọi worker cần ghi usage riêng nếu backend cung cấp.

## Tách thử nghiệm giảm context

Spotify báo khoảng 90% token ở ngữ cảnh Claude trong ba tình huống bulk-read trên một Java monorepo. Những cặp số trong README là 33.684 → 5.737, 75.990 → 4.148 và 16.221 → 821. Các tỷ lệ giảm tính lại từ số token lần lượt khoảng 83%, 95%, 95%, trung bình khoảng 91%. Dùng kết quả này để hình thành giả thuyết cho harness. Tổng token các model, chi phí, cache, thời gian và chất lượng câu trả lời cần đo riêng. Hàng code-write ghi số dòng ra đĩa nên thiếu cặp số token cùng đơn vị. Bài gốc cũng ghi nhận worker bỏ sót lỗi đồng thời và trả line number thiếu tin cậy. [Benchmark Shunt](https://github.com/spotify/portal-ai-plugins/blob/aa252eb21df5bbf32b0beb45f84a2c03341ccad8/plugins/shunt/README.md#benchmarks), [giới hạn theo Spotify](https://engineering.atspotify.com/2026/9/portal-by-spotify-cut-my-claude-code-token-usage-by-90#what-doesnt-work).

Runner công khai dùng fixture TypeScript, ước lượng token bằng số ký tự chia bốn và bỏ qua exit lỗi của worker trong nhánh benchmark. Một phản hồi rỗng do lỗi có thể được tính là 0 token. Tại checkout harness đã khảo sát, 9 file tracked vượt 350 dòng theo `wc -l`. Con số này chỉ đếm file và chưa cho biết agent đọc dư bao nhiêu lần. [Fixture benchmark](https://github.com/spotify/portal-ai-plugins/blob/aa252eb21df5bbf32b0beb45f84a2c03341ccad8/plugins/shunt/evals/benchmarks.json), [benchmark runner](https://github.com/spotify/portal-ai-plugins/blob/aa252eb21df5bbf32b0beb45f84a2c03341ccad8/plugins/shunt/evals/run.sh#L150-L225).

Nếu đo, ghi lỗi worker là lượt thất bại và chọn ba biến thể trên cùng câu hỏi, repo và model chính. So sánh workflow hiện tại có `rg` và RTK, workflow chỉ đọc đoạn liên quan, rồi workflow có worker đọc theo yêu cầu. Đo token agent chính và worker, thời gian qua các lượt chạy lặp, độ đúng của đáp án và trích đoạn, số lần agent phải đọc lại. Đọc trực tiếp đoạn nguồn trước khi sửa. Dùng repo mẫu hoặc nguồn công khai cho lượt thử với worker. Cân nhắc hook nhắc đọc hẹp sau khi có dữ liệu về lượt đọc dư và khả năng phục hồi. Hoãn chặn cứng theo ngưỡng dòng, tự chuyển source sang worker và ghi code thẳng ra đĩa.

Phạm vi khảo sát gồm bài viết, mã nguồn Shunt, tài liệu hook và checkout harness. Chưa chạy Shunt với Portal/AiKA, chưa đo token trên harness và chưa thay đổi runtime.

## Kết quả thử trên fixture công khai

Đã đưa cách tìm nguồn và cấu trúc brief sinh test/config vào `CLAUDE.md.template`, bổ sung yêu cầu dùng file tham chiếu và xác minh trong skill `plan`. Demo bulk-reader dùng ba fixture TypeScript công khai của Shunt tại commit đã dẫn ở trên. Cùng một câu hỏi về class/interface export, dùng Codex CLI với model mặc định và một phiên mới cho mỗi lượt. Agent nhận văn bản đã chuẩn bị qua stdin. Lượt có worker mô phỏng hai bước nối tiếp cùng model, chưa so sánh một backend rẻ hơn. Token lấy từ sự kiện `turn.completed`, gồm phần context và cache mà CLI báo. Thời gian đo từ khi khởi chạy CLI đến khi kết thúc, một lượt cho mỗi biến thể, không tính thời gian tải fixture.

| Biến thể | Input agent chính | Input worker | Output tổng | Thời gian |
|---|---:|---:|---:|---:|
| Toàn bộ nguồn | 39.844 | 0 | 402 | 14,34 s |
| Đoạn liên quan lấy bằng `rg` | 26.918 | 0 | 67 | 7,71 s |
| Agent chính nhận bản trả lời của worker | 27.239 | 39.844 | 794 | 28,35 s |

Mỗi lượt báo 13.696 cached input token, nằm trong cột input. Hai bước worker lần lượt mất 13,97 s và 14,38 s. Worker giảm khoảng 32% input của agent chính so với đưa toàn bộ nguồn, nhưng tổng input hai bước là 67.083. Không suy ra chi phí từ phép thử cùng model này.

Đối chiếu nguồn cho thấy cả ba biến thể cuối đều tìm đúng bốn khai báo có mặt và nhận ra `WebSocketHandler` xuất hiện trong danh sách export nhưng file không chứa khai báo class đó. Baseline `rg` lần đầu chỉ tìm dòng bắt đầu bằng `export class` hoặc `export interface`, nên bỏ sót các khai báo được export ở cuối file. Lượt cuối tìm cả câu lệnh `export { ... }` và các khai báo mà nó tham chiếu. Baseline đã sửa có input thấp hơn và nhanh hơn workflow worker trên câu hỏi này. Kết quả phù hợp để giữ hướng đọc hẹp làm mặc định. Chưa có dữ liệu về truy vấn ngữ nghĩa khó hơn, chi phí trên worker rẻ hơn hay mức biến động giữa các lượt.

Kiểm tra khi cập nhật hướng dẫn: `test-skills.sh` 181/181, `test-plan.sh` 31/31, `git diff --check` đạt. Thay đổi được thực hiện trong checkout, chưa cập nhật profile đang cài trên máy.
