# Đề xuất: đưa luật của `gemini-frontend-design` vào `design-taste-frontend`

Ngày: 2026-12-09. Trạng thái: đề xuất, chưa sửa skill nào.

## 1. Nguồn và độ tin cậy

- Nguồn: `google-gemini/demolab`, thư mục `skills/gemini-frontend-design`, một file `SKILL.md` (16 KB), giấy phép Apache-2.0, tác giả ghi "Google Gemini".
- Commit của repo lúc đọc: `482f4ef68d6faf4daca4443aca7a63d073f8f21d` (repo 5.718 sao). Commit duy nhất chạm skill này: `dbb8bb45b2`, 2026-11-10.
- Skill mới một tháng, chưa có lịch sử phát hành nào. Chưa tìm thấy bằng chứng đo hiệu quả (không có eval, không có so sánh trước sau). Các luật bên dưới là quan điểm thẩm mỹ của tác giả, không phải kết quả nghiên cứu.
- Có một issue mở nói skill thiếu bảo vệ cho chữ viết liền nét và RTL: tracking âm và `line-height` chặt cho cỡ chữ lớn. Điều này chạm trực tiếp tiếng Việt (xem mục 3, luật bị loại).
- Chưa xác minh: người duy trì, tốc độ xử lý issue/PR, có skill nào khác trong repo phụ thuộc skill này không.

## 2. So sánh từng luật

Cột "Hiện có" là `skills/design-taste-frontend/SKILL.md` (45 dòng).

| Chủ đề | Hiện có | Gemini | Kết luận |
|---|---|---|---|
| Số họ chữ | Tối đa 2 | Tối đa 2; không thêm font mono cho số, dùng `font-variant-numeric: tabular-nums` | Trùng. Thêm mẹo `tabular-nums` |
| Thang cỡ chữ | Thang cố định (ví dụ tỉ lệ 1.25, 7 bậc) | Tối đa 3 cỡ cho phần thân trang; hero `<h1>` và wordmark được miễn; phân cấp bằng weight và màu | Bổ sung. Hai luật không mâu thuẫn nếu hiểu: thang là bảng chọn, phần thân chỉ dùng tối đa 3 bậc |
| Độ dài dòng | 55-75 ký tự | `<= 65ch` | Trùng |
| Tương phản | 4.5:1 | 4.5:1 cho chữ phụ | Trùng |
| Chữ nhỏ trên màn đầu | Không có | Không chữ dưới 13px phía trên nếp gấp | Thêm |
| Nhãn UI | Không có | Sentence case, bỏ nhãn IN HOA giãn chữ | Thêm. Với tiếng Việt, IN HOA giãn chữ còn làm dấu khó đọc hơn |
| Màu mặc định | Tránh gradient tím-xanh trên nền trắng | Tránh be/kem với đất nung, và nền tối slate với tím neon, trừ khi brief đòi | Bổ sung. Hai danh sách "màu mặc định của AI" khác nhau, gộp lại |
| Token màu | Biến CSS, một nền, một chữ, một accent, 2-3 xám | Biến CSS cho nền, bề mặt phụ, chữ, chữ nhạt, một accent; màu trạng thái chỉ cho trạng thái thật | Trùng. Giữ bản hiện có |
| Khoảng cách, lưới | Bội của 4/8, lưới rõ, phá lưới đúng một chỗ | Không có | Giữ nguyên, Gemini không bổ sung |
| Mở đầu theo loại trang | Không có | Tin tức, blog, dashboard, tài liệu, công cụ, CV: vào thẳng nội dung, không hero. Trang thương hiệu, sản phẩm, sự kiện, portfolio mới có hero | **Thêm. Đây là luật có giá trị nhất**, `design-taste-frontend` hiện mặc định nghĩ về landing page |
| Bố cục hero | "Hero giữa + 3 thẻ icon" bị coi là mẫu AI | Cấm hero chia đôi (H1 + đoạn dài + nút + link + dải 3-4 chỉ số bên cạnh khung hình); chữ hero cỡ lớn chiếm ngang trang | Bổ sung. Hai luật cùng chống hero khuôn mẫu nhưng nhắm hai khuôn khác nhau; gộp |
| Chữ phụ của hero | Không có | Tối đa 1-2 dòng, `<= 25` từ, một hành động chính, không dải KPI ở đáy hero | Thêm |
| Một hành động chính | Mỗi trang đúng một | Tối đa một nút CTA chính mỗi section, không ghép ghost button hay link gạch chân cho mọi nút | Bổ sung (cấp section) |
| Chọn chế độ, lọc | Không có | Dùng segmented toggle, tab, radio, switch, `<select>`, không dùng cụm nhiều nút viền | Thêm |
| Thẻ lồng thẻ | Thẻ giống nhau bo góc, đổ bóng giống nhau bị chê | Không thẻ trong thẻ; nhóm bằng khoảng trắng, đường 1px, đổi tông nền | Bổ sung |
| Eyebrow, kicker, chip, badge trang trí | Không có | Cấm hết, kể cả hình chữ nhật; nút và ô trạng thái thật trong bảng thì được | Thêm |
| Số thứ tự và telemetry giả | Cấm số liệu bịa ("10K+ users") | Cấm `01/02`, La Mã, chấm "LIVE", gợi ý "SCROLL", chữ xoay ở mép | Thêm phần mới; số liệu bịa đã có |
| Văn bản | Cấm lời chứng thực bịa | Nói thẳng sản phẩm làm gì; heading mở bằng lợi ích; bỏ từ sáo ("seamless", "elevate"); không tách `<br><em>`; bỏ em-dash | Thêm nhưng chỉ phần không phụ thuộc tiếng Anh. Phải viết lại từ sáo theo tiếng Việt, chưa có danh sách |
| Chuyển động | 150-400 ms, có ý nghĩa, tôn trọng `prefers-reduced-motion` | 140-240 ms, ease-out, không `ease-in`, không `transition: all`, chỉ animate `transform`/`opacity`/`clip-path`, không lặp nhún nhảy | Siết lại. Giữ 150-400 ms (có chỗ cho hiệu ứng lớn), thêm hai cấm: `transition: all` và animate thuộc tính gây layout |
| Cuộn | Không có | Cuộn kể chuyện chỉ khi phục vụ nội dung; trang công cụ, tin tức, công thức, dữ liệu giữ cuộn gốc | Thêm một dòng |
| Ảnh | Không có | Mỗi mục một ảnh riêng; không đoán URL ảnh ngoài; không viết đường dẫn tuyệt đối của máy; nếu không có tool sinh ảnh thì dùng SVG, CSS, Canvas hoặc tài nguyên người dùng đưa | Thêm hai cấm (URL đoán, đường dẫn máy). Bỏ phần `generate_image` vì bạn không tạo ảnh |
| Giữ chất lượng bên dưới nếp gấp | Không có | Mang cùng mức đầu tư từ màn đầu tới footer, không rơi về lưới ba cột thẻ | Thêm một dòng vào checklist |
| Phím tắt bàn phím, focus | Có | Không có | Giữ nguyên |
| Kiểm tra nhìn mờ, 360px, aspect-ratio ảnh | Có | Không có | Giữ nguyên |
| Kiểm bằng ảnh chụp | Gọi `/playwright-verify` | Chụp desktop (cả màn đầu và các phần cuộn xuống) và mobile 390x844 | Giữ `/playwright-verify`; thêm yêu cầu chụp cả phần dưới nếp gấp và 390x844. Không dùng Playwright của Gemini: repo cá nhân phải dùng Orca |

