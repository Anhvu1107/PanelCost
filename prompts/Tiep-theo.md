# Các lượt phát triển sau khi đã có màn tính giá

Tự thực hiện lần lượt từng phần trong cùng repo theo PanelCost-Codex-6-Giai-Doan.md. Mỗi lượt, yêu cầu AI đọc README, thay đổi hiện tại, quy tắc của PanelCost-Prompt.md và đúng hình tham chiếu trong design/screens.json. Duy trì lệnh chạy cũ nếu có thể. Yêu cầu AI thực hiện, chạy kiểm thử hồi quy, cập nhật README và giải thích một quyết định kỹ thuật bằng tiếng Việt. Không công khai ứng dụng hoặc dữ liệu thật.

## Lượt 2 · Lưu báo giá và khôi phục phiên bản

> Hãy triển khai ngay phần lưu trữ. Thêm PostgreSQL vào Docker Compose, SQLAlchemy 2, Alembic, healthcheck và bộ nạp dữ liệu mẫu chạy nhiều lần không trùng. Lưu khách hàng, vật tư, phiên bản bảng giá, báo giá và các dòng chi phí theo phiên bản. Dùng NUMERIC và ràng buộc đơn vị. Lưu đủ dữ liệu đầu vào để tính lại và lưu kết quả đã chốt. Giữ nguyên API preview. Thêm API tạo, liệt kê, xem chi tiết, tạo bản kế tiếp và đánh dấu đã gửi. Một bản đã gửi là bất biến. Dùng giao dịch và khóa duy nhất cho cặp báo giá, số phiên bản. Từ màn 02 có thể lưu rồi tải lại. Xây màn 01 đọc cơ sở dữ liệu và cho mở từng báo giá. Dùng fixtures/quotes.json làm ví dụ tóm tắt. Chỉ PC-001 có đầy đủ định mức. Không bịa chứng từ hay chi phí từng dòng cho các bản tóm tắt. Viết test chứng minh giá mới không sửa được bản cũ và khởi động lại dịch vụ vẫn còn dữ liệu.

## Lượt 3 · Nhập bảng giá và cảnh báo

> Dựng màn 04 và hoàn thiện màn 01, 03. Dùng fixtures/bang-gia.csv cho nhập thử và hỗ trợ thêm XLSX. Chấp nhận đúng các cột dự kiến. Xem trước, kiểm tra, xác nhận rồi mới ghi. Tôn TON-060 đang quản lý theo m² với giá 110.000 đ/m². Phiếu nhập thử có hai dòng hợp lệ, một dòng lặp chính xác và một dòng sai đơn vị kg. Chỉ nhập hai dòng hợp lệ sau khi xác nhận. Nếu hai giá xung đột cho cùng mã, đơn vị và thời điểm, yêu cầu xử lý thay vì chọn tùy ý. Nhập lại không tạo bản trùng. Dùng lịch sử giá theo ngày hiệu lực. Cố định ngày demo 18/01/2027 trong bộ test.
>
> Chi phí tăng do giá bằng (lượng định mức − lượng có chứng từ chốt giá) × (giá mới − giá gốc). Chặn lượng đã chốt âm hoặc lớn hơn định mức. Phân biệt đã chốt giá với đã giữ hàng trong kho. Thiếu thông tin chốt giá phải hiển thị cần xác minh. Chỉ rà soát báo giá đã gửi còn hiệu lực và chưa ký. Năm báo giá mẫu có hai đơn dưới ngưỡng 12%, tổng tăng của hai đơn là 2.320.000 đ. Với PC-001 đã chốt 100 m² ở giá cũ, chỉ 110 m² biến động. Chi phí tăng 880.000 đ, biên 12,07%, không cảnh báo. Chạy cả hai kịch bản và kiểm tra số liệu qua API.

## Lượt 4 · Đăng nhập, phân quyền và phê duyệt

