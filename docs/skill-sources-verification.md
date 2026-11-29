# Đối chiếu giả định của các skill BA/PO với nguồn (2026-11-29)

Mục đích: ghi lại điều nào trong các skill `ba-*`, `po-prioritize` đã được kiểm với nguồn gốc, điều nào chỉ là quy ước làm việc, điều nào chưa kiểm được.
Trạng thái: **Đã kiểm gốc** (đọc trang của chính tác giả hoặc tổ chức), **Nguồn thứ cấp** (chỉ đọc bài tóm tắt qua tìm kiếm), **Quy ước** (không có chuẩn hay nghiên cứu hậu thuẫn), **Chưa kiểm** (cần tài liệu trả phí hoặc không truy cập được).

| Khẳng định trong skill | Nguồn | Trạng thái | Kết quả đối chiếu và việc đã sửa |
|---|---|---|---|
| Sáu mẫu EARS (luôn đúng, theo trạng thái, theo sự kiện, tuỳ chọn, điều kiện lỗi, kết hợp) | [Alistair Mavin, trang EARS](https://alistairmavin.com/ears/) | Đã kiểm gốc | Đúng. EARS gốc cho phép một yêu cầu có nhiều phản hồi; `ba-requirements` chặt hơn có chủ đích (một phản hồi mỗi `FR`). Đã ghi rõ điều này trong skill |
| Yêu cầu tốt: đơn nhất, rõ nghĩa, kiểm được, khả thi... | ISO/IEC/IEEE 29148 (qua các bài arXiv tổng hợp về chất lượng yêu cầu; tôi không xác định được bài nào chứa đúng danh sách đã dùng) | Nguồn thứ cấp | Bản 2011 đã rút, bản 2018 hiện hành; chưa đọc văn bản chuẩn. Đã thêm danh sách đặc tính vào bước kiểm nhất quán và ghi rõ nguồn thứ cấp |
| Ngưỡng độ mơ hồ 15% và 30%, thang điểm 0 đến 1 ba chiều | Rút ý từ skill Rune `ba` (MIT) | Quy ước | Không có nghiên cứu hậu thuẫn. Đã ghi rõ trong `ba-requirements` là quy ước, chỉnh theo dự án |
| RICE: reach, impact (3, 2, 1, 0.5, 0.25), confidence (100%, 80%, 50%), effort | [Intercom: RICE](https://www.intercom.com/blog/rice-simple-prioritization-for-product-managers/) | Đã kiểm gốc | Thang đúng. Intercom dùng người-tháng, skill từng ghi người-tuần: đã sửa thành "một đơn vị cho cả danh sách". Đã thêm: dùng số đo thật cho reach; dưới 50% là "đánh cược" |
| WSJF = chi phí trì hoãn tương đối chia kích thước công việc tương đối | [SAFe: WSJF](https://framework.scaledagile.com/wsjf/) | Đã kiểm gốc (phần mở đầu) | Công thức đúng. Trang ghi thành phần thứ ba là "giảm rủi ro **và/hoặc mở ra cơ hội**"; đã sửa mô tả. Phần chi tiết cần đăng nhập |
| Thang WSJF kiểu Fibonacci (1, 2, 3, 5, 8, 13, 20) | SAFe | Chưa kiểm | Trang gốc chặn sau đăng nhập. Skill ghi "thường dùng... chưa xác minh được" |
| MoSCoW: Must không quá khoảng 60% công sức, Could khoảng 20%, Won't không tính vào công sức; kiểm "thiếu thì sao" cho Must | [Agile Business Consortium (DSDM)](https://www.agilebusiness.org/dsdm-project-framework/moscow-prioritisation.html) | Đã kiểm gốc | Skill từng định nghĩa Must là "vào sức chứa và bắt buộc", thiếu quy tắc 60%. Đã viết lại theo DSDM; `score.py` thêm trường `moscow`, tỷ lệ công sức và cảnh báo, có test |
| Ước lượng ba điểm PERT = (min + 4 × thường gặp + max) / 6 | Kiến thức chung | Chưa tra lại | Công thức chuẩn, không tra lại lần này. Đã thêm lưu ý: PERT gộp số chứ không làm ước lượng chính xác hơn |
| Ước lượng sớm sai lệch lớn: 0.25x đến 4x ở giai đoạn ý tưởng, cam kết sớm chịu 2x đến 4x | [Construx (McConnell): Cone of Uncertainty](https://www.construx.com/resources/the-cone-of-uncertainty/) | Đã kiểm gốc | Đúng; hình nón là trường hợp tốt nhất và chỉ thu hẹp khi có quyết định, không phải khi cho thêm thời gian. Đã đưa vào `ba-estimate-proposal`, kèm khuyến nghị giai đoạn phân tích riêng khi phải báo giá sớm |
| Phần lớn lỗi do tương tác của 3 tham số trở xuống; pairwise chưa đủ cho phần sống còn | [NIST ACTS: Our Research Program](https://csrc.nist.gov/Projects/automated-combinatorial-testing-for-software/Our-Research-Program) | Đã kiểm gốc (phần định tính) | Đúng về định tính. Số liệu cụ thể từng bậc (như 67%, 93%, 98% của một nghiên cứu NASA) chỉ có từ nguồn thứ cấp, **không đưa con số vào skill** |
| Nghiệm thu là kiểm thử chính thức đối chiếu nhu cầu, yêu cầu, quy trình nghiệp vụ; lỗi là sản phẩm không đáp ứng yêu cầu | ISTQB glossary v3.2 (qua [tóm tắt](https://wiki.mozilla.org/QA/Glossary) và bản sao) | Nguồn thứ cấp | Khớp với cách skill định nghĩa lỗi (đối chiếu AC). Đã ghi nguồn thứ cấp |
| Bốn mức nghiêm trọng (Nghiêm trọng, Cao, Trung bình, Thấp) | Không tìm được định nghĩa gốc | Quy ước | Đã ghi rõ là quy ước; khuyến nghị dự án có bảng định nghĩa riêng được khách duyệt |
| Ma trận rủi ro 5×5 và các ngưỡng mức | [Cox 2008, What's Wrong with Risk Matrices?](https://ideas.repec.org/a/wly/riskan/v28y2008i2p497-512.html) | Nguồn thứ cấp (tóm tắt) | Cox chỉ ra phân giải kém, nhập liệu chủ quan, nhiều rủi ro khác nhau rơi cùng ô. Ngưỡng của skill là quy ước. Đã thêm cảnh báo: điểm chỉ để sắp xếp thô, đọc từng rủi ro cao |
| Quy trình kiểm soát thay đổi (nhận, đánh giá ảnh hưởng, duyệt hoặc từ chối hoặc hoãn, cập nhật bản chốt) | PMBOK | Chưa kiểm | Tài liệu trả phí. Skill ghi "theo thực hành thông dụng, chưa đối chiếu PMBOK hay mẫu hợp đồng" |
| Thực hành outsource: bằng chứng văn bản, phiếu thay đổi, UAT do người dùng của khách chạy, proxy PO | Kinh nghiệm nghề | Quy ước | Không có nguồn chuẩn duy nhất; phụ thuộc hợp đồng. Các skill nói rõ điều khoản cụ thể do hợp đồng quyết định |
| Hiệu quả thực tế của các skill (chạy trên dự án thật) | không có | Chưa kiểm | Mới có bài thử hư cấu và dữ liệu công khai (xem các `example*.md`). Chưa có dự án thật |

## Những chỗ nên kiểm tiếp nếu có điều kiện

1. Đọc ISO/IEC/IEEE 29148:2018 (trả phí) và PMBOK (trả phí) để đối chiếu bản gốc.
2. Đọc bản đầy đủ trang SAFe WSJF (cần tài khoản) để xác nhận thang điểm.
3. Đọc bài Kuhn và cộng sự 2009 hoặc NIST SP 800-142 để lấy số liệu tương tác lỗi chính xác trước khi trích con số.
4. Chạy các skill trên một dự án có thật và có người dùng nghiệp vụ tham gia.
