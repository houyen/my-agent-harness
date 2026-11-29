---
name: ba-project-setup
description: "Khai báo mô hình giao hàng của dự án (waterfall, agile hay lai), loại hợp đồng, cách nghiệm thu và kiểm soát thay đổi vào tệp .ba/project.md, kiểm mâu thuẫn giữa các lựa chọn, để các skill ba-* và po-prioritize tự điều chỉnh cho đúng mô hình. Gõ tay: /ba-project-setup"
disable-model-invocation: true
metadata:
  origin: "Tự viết (2026-11-29), đối chiếu Scrum Guide 2020 và Agile Manifesto (đọc trang gốc). scripts/project_profile.py là mã gốc, chỉ dùng thư viện chuẩn. Các lựa chọn về loại hợp đồng lấy từ tổng hợp thực hành (nguồn thứ cấp), xem docs/skill-sources-verification.md."
---

# ba-project-setup

Các skill `ba-*` có quy trình mặc định thiên về **kế hoạch trước** (yêu cầu chốt, phiếu thay đổi, UAT một đợt cuối). Dự án agile hoặc lai cần cách khác. Skill này ghi lại **dự án của bạn đang chạy theo mô hình nào** để các skill kia đọc.

**Skill này không chọn mô hình thay bạn.** Mô hình do hợp đồng và thỏa thuận với khách quyết định. Mọi khai báo ở đây là **giả định làm việc**, đối chiếu với hợp đồng thật; điều khoản hợp đồng luôn thắng.

## Quy trình

1. **Tìm `.ba/project.md`** trong thư mục dự án. Có rồi thì đọc, hỏi user có đổi gì không, và chạy bước 4. Chưa có thì hỏi bước 2.
2. **Hỏi lần lượt, không đoán** (phỏng vấn kiểu `grilling`; trường nào user chưa biết thì ghi `unknown` hoặc bỏ trống):

   | Khoá | Câu hỏi | Lựa chọn |
   |---|---|---|
   | `project` | Tên dự án | tự do |
   | `delivery_model` | Cách giao hàng chính | `waterfall` (các giai đoạn nối tiếp), `agile` (lặp ngắn, giao thường xuyên), `hybrid` (lai) |
   | `contract` | Loại hợp đồng | `fixed_price`, `fixed_price_per_sprint`, `fixed_price_per_story_point`, `fixed_must_tm_rest` (trọn gói cho phần Must đã chốt, theo thời gian và vật liệu cho phần còn lại), `time_and_materials`, `target_price`, `outcome_based`, `unknown` |
   | `acceptance` | Khách nghiệm thu khi nào. **Có thể nhiều tầng, ngăn bằng dấu phẩy** (dự án lai thường vừa nghiệm thu từng sprint vừa nghiệm thu theo hợp đồng ở cột mốc) | `end_of_project`, `per_milestone`, `per_sprint`, `per_release` |
   | `change_control` | Đổi yêu cầu xử lý thế nào | `formal_cr` (phiếu và duyệt), `backlog_reorder` (PO sắp lại backlog), `hybrid` (trong ngân sách thì backlog, vượt thì phiếu) |
   | `product_owner` | Ai là PO | `client`, `vendor_proxy`, `shared` |
   | `requirements_style` | Dạng yêu cầu | `srs` (tài liệu đầy đủ), `user_stories`, `both` |
   | `sprint_length_days` | Độ dài sprint (nếu có) | số ngày |
   | `definition_of_done` | Khi nào một mục coi là xong | một đoạn ngắn hoặc đường dẫn |

3. **Ghi `.ba/project.md`**, mỗi dòng `khoá: giá trị`, dòng bắt đầu `#` là ghi chú. Ghi chú nguồn của từng khai báo nếu có ("theo điều 4 hợp đồng", "khách nói miệng").
4. **Kiểm:** `python3 -I ~/.claude/skills/ba-project-setup/scripts/project_profile.py .ba/project.md --format md`
   Script báo lỗi định dạng (khoá lạ, giá trị lạ, trùng khoá) và cảnh báo mâu thuẫn, ví dụ: agile mà chỉ nghiệm thu cuối dự án; waterfall mà nghiệm thu theo sprint; trọn gói mà chỉ sắp lại backlog; sprint dài hơn một tháng; thiếu Definition of Done; PO là người của vendor. Với mỗi cảnh báo, hỏi user đó là chủ ý hay là nhầm, và ghi lại câu trả lời bằng ghi chú.
5. **Đưa cho user xem phần điều chỉnh** theo từng skill (`--skill ba-uat` v.v.) và xin xác nhận rằng nó khớp với cách họ đang làm.

