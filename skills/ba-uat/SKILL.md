---
name: ba-uat
description: "Chuẩn bị và điều phối UAT trong dự án outsource: sinh kịch bản từ tiêu chí chấp nhận (AC) của requirements.md, đặt tiêu chí vào và ra, ghi kết quả, phân loại lỗi (lỗi thật, hiểu sai, thay đổi phạm vi, môi trường/dữ liệu) và soạn biên bản nghiệm thu. Gõ tay: /ba-uat"
disable-model-invocation: true
metadata:
  origin: "Tự viết (2026-11-29) từ thực hành UAT thông dụng. scripts/uat_from_ac.py là mã gốc, chỉ dùng thư viện chuẩn. Đã tìm trên skills.sh và GitHub, không có skill UAT nào đủ tin cậy để dùng hay rút ý."
---

# ba-uat

UAT là bước khách xác nhận sản phẩm đáp ứng nhu cầu nghiệp vụ (kiểm thử nghiệm thu: kiểm thử chính thức đối chiếu với nhu cầu người dùng, yêu cầu và quy trình nghiệp vụ để quyết định hệ thống có đạt tiêu chí chấp nhận không; theo định nghĩa ISTQB, đọc từ nguồn thứ cấp). **Người test là người dùng nghiệp vụ của khách, không phải dev.** BA chuẩn bị, hướng dẫn và phân loại kết quả; BA không tự chấm "đạt".

## Quy trình

1. **Chốt mốc so sánh.** Cần `requirements.md` đã được khách duyệt (phiên bản nào, ngày nào). Chưa có bản đã duyệt thì dừng và hỏi.
2. **Sinh khung kịch bản** từ các AC:
   `python3 -I ~/.claude/skills/ba-uat/scripts/uat_from_ac.py requirements.md --format md`
   (`--format csv` để đưa vào bảng tính). Mỗi AC dạng `GIVEN … WHEN … THEN …` thành một kịch bản. Script báo riêng: FR chưa có AC, AC thiếu một trong ba phần, AC còn chỗ giữ chỗ hoặc câu hỏi mở. **Phần này phải được giải quyết với khách trước khi UAT**, không được bỏ qua.
3. **Làm giàu bằng ngôn ngữ nghiệp vụ.** Với từng kịch bản: ai là người test (vai trò), dữ liệu test cụ thể, các bước bấm theo màn hình thật, kết quả mong đợi quan sát được. Thêm kịch bản âm và ca biên (từ `/ba-test-design` nếu đã có). Không bịa dữ liệu hay kết quả mong đợi; không có trong yêu cầu thì hỏi.
4. **Tiêu chí vào UAT** (tất cả phải đạt):
   - kiểm thử hệ thống đã xong, không còn lỗi mức Nghiêm trọng hoặc Cao
   - môi trường UAT và dữ liệu test sẵn sàng, tài khoản theo vai trò đã cấp
   - khách đã đọc và đồng ý bộ kịch bản
   - người test đã được hướng dẫn cách ghi kết quả và báo lỗi
5. **Chạy UAT.** Mỗi kịch bản có kết quả: Đạt, Không đạt, Bị chặn, Chưa chạy. Không đạt thì ghi mã lỗi và bằng chứng (ảnh chụp, dữ liệu dùng). Không sửa kịch bản giữa chừng; cần sửa thì ghi lại phiên bản và lý do.
6. **Phân loại mỗi lỗi** bằng cách đối chiếu với AC trong bản đã duyệt:

   | Đối chiếu | Loại | Việc tiếp theo |
   |---|---|---|
   | AC nói X, hệ thống làm khác X | **Lỗi** | Sửa, chạy lại kịch bản |
   | AC nói điều mơ hồ, hai bên hiểu khác | **Cần làm rõ** | Chốt cách hiểu bằng văn bản, ghi vào yêu cầu |
   | AC không nói về điều này | **Thay đổi phạm vi** | Chuyển sang `/ba-change-request` |
   | Sai do dữ liệu test hoặc môi trường | **Môi trường/dữ liệu** | Sửa môi trường, chạy lại |
   | Trùng lỗi đã ghi | **Trùng** | Gộp |

   "Lỗi" ở đây theo nghĩa ISTQB: sản phẩm không đáp ứng yêu cầu hoặc đặc tả của nó. Độ nghiêm trọng: **Nghiêm trọng** (chặn nghiệp vụ chính, mất hay sai dữ liệu), **Cao** (chức năng chính sai, có cách tạm), **Trung bình** (chức năng phụ sai), **Thấp** (giao diện, câu chữ). Bốn mức này là **quy ước làm việc, chưa dẫn từ chuẩn nào** (tôi không tìm được định nghĩa gốc của độ nghiêm trọng và độ ưu tiên); dự án nên có bảng định nghĩa riêng được khách duyệt. Thời hạn sửa theo từng mức do hợp đồng quy định; hỏi thay vì đoán.
