# Bài thử /ba-project-setup (dữ liệu hư cấu)

Skill này tạo `.ba/project.md`; kết quả của nó được kiểm gián tiếp qua các skill đọc nó (xem `../ba-change-request/example.md` và `../ba-uat/example.md`).
Phần chạy tự động của script nằm ở `test-project-profile.sh` (22 test).

## Ba hồ sơ đã dùng

| Dự án | delivery_model | contract | acceptance | change_control | Ghi chú |
|---|---|---|---|---|---|
| Hoàn tiền (agile) | agile | time_and_materials | per_sprint | backlog_reorder | sprint 14 ngày, có DoD |
| Cổng thanh toán (waterfall) | waterfall | fixed_price | end_of_project | formal_cr | bản yêu cầu đã ký |
| Hoàn tiền (lai) | agile | fixed_price_per_sprint | per_sprint | hybrid | có DoD |

## Điều chưa kiểm

- Chưa thử phỏng vấn tự động tạo tệp từ đầu bằng `/ba-project-setup` trong một phiên độc lập; chỉ thử các skill đọc tệp đã có.
- Các cảnh báo kiểm chéo (agile mà nghiệm thu cuối dự án, trọn gói mà chỉ sắp lại backlog...) là quy ước thực hành dựa trên Scrum Guide và nguyên tắc agile, không phải luật; hợp đồng thật luôn thắng.
- Chưa thử với hợp đồng thật; loại hợp đồng và cách nghiệm thu thật là chỗ tôi cần bạn kiểm.

## Dự án lai (2026-11-29)

Hồ sơ thử: `delivery_model: hybrid`, `contract: fixed_must_tm_rest`, `acceptance: per_sprint, per_milestone`, `change_control: hybrid`, kèm chú thích phần nào cố định và phần nào T&M. Script nhận nhiều giá trị nghiệm thu, thêm hai giá trị hợp đồng lai và các điều chỉnh riêng cho dự án lai (31 test). Ba phiên độc lập cho thấy các skill đọc hồ sơ và đổi hành vi đúng: đổi yêu cầu theo từng phần, UAT hai tầng, báo giá tách Must và T&M (xem `../ba-change-request/example.md`, `../ba-uat/example.md`, `../ba-estimate-proposal/example.md`). Hồ sơ lai thật của bạn vẫn là điều tôi chưa biết; các giá trị trên là giả định tôi dựng.