### Mâu thuẫn thật

Chỉ có một, và nhỏ: khoảng thời gian chuyển động (140-240 ms so với 150-400 ms). Giữ khoảng hiện có. Mọi dòng khác là bổ sung hoặc trùng.

### Luật bị loại, kèm lý do

- `line-height` 0.9-1.0 và tracking `-0.02em` đến `-0.05em` cho chữ hero. Dấu tiếng Việt xếp chồng (ví dụ "Ệ", "ể") bị cắt hoặc đè lên dòng trên ở `line-height` dưới khoảng 1.1. Issue mở của upstream cho thấy chính họ chưa xử lý trường hợp này. Giữ `line-height >= 1.1` cho chữ có dấu, và kiểm bằng ảnh chụp.
- Cấm em-dash và en-dash. Luật này nhắm chữ tiếng Anh do model sinh, gần như không liên quan tới nội dung tiếng Việt. Bỏ.
- `generate_image`. Bạn không tạo ảnh.
- Giới hạn "tối đa 3 cỡ chữ" cho mọi trang. Với dashboard hoặc bảng dữ liệu dày, chính Gemini cho phép bậc thứ 4; giữ ngoại lệ đó.

## 3. Đề xuất tích hợp

Phương án khuyến nghị: **viết lại bằng lời của repo này, không sao chép nguyên văn**, theo cách `design-taste-frontend` vốn đã làm.