7. **Tiêu chí ra UAT:** mọi kịch bản mức ưu tiên cao đã Đạt; không còn lỗi Nghiêm trọng hoặc Cao; mọi lỗi còn mở có danh sách và được khách chấp nhận bằng văn bản (ghi rõ lỗi nào, sửa khi nào).
8. **Soạn biên bản nghiệm thu** theo mẫu dưới, khách ký.

Xong khi mỗi kịch bản có kết quả, mỗi lỗi có loại và mức, và biên bản nêu rõ các lỗi còn mở khách đã chấp nhận.

## Quy tắc

- **Không chuyển lỗi thành "thay đổi phạm vi" để né trách nhiệm**, và không chuyển thay đổi thành "lỗi" để khách khỏi trả. Phân loại dựa trên trích dẫn AC, kèm số mục.
- **Không nhận "đạt" thay người test.** Kết quả do người dùng nghiệp vụ của khách ghi.
- Che tên người, số điện thoại, email, tài khoản thật trong báo cáo: dùng vai trò hoặc mã.
- Ảnh chụp và dữ liệu lỗi có thể chứa thông tin khách: kiểm trước khi gửi ra ngoài.
- Script chỉ đọc `requirements.md` và in kết quả. Không mạng, không ghi file.

## Mẫu biên bản nghiệm thu

```markdown
# Biên bản nghiệm thu UAT: <dự án> · bản <x>
Bản yêu cầu đối chiếu: <phiên bản, ngày duyệt> · Môi trường: <tên, phiên bản build> · Giai đoạn: <ngày>

## Kết quả
| Mức ưu tiên | Tổng | Đạt | Không đạt | Bị chặn | Chưa chạy |

## Lỗi
| Mã | Kịch bản | Loại | Mức | Trạng thái | Ghi chú |

## Lỗi còn mở được khách chấp nhận
| Mã | Mô tả | Sẽ sửa khi nào | Người chấp nhận |

## Kết luận
Đạt | Đạt có điều kiện (nêu điều kiện) | Chưa đạt

## Ký nhận
| Vai trò | Họ tên (hoặc mã) | Ngày |
```

## Theo mô hình giao hàng của dự án

Quy trình ở trên mặc định thiên về **nghiệm thu một đợt ở cuối dự án**. Nếu có `.ba/project.md` trong thư mục dự án, chạy `python3 -I ~/.claude/skills/ba-project-setup/scripts/project_profile.py .ba/project.md --skill ba-uat` và làm theo mục điều chỉnh in ra; khi mâu thuẫn với các bước ở trên thì điều chỉnh thắng. Chưa có tệp thì nói với user rằng đang dùng quy trình mặc định và gợi ý `/ba-project-setup`. Điều khoản hợp đồng thật luôn thắng tệp này.

## Bước kế

Có lỗi loại "thay đổi phạm vi" → `/ba-change-request`. Cần làm rõ AC với khách → `/to-questionnaire`. UAT đạt → `/orca-handover` hoặc tài liệu bàn giao và hướng dẫn sử dụng.
