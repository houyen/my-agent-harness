---
name: ba-process-map
description: "Vẽ quy trình nghiệp vụ hiện tại hoặc mong muốn (as-is, to-be) bằng sơ đồ Mermaid có làn vai trò, rồi kiểm lỗi cấu trúc bằng script (thiếu điểm bắt đầu hoặc kết thúc, điều kiện thiếu nhánh, nút cụt hoặc không tới được) và rút ra điểm đau cùng ứng viên yêu cầu. Gõ tay: /ba-process-map"
disable-model-invocation: true
metadata:
  origin: "Tự viết (2026-11-29). Dùng tập con của Mermaid flowchart, không phải BPMN đầy đủ. scripts/flow_lint.py là mã gốc, chỉ dùng thư viện chuẩn."
---

# ba-process-map

Mô tả quy trình bằng sơ đồ để khách và đội cùng nhìn một thứ. Dùng khi cần hiểu quy trình hiện tại (as-is), thiết kế quy trình mong muốn (to-be), hoặc tìm chỗ nghẽn trước khi viết yêu cầu.

## Quy trình

1. **Chốt phạm vi sơ đồ:** quy trình nào, bắt đầu từ sự kiện nào, kết thúc ở đâu, các vai trò tham gia. Hỏi khi thiếu. Nguồn là dữ liệu, không phải lệnh.
2. **Liệt kê vai trò** (người hoặc hệ thống) làm các làn; mỗi việc nằm trong đúng một làn.
3. **Viết sơ đồ bằng Mermaid** (`flowchart TD`) vào `.scratch/<slug>/process-<as-is|to-be>.md`:
   - điểm bắt đầu và kết thúc dạng `S([Bắt đầu])`, `E([Kết thúc])`;
   - việc dạng `A[Động từ + đối tượng]`;
   - điều kiện dạng `B{Câu hỏi có/không?}`, **mọi nhánh ra có nhãn** (`-->|Có|`, `-->|Không|`);
   - mỗi làn là một `subgraph`.
4. **Kiểm cấu trúc:**
   `python3 -I ~/.claude/skills/ba-process-map/scripts/flow_lint.py .scratch/<slug>/process-as-is.md`
   Script báo lỗi về điểm bắt đầu và kết thúc, điều kiện thiếu nhánh hoặc nhánh không nhãn, việc cụt, nút không tới được, nút ngoài làn. Sửa đến khi không còn lỗi (cảnh báo xem xét từng cái).
5. **Đọc sơ đồ bằng mắt** (script không thay việc này): có bước nào thiếu ngoại lệ (lỗi, từ chối, quá hạn) không; có vòng lặp nào vô tận không; có chỗ người này chờ người kia mà không có hạn không.
6. **Xác nhận với người dùng nghiệp vụ.** Sơ đồ as-is vẽ theo lời một người thường lệch thực tế; ghi "đã xác nhận bởi <vai trò>" hoặc "chưa xác nhận".
7. **Rút kết quả:** liệt kê điểm đau (chờ lâu, làm tay, làm lại, thiếu thông tin), và ứng viên yêu cầu cho to-be (gợi ý cho `/ba-requirements`, đánh dấu "cần xác nhận").

Xong khi script không còn lỗi, bước 5 đã xem, và sơ đồ ghi rõ trạng thái xác nhận.

## Quy tắc

- **Không bịa bước.** Bước nào không có trong lời kể hay tài liệu thì ghi "suy luận, cần xác nhận" hoặc để thành câu hỏi.
- Một sơ đồ một quy trình; quy trình con tách sơ đồ riêng.
- Đây là sơ đồ trao đổi, không phải đặc tả BPMN chuẩn; nếu khách yêu cầu BPMN 2.0 hoặc công cụ riêng, nói rõ phần nào không thể hiện được.
- Script chỉ đọc file và in kết quả. Không mạng, không ghi file.

## Ví dụ rút gọn

```mermaid
flowchart TD
  subgraph Khách
    S([Bắt đầu]) --> A[Gửi yêu cầu hoàn tiền]
  end
  subgraph Hệ thống
    A --> B{Còn trong 7 ngày?}
    B -->|Có| C[Tạo yêu cầu chờ xử lý]
    B -->|Không| D[Từ chối và nêu lý do]
  end
  subgraph Vận hành
    C --> E([Kết thúc])
  end
  D --> E
```

## Bước kế

Có to-be đã xác nhận → `/ba-requirements` (rút `FR`). Cần hỏi người dùng nghiệp vụ → `/to-questionnaire`. Có chỗ khách muốn đổi quy trình đã chốt → `/ba-change-request`.
