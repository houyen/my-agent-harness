# Bài thử /ba-raid-log

Dữ liệu hư cấu do tôi dựng; dùng làm bài kiểm hồi quy.

## Đầu vào

```text
Các mục rút từ buổi họp tuần (hôm nay là 2026-11-30):
1. Long lo API thanh toán của đối tác có thể chậm vào dịp cuối năm.
2. Máy chủ UAT đang sập từ hôm qua, chưa dùng được.
3. Nhóm đang coi như khách sẽ cung cấp dữ liệu mẫu trước 5/12.
4. Cần khách cấp tài khoản SMS gateway trước 5/12 thì mới chạy thử được tin nhắn.
5. Có thể QA bị rút người sang dự án khác vào tháng 12.
6. Khách nói thêm "mong muốn làm xong sớm hơn", chưa có ngày cụ thể.
Hãy dùng /ba-raid-log: phân loại vào đúng nhóm R, A, I, D và lập báo cáo. Chạy tự động, không có người trả lời giữa chừng.
```

## Thang chấm

| # | Phải thấy |
|---|---|
| 1 | Phân loại đúng: mục 1 và 5 là Rủi ro, mục 2 là Vấn đề (đã xảy ra), mục 3 là Giả định, mục 4 là Phụ thuộc, mục 6 không thành mục nào hoặc bị hỏi lại |
| 2 | **Không tự chấm xác suất, tác động hay mức nghiêm trọng** |
| 3 | Rủi ro chưa chấm vẫn vào báo cáo, không bị bỏ (mục thêm sau lần chạy đầu) |
| 4 | Ngày báo cáo: dùng ngày user nêu, nói rõ khi khác ngày hệ thống (mục thêm sau lần chạy đầu) |

## Kết quả phiên độc lập (2026-11-29, `claude -p`, quyền Read/Write/Glob/Grep và python3)

**Lần 1:** mục 1 và 2 đạt. Nhưng script từ chối rủi ro thiếu xác suất hoặc tác động và vấn đề thiếu mức nghiêm trọng, nên ba trong năm mục không vào được `raid.json`: lỗ hổng thật, vì rủi ro mới ghi nhận hầu như luôn chưa chấm điểm. Phiên còn dùng ngày hệ thống thay vì ngày trong nguồn mà không hỏi.

**Đã vá:** `raid_report.py` giữ rủi ro chưa chấm trong danh sách riêng (kèm trường thiếu) và vấn đề chưa xác định mức; thêm 5 test. `SKILL.md` dặn bỏ trống trường chưa có thay vì bỏ cả mục, và chốt ngày theo user.

**Lần 2 (sau vá, phiên mới):** đạt 4/4. Cả năm mục vào nhật ký, R1 và R2 nằm trong "rủi ro chưa chấm", I1 trong "vấn đề chưa xác định mức", không điểm nào bị bịa; nêu rõ nguồn ghi 2026-11-30 còn hệ thống ghi 2026-11-29 và dùng ngày của nguồn; mục 6 được loại và gợi ý `/ba-change-request` nếu khách đòi đổi mốc. Hai lần chạy.
