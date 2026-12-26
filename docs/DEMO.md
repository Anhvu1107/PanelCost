# Demo phỏng vấn trong 90 giây

Mở đầu bằng câu “Tôi xây PanelCost để trả lời hai câu hỏi khi giá tôn đổi. Báo giá nào cần duyệt lại và chênh lệch sau sản xuất đến từ giá hay lượng dùng?” Đây là dự án cá nhân dùng số liệu giả lập.

## Chuẩn bị

Mở [video PC-001](../evidence/PanelCost-PC001.mp4) và [log T01–T15](../evidence/T01-T15.txt). Video 1080p có chú thích tiếng Việt, không có âm thanh, quay bằng Chromium trên API và PostgreSQL thử riêng với hồ sơ mẫu. Các đoạn được cắt và chỉnh thời lượng cho buổi phỏng vấn. Không dùng thời lượng video làm số đo năng suất. [Log quay và kiểm tra tệp](../evidence/demo-video.txt).

Để tự trình diễn, chạy `.\scripts\run.ps1 -Scenario review` trên bộ mẫu chưa phát sinh giao dịch. Đăng nhập manager và chuẩn bị tệp fixtures/bang-gia.csv. Dùng phiên riêng cho warehouse. Mở sẵn [kiểm thử T09 và T11](../backend/tests/test_acceptance.py).

| Thời gian | Thao tác và lời dẫn |
|---|---|
| 0–16 giây | Sửa chiều dài sai thành 2.000 mm. Diện tích 100 m² panel, hai mặt cộng 5% thành 210 m² tôn. Đơn 30 triệu còn 4,5 triệu sau chi phí trực tiếp. |
| 16–33 giây | Đổi đơn giá từ 80.000 lên 88.000 đ/m², biên còn 9,40%. Nhập CSV, bỏ qua một dòng trùng và một dòng sai đơn vị. |
| 33–45 giây | Lọc hai đơn cần duyệt, chọn PC-001. Thử chốt 100 m², biên lên 12,07%. |
| 45–60 giây | Bấm Giá thực, nhập lý do giữ giá cho khách hàng cũ rồi duyệt. Thủ kho ghi riêng PX-031 xuất 225 m². |
| 60–69 giây | Trả lại 5 m² bằng PT-004 qua giao diện di động. Gửi lại cùng yêu cầu qua API vẫn chỉ lưu một phiếu. Tồn thực 180, khả dụng 80. |
| 69–85 giây | Xác nhận đủ chứng từ, chỉ ra 1.680.000 đ do giá và 880.000 đ do lượng. Mở PT-004 để kiểm tra lô, người ghi và tồn sau phiếu. |
| 85–90 giây | Chỉ vào lịch sử duyệt và liên hệ kết quả T09, T11. Còn 1.940.000 đ trước chi phí chung. |

## Nếu người phỏng vấn muốn xem chạy liền mạch

Dùng manager duyệt PC-001 sau khi nhập giá. Mở cửa sổ riêng đăng nhập warehouse. Tại /kho/ton-kho tạo PN-018 nhập 50 m² lô T-015, PN-019 nhập 20 kg lô K-007, PX-031 xuất 225 m² lô T-012 và PX-032 xuất 100 m² lô P-009 cho PC-001. Mở /m/kho/tra/PC-001, trả 5 m². Trở lại cửa sổ quản lý, mở Đối chiếu và nhập mã chứng từ mẫu HD-THU, 88.000 đồng/m², xác nhận đủ phiếu. Kiểm tra lại sau tải trang. Có thể trình diễn tự động luồng này bằng `.venv\Scripts\python scripts/browser.py` trên DB test.

## Năm câu phỏng vấn

1. **Tại sao giá vốn 26.400.001 đ cần duyệt dù màn hình hiện 12,00%?** Giải thích phép so sánh tích chéo của overview trong pricing.py, trường hợp bằng ngưỡng và cách làm tròn khi hiển thị.
2. **Vì sao sửa bảng giá không làm đổi báo giá đã gửi?** Trình bày quan hệ Quote, Version, Line và sự khác biệt giữa snapshot với impact. Dẫn test_history.
3. **Vì sao duyệt cùng lúc cần cả khóa và revision?** Khóa buộc người sau chờ. So revision phát hiện họ đã xem dữ liệu cũ, price_id phát hiện thay đổi của bảng giá. Dẫn test_two_managers.
4. **Khóa chống trùng và khóa dòng tồn giải quyết hai lỗi nào?** Giải thích gửi lại cùng PT-004 và hai phiếu khác nhau cùng xuất 8 m² từ tồn 10. Dẫn test_oversell_two_connections.
5. **Làm sao chứng minh hai nguyên nhân khớp với chênh tổng?** Viết (B − A) + (C − B) = C − A. Nêu trường hợp thiếu phiếu, có phiếu mới hoặc tôn nhiều giá phải chờ xác minh.

### Tự kiểm tra trước khi demo

Vì sao 100 m² thành phẩm dùng 210 m² tôn? Vì sao tăng giá tôn 10% làm giảm 5,6 điểm phần trăm trên giá bán? Nếu người dùng nhấn lưu lại sau khi mất mạng, làm sao biết đã ghi phiếu hay chưa?

## Demo phân quyền trong một phút

1. Đăng nhập `admin` trên [màn Nhân viên](http://127.0.0.1:5173/quan-tri/nhan-vien). Chọn Tạo tài khoản, dùng tên mới và mật khẩu riêng. Chọn Thủ kho, bỏ Xuất kho và Trả kho rồi lưu. Không chiếu mật khẩu hoặc tệp .env.
2. Dùng cửa sổ riêng tư đăng nhập bằng tài khoản vừa tạo. Mở Ghi phiếu kho và chỉ ra lựa chọn Nhập kho duy nhất. Hủy để giữ nguyên số liệu.
3. Quay lại màn quản trị, sửa quyền cho nhân viên và bật Trả kho. Trở lại cửa sổ riêng tư, đăng nhập lại và kiểm tra hai loại phiếu được phép.
4. Khóa tài khoản thử, chuyển lại tab nhân viên để quan sát phiên bị thu hồi. Mở khóa nếu cần dùng tiếp. Nêu cách backend kiểm tra theo loại phiếu và cách giữ tên đăng nhập cố định để truy vết chứng từ. Khi không muốn thêm dữ liệu vào bản demo, dùng [ảnh chỉnh sửa](../evidence/admin-permissions.png) hoặc chạy bộ Playwright trong DB thử riêng.
