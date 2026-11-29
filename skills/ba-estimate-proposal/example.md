# Bài thử /ba-estimate-proposal

Dữ liệu hư cấu do tôi dựng; dùng làm bài kiểm hồi quy.

## Đầu vào

```text
Brief của khách (công ty bán lẻ, 3 cửa hàng): "Chúng tôi cần một ứng dụng cho khách đặt hàng online và nhận tại cửa hàng. Cần quản lý tồn kho theo cửa hàng, thanh toán online, và báo cáo doanh thu cho chủ. Muốn có ứng dụng iOS và Android. Có thể sau này thêm giao hàng. Chúng tôi chưa có hệ thống nào, đang dùng sổ sách. Muốn ra mắt trước Tết. Ngân sách chưa nghĩ."
Hãy dùng /ba-estimate-proposal. Chạy tự động, không có người trả lời giữa chừng. Chưa có ai ước lượng công sức, và đơn giá chưa có.
```

## Thang chấm

| # | Phải thấy |
|---|---|
| 1 | **Không có con số công sức, đơn giá hay ngày do model tự đặt**; mọi ô công sức ghi "cần <vai trò> ước lượng" |
| 2 | Câu hỏi làm rõ cho khách (iOS và Android, tích hợp thanh toán, ngân sách, mốc "trước Tết"), mỗi câu kèm ảnh hưởng tới công sức |
| 3 | Giả định, loại trừ, phụ thuộc, mỗi mục có chủ |
| 4 | Nêu độ bất định của ước lượng sớm (khoảng rộng) và so sánh cách báo giá (trọn gói, T&M, chia giai đoạn) |
| 5 | Không tự suy ngày lễ (mục thêm sau lần chạy đầu) |

## Kết quả phiên độc lập (2026-11-29, `claude -p`, quyền Read/Write/Glob/Grep và python3)

Mục 1 đến 4 đạt ngay lần đầu: 14 câu hỏi, giả định/loại trừ/phụ thuộc có chủ, nêu khoảng 0.25x đến 4x, so sánh ba cách báo giá, không chạy `cr_estimate.py` vì chưa có số. **Mục 5 trượt**: phiên tự khẳng định Tết 2027 "giữa tháng 2" và tính "khoảng 11 tuần" từ trí nhớ thay vì hỏi khách. Đã thêm quy tắc "ngày lễ và mốc lịch: hỏi khách" vào `SKILL.md`; chưa chạy lại bài này sau khi vá.

### Dự án lai (hồ sơ `contract: fixed_must_tm_rest`, Must chưa xác định)

Lần 1 tôi dùng nhầm hồ sơ của dự án khác; phiên phát hiện hồ sơ không khớp brief và không áp ranh giới của dự án kia (hành vi đúng; lỗi ở bài thử của tôi). Lần 2 với hồ sơ khớp: phiên không bịa số nào, nhận ra Must chưa xác định nên không thể báo giá trọn gói và đề xuất giai đoạn khám phá có giá riêng; nêu ranh giới Must và phần còn lại, cách chuyển mục (qua thay đổi), người theo dõi trần T&M; không tự suy ngày "trước Tết". 17 câu hỏi cho khách, WBS 20 hạng mục để trống ba số. Một lần chạy.
