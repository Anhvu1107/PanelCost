# Kế hoạch thử tại xưởng

**Chưa có đơn thật được xác nhận đủ điều kiện.** Lịch sau là đề xuất cho việc 1, 2, 27 và 28 trong bảng tính. Chưa đặt lịch hoặc liên hệ ai.

## Phạm vi cần xác nhận

Xin người phụ trách xưởng xác nhận những trường được phép sử dụng, mục đích thử, ai được xem, thời hạn lưu và cách xử lý khi kết thúc. Ghi nhận trên hồ sơ nội bộ. Thử quy trình ẩn danh với một đơn trước khi chọn 10 đơn. Đổi mã thành AN-01 đến AN-10, loại tên người, khách, địa chỉ, điện thoại, tên công trình thật và liên kết chứng từ. Giữ riêng bảng quy đổi mã tại xưởng nếu cần.

Dùng môi trường cục bộ tách khỏi bản demo, tài khoản riêng theo vai trò, ngày giá và chứng từ đúng với ca thử. Không dùng mật khẩu chung, không đưa hồ sơ thật vào fixtures, log, Git hay ZIP bàn giao. Chỉ dùng số liệu giả lập khi trình diễn PC-001.

| Người tham gia | Việc cần hỏi và ghi lại | Chứng từ cần kiểm tra cùng người phụ trách |
|---|---|---|
| Kinh doanh | Khi nào phải lập phiên bản mới? Giá nào đã gửi khách? | Yêu cầu quy cách, báo giá đã gửi, giá và lượng đã chốt |
| Quản lý | Khi nào phải duyệt lại? Điều kiện nào cho phép giữ giá? | Bảng giá hiệu lực, quyết định duyệt, chứng từ mua thực tế |
| Kho | Lô nào đủ khả dụng? Lượng nào được nhận trả? | Tồn, phần đã giữ, phiếu xuất và trả theo đơn, mã lô, đơn vị |
| Người cài độc lập | Trên máy khác, dùng README và gói bàn giao. Ghi bước vướng, hệ điều hành, phiên bản Docker, kết quả đăng nhập và mở PC-001. | Kết quả compose ps, kiểm tra proxy và lần mở lại sau down/up, không sao chép bí mật |

Đây là câu hỏi và danh mục dự kiến. Ghi câu trả lời thực tế theo từng vai trò, ngày xác nhận, điểm khác với ứng dụng và hành động cần sửa. Với đơn có nhiều giá mua, thiếu phiếu, khác quy cách hoặc không xác định được phần đã chốt, ghi lý do chưa đủ điều kiện cho phép đối chiếu hiện tại.

## Lịch đề xuất sau khi được phép

| Buổi | Phạm vi | Thứ tự |
|---|---|---|
| 1 | Xác nhận phạm vi, phỏng vấn, thống nhất đơn vị, ngưỡng và quy tắc làm tròn | Chọn các đơn đủ hồ sơ và kiểm tra ẩn danh |
| 2 | AN-01 đến AN-04 | Mã lẻ dùng cách cũ trước, mã chẵn dùng PanelCost trước |
| 3 | AN-05 đến AN-08 | Tiếp tục đổi thứ tự giữa các đơn |
| 4 | AN-09 và AN-10 | Giữ quy tắc thứ tự, kiểm tra lại từng cặp và các lần bị gián đoạn |
| 5 | Tổng kết với quản lý | Đếm đơn đủ phiếu, cặp hợp lệ, lý do sai lệch, cảnh báo nhầm và bỏ sót |

## Ghi kết quả vào sheet Thử tại xưởng

1. Dùng cùng một người cho hai lần lập báo giá của một đơn. Bấm giờ từ lúc đọc yêu cầu đến lúc có bản sẵn sàng gửi. Cột C và D ghi số phút theo cách cũ và mới, E tự tính C trừ D.
2. Người phụ trách tính chi phí độc lập trước khi nhìn kết quả ứng dụng. Thống nhất tính trước VAT, cùng phạm vi chi phí trực tiếp, quy đổi và làm tròn. F là kết quả độc lập bằng đồng, G là kết quả ứng dụng, H tự tính G trừ F.
3. Quản lý xác nhận Có hoặc Không ở I trước khi xem cảnh báo J. K phân loại Khớp, Bỏ sót, Báo nhầm. L ghi điểm vướng, lý do thiếu phiếu và sự cố trong phép đo.
4. Để trống dữ liệu thiếu. Giữ công thức E, H, K. Báo cáo riêng số cặp có đủ thời gian, chi phí, quyết định duyệt. Không suy rộng từ PC-001 hay từ các đơn chưa đủ chứng từ.
5. Ghi từng lỗi theo mã ẩn danh, bước tái hiện, kết quả mong đợi, kết quả thực, mức ảnh hưởng, người xử lý và ngày kiểm tra lại. Chỉ đưa số đo ra ngoài khi đã được phép.
