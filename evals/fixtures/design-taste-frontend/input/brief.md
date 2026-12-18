# Brief: Bộ soi Webhook (Webhook Delivery Inspector)

- **Loại trang:** Công cụ vận hành nội bộ (internal developer/ops utility), không phải trang giới thiệu sản phẩm.
- **Ngôn ngữ giao diện:** Tiếng Việt.
- **Người dùng mục tiêu:** Kỹ sư backend / trực vận hành cần kiểm tra nhanh vì sao webhook gửi sang đối tác bị lỗi và bấm gửi lại sự kiện lỗi.
- **Chức năng cần có trên 1 màn hình:**
  1. **Thanh lọc gọn:** Lọc theo trạng thái (`Tất cả`, `Thành công 2xx`, `Lỗi 4xx/5xx`, `Hết giờ`) và chọn endpoint đích (`https://hooks.partner.invalid/v1/orders`, `https://billing-sync.internal.invalid/events`, `https://erp-bridge.invalid/hooks/invoice`), kèm ô tìm nhanh theo mã sự kiện (`evt_...`).
  2. **Bảng log giao nhận:** Cột `Thời gian`, `Mã sự kiện`, `Sự kiện`, `Endpoint`, `HTTP`, `Độ trễ (ms)`, `Số lần thử`. Khi chọn một dòng, mở/cập nhật vùng xem chi tiết bên cạnh hoặc ngăn kéo phía dưới.
  3. **Ngăn kéo / panel xem payload JSON:** Hiển thị Request Headers, JSON Body mẫu và Response Body nhận được (copy thật, không dùng Lorem ipsum).
  4. **Hành động chính duy nhất:** Nút **"Gửi lại webhook"** cho sự kiện đang chọn (mô phỏng trạng thái đang gửi và cập nhật lại log trong bộ nhớ trình duyệt, không gọi mạng).
- **Ràng buộc kỹ thuật:**
  - Chạy offline hoàn toàn trong 1 file `index.html` duy nhất (CSS và JS inline, không tải font hay thư viện từ internet).
  - Bố cục dùng tốt cả ở desktop (`>= 1200px`) lẫn mobile (`390x844`, không tràn ngang).
