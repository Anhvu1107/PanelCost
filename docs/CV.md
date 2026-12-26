# PanelCost trong CV

## Mẫu mô tả dự án cá nhân

**PanelCost | Ứng dụng báo giá và đối chiếu chi phí xưởng panel**  
Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Vue 3, TypeScript, Docker Compose

- Xây dựng luồng báo giá theo kích thước panel, lưu phiên bản đã gửi và tính lại biên khi đơn giá tôn thay đổi. Quản lý duyệt ngoại lệ kèm lý do và lịch sử quyết định.
- Quản lý xuất, trả theo lô bằng giao dịch PostgreSQL. Kiểm tra hai yêu cầu cùng xuất 8 m² từ lô còn 10 m². Chỉ một phiếu được ghi, tồn còn 2 m².
- Phân quyền theo từng nhân viên và kiểm tra quyền tại API. Đối chiếu chênh lệch do giá và lượng từ phiếu kho và giá mua đã xác nhận.
- Kiểm thử trên PostgreSQL và Chromium. Trong đơn mẫu PC-001, chênh lệch 2.560.000 đ gồm 1.680.000 đ do giá và 880.000 đ do lượng.

[Video demo 90 giây](../evidence/PanelCost-PC001.mp4) · [Báo cáo](TESTS.md) · [Kiến trúc](ARCHITECTURE.md) · [Truy vấn phiên bản](quote-history.sql)

## Chọn nội dung khi ứng tuyển

Với vị trí backend, ưu tiên quản lý phiên bản, khóa theo lô, chống ghi trùng và phép so sánh ngưỡng bằng Decimal. Với vị trí full-stack, trình diễn một lần sửa nhập sai, một lần thử chốt và lần mở phiếu từ màn đối chiếu.

Chỉ giữ các dòng phù hợp với phần việc bạn đã làm và có thể giải thích. Nói rõ cách dùng công cụ hỗ trợ khi được hỏi về quá trình phát triển và cách bạn kiểm chứng kết quả. Các số trên dùng hồ sơ mô phỏng. Chưa đo thời gian tiết kiệm tại xưởng hay mức giảm lỗi trong vận hành. Khi gửi CV ra ngoài, đính kèm bản demo được phép chia sẻ nếu cần. Liên kết tương đối ở đây dùng trong bộ bàn giao.
