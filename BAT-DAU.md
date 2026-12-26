# PanelCost · Bắt đầu viết ứng dụng

Đây là bộ thiết kế, prompt và dữ liệu thử cho web quản lý xưởng panel. Chưa có server hay ứng dụng đã triển khai. Tên công trình, giá và giao dịch đều là ví dụ.

## Chạy tự động 6 giai đoạn

1. Giải nén vào thư mục riêng và mở đúng thư mục chứa PanelCost-Codex-6-Giai-Doan.md trong Codex với quyền sửa tệp và chạy lệnh.
2. Dán đoạn sau vào Codex.

> Đọc PanelCost-Codex-6-Giai-Doan.md và thực hiện trọn 6 giai đoạn. Tự viết code, chạy test, sửa lỗi, kiểm thử hồi quy và cập nhật PROGRESS.md sau từng mốc. Khi đạt hãy tự làm tiếp, không chờ tôi xác nhận. Nếu đã có mã, kiểm tra và tiếp tục từ phần còn thiếu. Bắt đầu ngay.

3. Để xem giao diện trước, mở PanelCost-Preview-v2.html. Nút lấy prompt trong trang chứa toàn bộ yêu cầu tự động cho 6 giai đoạn.
4. Nếu một phiên đã dừng, mở lại đúng thư mục và dán lại câu trên. Codex sẽ được hướng dẫn kiểm tra PROGRESS.md và trạng thái thực tế. Đây là hướng dẫn cho phiên đang chạy, không phải dịch vụ tự khởi động lại phiên.
5. PanelCost-Prompt.md là đặc tả chi tiết riêng cho mốc 1. prompts/Tiep-theo.md cung cấp yêu cầu cho mốc 2–6. Bộ mẫu chưa bao gồm ứng dụng đã viết.

## Tài liệu giao diện

- [Bản Figma gốc có thể chỉnh sửa](https://www.figma.com/design/HmUK3XSbqjoZZf1iZ1I8cu). Tài khoản mở link cần có quyền xem. Gói ZIP không có bản .fig.
- `design/desktop/` có 7 khung gồm 01, 02, 03, 04, 05, 09 và 09b. Tất cả giữ kích thước 1440 × 980. Hai khung cuối là hai tab của cùng màn kho.
- `design/mobile/` có 2 khung 06 và 07 ở 390 × 844. Chọn chúng từ danh sách trong bản xem thử. Thanh điều hướng Desktop luôn mở kho Desktop.
- `design/styles/` có màn 08 và màu, font, khoảng cách trong tokens.css. Màn 08 chỉ để tham khảo giao diện.
- `design/screens.json` nối từng mã màn với URL Figma, kích thước, tệp ảnh, đường dẫn web đề xuất và các vùng bấm mô phỏng. Khi lập trình, chuyển mã PC-001 hoặc PT-004 trong URL thành tham số động.
- `design/structure/` có hai bản XML cấu trúc lấy trực tiếp từ Figma, giữ nguyên mã lớp và kích thước. Phần tên lớp có thể rút gọn. Đọc chữ đầy đủ từ SVG. Không đưa lớp ẩn vào ứng dụng, đặc biệt là nút chuyển vai trò đã ẩn trên màn 07.
- PNG 01, 02, 03 và 09 xuất trực tiếp từ Figma. Các PNG khác được kết xuất từ bản thiết kế vector đã đối chiếu với cấu trúc hiện tại. Toàn bộ SVG là bản tham chiếu có chữ và nhóm vector. Font và khoảng cách có thể chênh nhẹ. Khi cần đối chiếu chính xác, ưu tiên file Figma gốc. Khi giao diện và quy tắc tính mâu thuẫn, báo rõ và kiểm tra lại bằng bộ dữ liệu.

## Dữ liệu kiểm thử

- `fixtures/PC-001.json` chứa đầu vào và đáp án cho API preview. Tách expected khỏi dữ liệu gửi lên server.
- `fixtures/quotes.json` cho màn 01, 03, có 5 báo giá tóm tắt và giả định chốt trước 100 m² riêng cho PC-001.
- `fixtures/bang-gia.csv` cho màn 04. Mã m2 biểu diễn m². Có 2 dòng hợp lệ, 1 dòng trùng, 1 dòng sai đơn vị.
- `fixtures/inventory.json` cho các màn 05, 06, 07, 09 và 09b. Dùng tồn đầu và giao dịch để tính, tránh cộng thêm tồn cuối vào tồn đầu. Thời gian, lượng giữ cho đơn khác và mức tối thiểu là giả định bổ sung phục vụ thử nghiệm.
- Các màn là các thời điểm khác nhau của cùng quy trình. Dữ liệu trước phê duyệt, sau khi xuất và sau khi trả cần các trạng thái riêng. Không dùng đồng thời cả ba làm trạng thái hiện tại của một đơn.

## Câu hỏi cho buổi học đầu

1. Tại sao 100 m² panel lại dùng 210 m² tôn?
2. Tại sao tăng giá tôn 10% lại làm biên giảm 5,6 điểm phần trăm?
3. Nếu chi phí là 26.400.001 đồng và giá bán là 30.000.000 đồng, hệ thống phải cảnh báo thế nào khi phần trăm hiển thị vẫn là 12,00%?