Lý do chọn viết lại, không vendor nguyên file như `ui-ux-designer`:
- Gemini là một file mang quan điểm riêng và cấu trúc theo ví dụ tiếng Anh; vendor nguyên sẽ kéo vào luật không áp dụng (em-dash, `generate_image`, Playwright, tracking).
- `ui-ux-designer` vendor từ ba nguồn và phải thêm một đoạn dài giải thích phần nào bỏ. Một file 16 KB nữa sẽ lặp lại gánh nặng đó.
- Ý tưởng thiết kế không thuộc bản quyền, nhưng vẫn ghi công trong `skills/NOTICE.md`.

### Việc cần làm

1. **Tạo `skills/design-taste-frontend/references/format-and-clutter-rules.md`** (khoảng 60 dòng), gồm ba phần: mở đầu theo loại trang; danh sách "bỏ" (eyebrow, chip, số thứ tự giả, thẻ lồng thẻ, cụm nút chọn chế độ, `transition: all`); luật văn bản và ảnh. Mỗi luật có một dòng lý do và ghi rõ đây là quan điểm thẩm mỹ, có ngoại lệ do `docs/UI-PROFILE.md` hoặc brief quyết định.
2. **Sửa `skills/design-taste-frontend/SKILL.md`**:
   - Bước 1 thêm câu hỏi: "Đây là trang thương hiệu hay công cụ/nội dung?" Câu trả lời quyết định có hero hay không.
   - Mục "Avoid AI template patterns": thêm màu be/đất nung và nền tối tím neon; hero chia đôi kèm dải chỉ số.
   - Mục "Minimum system" phần Typography: thêm "phần thân tối đa 3 bậc, hero được miễn" và `tabular-nums`. Thêm: chữ tiếng Việt giữ `line-height >= 1.1`.
   - Checklist: thêm hai dòng (không eyebrow, chip, số thứ tự giả; phần dưới nếp gấp có cùng mức đầu tư) và chỉnh dòng chụp ảnh: cả 390x844 và các phần cuộn xuống.
   - Liên kết tới file mới ở mục "Next step". SKILL.md vẫn dưới 60 dòng.
3. **Cập nhật `skills/NOTICE.md`**: thêm dòng ghi công "ý tưởng luật từ google-gemini/demolab `gemini-frontend-design` (Apache-2.0), commit `482f4ef6...`, viết lại".
4. **Sửa README (EN và VI)**: dòng 70 nói `design-taste-frontend` là "rewritten from scratch, Original to this repo". Sau thay đổi nó không còn đúng; tách thành dòng riêng hoặc ghi chú thêm nguồn ý tưởng.
5. **Sinh lại `skills/SHA256SUMS`** theo lệnh trong README, rồi chạy `./test-skills.sh` (kiểm tên, description, NOTICE, SHA256SUMS). Chạy thêm `./test-broad.sh` vì nó có thể kiểm số dòng hoặc nội dung skill; chưa đọc test này để chắc.
6. **(Tuỳ chọn) `ui-ux-designer`**: thêm một câu ở Bước 4 trỏ tới danh sách "bỏ" của file mới, vì chip trang trí và số thứ tự giả là ứng viên `remove` hiển nhiên khi audit. Chưa làm trừ khi bạn muốn, vì skill này vừa được chỉnh sau lần chạy thử đầu.

### Phương án khác, không chọn

- **Vendor nguyên file** như `ui-ux-designer`: nhanh nhất nhưng kéo theo luật không áp dụng và xung đột nhỏ với skill hiện có.
- **Cài skill Gemini song song**: hai skill cùng kích hoạt cho "làm web đẹp" và cho ra hướng dẫn trái nhau (ví dụ hero chữ tight line-height trên tiếng Việt). Dễ gây nhiễu hơn có lợi.

### Rủi ro còn lại

- Chưa có cách đo xem luật mới có làm đầu ra tốt hơn. Đề xuất: sau khi sửa, chạy `design-taste-frontend` trên một brief cũ và một brief công cụ/dashboard, so với bản trước bằng ảnh chụp qua Orca. Chưa làm. Ngày 2026-12-20 (`T-201`) đã dựng và đo một trang công cụ qua Orca ở 1502x937: đạt 4/4 mục `human_checklist`, nhưng người dựng cũng là người chấm, chưa so với bản trước và chưa kiểm mobile.
- Danh sách từ sáo tiếng Việt: đã thêm 10 cụm vào mục 5 của `format-and-clutter-rules.md` ngày 2026-12-20 (`T-201`). Đây là nhận định, chưa đo trên ngữ liệu.
- Một số luật (ví dụ "không chip trang trí dưới mọi hình dạng") quá cứng cho một số dự án. File mới phải ghi rõ profile dự án thắng khi mâu thuẫn, giống cách `ui-ux-designer` làm.