> Triển khai đăng nhập bằng thư viện xác thực được duy trì, mã hóa băm mật khẩu bằng Argon2id và cơ chế xác thực có thời hạn. Chọn cách lưu token phù hợp với trình duyệt, ghi rõ vòng đời phiên và kiểm thử đăng xuất. Không ghi token vào log. Phân quyền phía server cho kinh doanh, quản lý, thủ kho. Kinh doanh lập phiên bản, quản lý xác nhận bảng giá và duyệt, thủ kho ghi phiếu. Bổ sung giao diện đăng nhập tối giản theo màu sẵn có. Kiểm tra 401 khi chưa đăng nhập và 403 khi sai vai trò dù gọi API trực tiếp.
>
> Tại màn 03, giữ giá dưới ngưỡng cần lý do. Sửa giá tạo phiên bản mới. Xử lý hai quản lý duyệt cùng lúc bằng kiểm tra phiên bản và trả 409 khi xung đột. Lưu người, thời gian, trạng thái trước sau, phiên bản và lý do. Không tự sửa hợp đồng đã ký. Sau khi duyệt, chuyển sang trang kho Desktop với mã đơn trong ngữ cảnh. Nút này chưa được tự sinh phiếu xuất, phiếu trả hay giảm tồn.

## Lượt 5 · Kho Desktop và thủ kho Mobile

> Tạo kho theo lô và nhật ký giao dịch trên PostgreSQL. Dùng fixtures/inventory.json với ngày địa phương ở TP.HCM. Tồn thực = tồn đầu + nhập + trả − xuất. Có thể xuất = tồn thực − đã giữ cho các đơn khác. Chỉ cộng, trừ trong cùng đơn vị. Cảnh báo khi lượng có thể xuất dưới ngưỡng của từng lô. Lưu phiếu và cập nhật tồn trong cùng giao dịch. Khóa dòng tồn theo lô, kiểm tra số trả không vượt tổng đã xuất ròng của đúng đơn và lô. Chống gửi trùng bằng khóa idempotency duy nhất, cùng khóa và nội dung trả lại kết quả cũ, khác nội dung trả 409. Kiểm thử bằng PostgreSQL thật với hai kết nối cùng xuất 8 m² từ lô chỉ còn 10 m². Chỉ một lần thành công, còn 2 m².
>
> Dựng màn 09 và 09b dưới cùng bố cục Desktop. Nút Kho vật tư và nút duyệt chuyển kho từ Desktop luôn đến /kho/ton-kho. Hai tab đổi nội dung ngay trong trang. Dựng luồng thủ kho riêng ở /m/kho, màn 06 gửi phiếu và 07 nhận xác nhận từ máy chủ. Đường dẫn sau khi xác nhận chỉ quay về phiếu Mobile. Giao diện dùng chung API. Cung cấp hai trạng thái dữ liệu thử riêng. Trước khi trả, chỉ nạp bốn giao dịch đầu và lô T-012 còn 175 m². Sau khi trả PT-004 đúng một lần, tồn lên 180 m², lượng có thể xuất còn 80 m², đơn dùng thực 220 m². Không nạp sẵn PT-004 rồi lại cộng thêm 5 m². Dùng Playwright kiểm tra hai luồng không bị nhảy thiết bị.

## Lượt 6 · Đối chiếu chi phí và bàn giao

> Dựng màn 05 từ dữ liệu đã xác nhận. Nếu thiếu chứng từ, hiển thị chờ đối chiếu. Với PC-001 chưa chốt giá, tôn thực mua ở 88.000 đ/m², các khoản ngoài tôn giữ nguyên. Lượng thực dùng bằng 225 − 5 = 220 m². Tác động do giá bằng 210 × 8.000 = 1.680.000 đ. Do lượng bằng (220 − 210) × 88.000 = 880.000 đ. Tổng lệch 2.560.000 đ phải bằng 28.060.000 − 25.500.000. Phần còn lại 1.940.000 đ, tương đương 6,47% trước chi phí chung. Chỉ dùng công thức đơn giá chung cho kịch bản một giá, không trộn với ví dụ chốt 100 m².
>
> Thêm kiểm thử xuyên suốt, CI cho backend và frontend, sơ đồ dữ liệu, hướng dẫn khởi động từ máy sạch, mô tả quyền, tài khoản demo chỉ cho môi trường phát triển và video demo đề cương 90 giây. Kiểm tra 1440 × 980 và 390 × 844. Báo kết quả thực chạy, giới hạn, phần chưa xác minh. Đánh dấu số liệu giả lập. Không tự suy ra tỷ lệ cải thiện hoặc hiệu quả sử dụng tại xưởng.