Xong khi tệp không còn lỗi, mỗi cảnh báo còn lại có ghi chú lý do, và user đã xác nhận điều chỉnh.

## Điều đã kiểm với nguồn gốc (để trả lời khi user hỏi)

- **Scrum Guide 2020:** Product Owner là **một người**, chịu trách nhiệm về giá trị và quản lý backlog; có thể ủy quyền công việc nhưng không ủy quyền trách nhiệm. Sprint cố định tối đa một tháng. Trong sprint không đổi điều gì làm hại Sprint Goal, và phạm vi có thể làm rõ, thương lượng lại với PO. Công việc chỉ được coi là một phần của Increment khi đạt Definition of Done. Sprint Review không phải cổng để phát hành giá trị. Người muốn đổi backlog thì thuyết phục PO.
- **Agile Manifesto (nguyên tắc):** chào đón thay đổi yêu cầu kể cả muộn; giao phần mềm chạy được thường xuyên, từ vài tuần đến vài tháng, ưu tiên khoảng ngắn; người làm kinh doanh và lập trình viên làm việc cùng nhau hàng ngày.
- **Waterfall:** thuật ngữ không có trong bài báo năm 1970 của Royce thường được trích; chính Royce cho rằng mô hình chỉ kiểm thử ở cuối là "mạo hiểm" và đề xuất thêm các bước giảm rủi ro (nguồn thứ cấp: trang Wikipedia, chưa đọc bài gốc).
- **Hợp đồng cho dự án agile:** các bài của nhà tư vấn và hãng tư vấn (nguồn thứ cấp, góc nhìn thực hành, không phải nghiên cứu) cho thấy trọn gói phạm vi cố định khó chung sống với thay đổi, thời gian và vật liệu hợp với agile hơn nhưng dễ thiếu kiểm soát chi phí, và các mô hình lai (giá theo sprint, giá mục tiêu, theo kết quả) là thỏa hiệp thường gặp. Không có định nghĩa chuẩn duy nhất cho "hybrid".

## Dự án lai

"Lai" không có định nghĩa chuẩn. Dạng hay gặp trong outsource: phạm vi khung và phần Must được chốt trong hợp đồng, giao theo sprint, nghiệm thu hai tầng (từng sprint và theo cột mốc), đổi yêu cầu xử lý bằng backlog khi nằm trong ngân sách và bằng phiếu CR khi vượt. Khi khai `delivery_model: hybrid`, **ghi chú trong tệp** phần nào cố định theo hợp đồng và phần nào linh hoạt (ví dụ "Must: FR-1, FR-2, FR-4; phần T&M: FR-3, FR-5 và các mục mới") vì các skill khác cần biết ranh giới này để biết một thay đổi thuộc phần nào.

## Quy tắc

- **Không đoán** loại hợp đồng, cách nghiệm thu hay ai là PO. Không biết thì ghi `unknown` và nhắc user hỏi khách.
- **Không dùng khai báo để cãi lại hợp đồng.** Khi khác nhau, hợp đồng đúng.
- Đừng coi các cảnh báo là lỗi bắt buộc sửa: chúng là quy ước thực hành, đội có lý do riêng thì ghi chú và giữ nguyên.
- Script chỉ đọc file và in kết quả. Không mạng, không ghi file.

## Mẫu `.ba/project.md`

```text
# Mô hình giao hàng (giả định làm việc, đối chiếu hợp đồng)
project: Nhắc lịch hẹn
delivery_model: hybrid          # theo điều 3 hợp đồng: giao theo sprint, phạm vi khung cố định
contract: fixed_must_tm_rest   # trọn gói cho phần Must, T&M có trần cho phần còn lại
# Must theo hợp đồng: FR-1, FR-2, FR-4. Phần T&M: FR-3, FR-5 và các mục mới (trần: <số>)
acceptance: per_sprint, per_milestone   # nghiệm thu hai tầng
change_control: hybrid          # trong ngân sách: sắp lại backlog; vượt: phiếu CR
product_owner: client
requirements_style: both
sprint_length_days: 14
definition_of_done: "Review xong, test tự động xanh, demo được trên môi trường staging"
```

## Bước kế

Có hồ sơ → các skill `ba-requirements`, `ba-change-request`, `ba-uat`, `ba-estimate-proposal`, `po-prioritize`, `ba-release-notes` tự đọc nó. Chưa rõ hợp đồng → `/to-questionnaire` gửi câu hỏi cho khách hoặc phụ trách kinh doanh.
