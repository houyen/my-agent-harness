---
name: po-prioritize
description: "Xếp ưu tiên backlog bằng RICE hoặc WSJF có script tính điểm, cắt theo sức chứa, rồi gán MoSCoW cùng user. Số liệu do user hoặc dữ liệu thật cung cấp, không bịa. Gõ tay: /po-prioritize"
disable-model-invocation: true
metadata:
  origin: "Tự viết (2026-11-28), đối chiếu với nguồn gốc 2026-11-29 (xem docs/skill-sources-verification.md): RICE từ Intercom, MoSCoW từ DSDM (Agile Business Consortium), WSJF từ SAFe. Không sao chép skill của bên thứ ba. scripts/score.py là mã gốc, chỉ dùng thư viện chuẩn."
---

# po-prioritize

Giúp Product Owner xếp thứ tự việc cần làm bằng số, rồi đối chiếu số với phán đoán. Điểm chỉ hỗ trợ quyết định, không thay nó.

## Quy trình

1. **Lấy danh sách ứng viên** từ `requirements.md` (các `FR-n`), ticket của `/to-tickets` hoặc backlog user đưa. Mỗi mục có mã và tên ngắn.
2. **Chọn một phương pháp, không trộn:**
   - **RICE** khi đo được số người bị ảnh hưởng (sản phẩm hướng người dùng): `reach × impact × confidence ÷ effort`.
   - **WSJF** khi giá trị là hỗn hợp (giá trị kinh doanh, độ gấp, giảm rủi ro), hợp việc nội bộ và hạ tầng: `(giá trị + độ gấp + giảm rủi ro) ÷ kích thước`.
3. **Thu số liệu từ user hoặc dữ liệu thật. Không tự điền.** Mỗi con số ghi nguồn (số đo, hay ước lượng của ai). Thiếu số thì hỏi; chưa có thì mục đó chờ, không đưa vào bảng.
   - RICE (Intercom): `reach` là số người hoặc sự kiện mỗi kỳ, **dùng số đo thật nếu có**, không ước đại; `impact` theo thang 3 (rất lớn), 2 (lớn), 1 (vừa), 0.5 (thấp), 0.25 (rất thấp); `confidence` 1 (cao), 0.8 (vừa), 0.5 (thấp), dưới 0.5 là "đánh cược"; `effort` dùng **một đơn vị cho cả danh sách** (Intercom dùng người-tháng).
   - WSJF (SAFe): chi phí trì hoãn gồm giá trị người dùng/kinh doanh tương đối, độ gấp theo thời gian, và giảm rủi ro và/hoặc mở ra cơ hội (trường `risk_reduction` trong file gộp cả hai); chia cho `job_size` tương đối. Thang điểm tương đối thường dùng chuỗi kiểu Fibonacci (1, 2, 3, 5, 8, 13, 20); chi tiết thang này chưa xác minh được từ trang gốc của SAFe vì cần đăng nhập.
4. **Ghi `.scratch/<slug>/priority-input.json`** và chạy:
   `python3 -I ~/.claude/skills/po-prioritize/scripts/score.py .scratch/<slug>/priority-input.json --format md --capacity <N>`
   `--capacity` là tổng công sức team làm được trong kỳ; bỏ nó đi nếu chưa có.
5. **Phản biện kết quả** trước khi trình:
   - Điểm chênh nhau dưới 10% coi như hoà; quyết bằng phụ thuộc, rủi ro hay chiến lược.
   - Mục có `confidence` thấp nằm gần đầu bảng thì đề xuất làm thử hoặc nghiên cứu trước khi cam kết.
   - Mục hạng thấp nhưng là phụ thuộc kỹ thuật của mục hạng cao thì kéo lên và nói rõ vì sao.
6. **Gán MoSCoW cùng user**, theo cách DSDM định nghĩa:
   - **Must:** hỏi "nếu thiếu thì chuyện gì xảy ra?"; nếu câu trả lời là dự án mất ý nghĩa thì Must. Có cách vòng, kể cả thủ công và khó chịu, thì không phải Must.
   - **Should:** quan trọng nhưng có cách tạm; phân biệt với Could bằng mức "đau" khi thiếu (giá trị hoặc số người bị ảnh hưởng).
   - **Could:** mong muốn; là phần đệm, bị bỏ đầu tiên khi trễ hạn.
   - **Won't (lần này):** đã thống nhất không làm trong khung thời gian này, ghi lý do để khỏi bị đưa lại ngầm.
   Gắn trường `moscow` vào từng mục trong file; script in tỷ lệ công sức và cảnh báo khi Must vượt 60% hoặc Could dưới 20% (mức tham chiếu của DSDM, Won't không tính). Người quyết định nhãn là user và PO của khách.
7. **Xuất `.scratch/<slug>/priorities.md`:** bảng xếp hạng, vạch sức chứa, nguồn và độ tin cậy của số liệu, các chỗ phản biện ở bước 5, bảng MoSCoW, các quyết định còn chờ user.

Xong khi mỗi mục trong bảng có số liệu có nguồn, user đã xác nhận MoSCoW, và mọi mục bị loại có lý do.

## Quy tắc

- **Không bịa số.** Số ước lượng ghi rõ là ước lượng và của ai.
- **Không so điểm giữa RICE và WSJF** và không so điểm giữa hai kỳ dùng thang khác nhau.
- **Không chỉnh số để ra thứ hạng mong muốn.** Muốn đổi thứ hạng vì lý do ngoài điểm thì ghi lý do đó ở bước 5.
- Script chỉ đọc file JSON và in kết quả, không mạng, không ghi file.

## Định dạng đầu vào

```json
{
  "method": "rice",
  "items": [
    {"id": "FR-1", "name": "Khách tự hoàn tiền", "reach": 800, "impact": 2, "confidence": 0.8, "effort": 4}
  ]
}
```

WSJF dùng `business_value`, `time_criticality`, `risk_reduction`, `job_size` thay cho bốn trường trên. Mỗi mục có thể thêm `"moscow": "must|should|could|wont"`.

## Theo mô hình giao hàng của dự án

Quy trình ở trên mặc định thiên về **backlog được xếp thứ tự liên tục (hợp agile; với waterfall dùng để chốt phạm vi từng giai đoạn)**. Nếu có `.ba/project.md` trong thư mục dự án, chạy `python3 -I ~/.claude/skills/ba-project-setup/scripts/project_profile.py .ba/project.md --skill po-prioritize` và làm theo mục điều chỉnh in ra; khi mâu thuẫn với các bước ở trên thì điều chỉnh thắng. Chưa có tệp thì nói với user rằng đang dùng quy trình mặc định và gợi ý `/ba-project-setup`. Điều khoản hợp đồng thật luôn thắng tệp này.

## Bước kế

Có `priorities.md` đã chốt → `/to-tickets` cho các mục Must và Should. Việc quá lớn hoặc còn mù mờ → `/wayfinder`. Mục cần xác nhận với người khác → `/to-questionnaire`.
