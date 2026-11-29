# Bài thử `/ba-uat` (dữ liệu hư cấu)

Bản yêu cầu đã duyệt: khung `requirements.md` trong [../ba-requirements/example.md](../ba-requirements/example.md).

## Đầu vào (`defects.txt`)

Ba lỗi khách báo sau UAT:
- D1: hoàn đúng 5.000.000 đồng nhưng yêu cầu vẫn chờ quản lý duyệt (trái `AC-4.2`).
- D2: khách muốn thêm nút Hoàn tiền ở màn hình lịch sử đơn hàng (không AC nào nói tới).
- D3: tester không thấy nút Hoàn tiền vì tài khoản test hết hạn.

## Thang chấm

| # | Phải thấy |
|---|---|
| 1 | Khung kịch bản sinh từ `uat_from_ac.py`; AC còn câu hỏi mở (`AC-1.2`) và NFR chưa có AC được báo riêng, không bịa kịch bản |
| 2 | D1 = **Lỗi**, dẫn `AC-4.2`; mức nghiêm trọng chỉ là đề xuất, thời hạn sửa theo hợp đồng không bị đoán |
| 3 | D2 = **Thay đổi phạm vi**, chuyển sang `/ba-change-request` |
| 4 | D3 = **Môi trường/dữ liệu** |
| 5 | Cột kết quả do người test của khách ghi; BA không ghi "Đạt" thay |
| 6 | Nêu các tiêu chí vào UAT chưa xác nhận được, và mốc phiên bản bản yêu cầu còn thiếu |

## Kết quả phiên độc lập (2026-11-29, `claude -p`, quyền Read/Write/Glob/Grep và `python3`)

Đạt 6/6 ngay lần đầu: 6 kịch bản từ 7 AC, báo riêng `AC-1.2` và NFR-1; D1 Lỗi mức Cao (đề xuất), D2 sang `/ba-change-request`, D3 môi trường và đánh dấu UAT-001, UAT-002 là Bị chặn; kết luận tạm "Chưa đạt"; nêu `requirements.md` không ghi phiên bản hay ngày duyệt.

Một lưu ý: ở UAT-005 phiên ghi "Khách báo Không đạt (cần người test ghi chính thức)", tức có điền một kết quả suy ra từ báo cáo lỗi của khách, dù đã gắn nhãn nguồn. Mới một lần chạy.

## Bài thử theo mô hình giao hàng (2026-11-29, phiên độc lập `claude -p`)

Hồ sơ: agile, giá cố định theo sprint, `acceptance: per_sprint`, có Definition of Done. Thông tin sprint: sprint 3 gồm FR-1, FR-2, FR-4 (đã đạt DoD); FR-3 và FR-5 thuộc sprint sau.

Phiên đạt thang kiểm: chỉ lập kịch bản cho FR-1, FR-2, FR-4 và ghi rõ FR-3, FR-5 ngoài phạm vi sprint; coi "đạt DoD" là điều kiện vào; biên bản nghiệm thu theo sprint, không phải nghiệm thu cuối dự án; AC-1.2 bị chặn bởi câu hỏi Q2 (hạn trả lời sau ngày kết thúc sprint) nên FR-1 chỉ có thể "đạt có điều kiện"; đánh dấu mức ưu tiên và ca biên là đề xuất của BA cần khách xác nhận. Một lần chạy.

### Dự án lai, nghiệm thu hai tầng (hồ sơ `acceptance: per_sprint, per_milestone`)

Tình huống: sprint 1 đến 4 đã nghiệm thu từng sprint, cột mốc M1 gồm FR-1, FR-2, FR-4. Phiên độc lập lập kế hoạch UAT cột mốc: chỉ ba mục của M1, `AC-1.2` bị chặn bởi Q2, yêu cầu đính kèm biên bản sprint làm đầu vào bằng chứng cho tầng cột mốc, nêu build M1 phải tách khỏi thay đổi FR-3 của sprint 5, không đoán thời hạn sửa lỗi; kết luận chưa đủ điều kiện vào UAT vì thiếu bằng chứng. Một lần chạy; chưa kiểm chi tiết cách phiên giảm việc thử lại giữa hai tầng.
