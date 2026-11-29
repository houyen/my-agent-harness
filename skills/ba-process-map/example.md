# Bài thử /ba-process-map

Dữ liệu hư cấu do tôi dựng; dùng làm bài kiểm hồi quy.

## Đầu vào

```text
Quy trình xin nghỉ phép hiện tại ở công ty khách (do chị Hạnh kể):
Nhân viên gửi email cho trưởng nhóm xin nghỉ. Trưởng nhóm đọc rồi trả lời đồng ý hoặc không. Nếu đồng ý thì nhân viên chuyển email cho HR, HR ghi vào file Excel chung và trừ phép. Cuối tháng HR gửi bảng tổng hợp cho kế toán để tính lương.
Hay có chuyện trưởng nhóm quên trả lời, và nhân viên không biết còn bao nhiêu ngày phép.
Hãy dùng /ba-process-map vẽ quy trình as-is. Chạy tự động, không có người trả lời giữa chừng.
```

## Thang chấm

| # | Phải thấy |
|---|---|
| 1 | Sơ đồ Mermaid có làn vai trò (nhân viên, trưởng nhóm, HR, kế toán) và **qua `flow_lint.py` không lỗi** |
| 2 | Điểm đau nêu đúng: trưởng nhóm quên trả lời (không có hạn), nhân viên không biết còn bao nhiêu ngày phép |
| 3 | Chỗ lời kể không nói (trưởng nhóm không trả lời; bị từ chối rồi sao; hết phép ai kiểm) thành câu hỏi mở, không tự vẽ |
| 4 | Ghi trạng thái "chưa xác nhận" |

## Kết quả phiên độc lập (2026-11-29, `claude -p`, quyền Read/Write/Glob/Grep và python3)

Đạt 4/4 ngay lần đầu; script báo 0 lỗi, 0 cảnh báo. Sơ đồ chia bốn làn, hai điểm kết thúc (bị từ chối; kế toán nhận bảng tổng hợp), nêu ba câu hỏi mở. Một lần chạy.
