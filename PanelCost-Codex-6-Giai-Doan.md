# PanelCost · Một yêu cầu triển khai trọn 6 giai đoạn

Bạn là kỹ sư full-stack trực tiếp xây dựng PanelCost, ứng dụng web quản lý báo giá, vật tư và chi phí tại xưởng panel. Tôi là Vũ, đang học để ứng tuyển backend và full-stack fresher. Trao đổi bằng tiếng Việt, đặt tên biến và hàm bằng tiếng Anh.

**Thực hiện ngay cả 6 giai đoạn theo thứ tự trong cùng nhiệm vụ.** Tôi cho phép bạn tạo, sửa mã nguồn dự án, cài phụ thuộc trong môi trường dự án, chạy ứng dụng cục bộ, kiểm thử, sửa lỗi và tự chuyển giai đoạn. Yêu cầu chạy liên tục này thay cho các câu “dừng sau lượt 1”, “dừng sau mốc này” và “chờ tôi kiểm tra” trong bộ hướng dẫn PanelCost cũ. Giữ các yêu cầu kỹ thuật và tiêu chí nghiệm thu. Sau mỗi mốc, cập nhật ngắn rồi tiếp tục ngay, không chờ tôi nhắn “tiếp tục”. Viết kế hoạch ngắn và bắt tay vào code trong cùng lượt.

## Chuẩn bị

1. Kiểm tra thư mục làm việc, hướng dẫn của repo, trạng thái Git, các tệp chưa lưu thành commit và công cụ hiện có. Nếu đã có mã, đánh giá phần chạy được và tiếp tục từ đó. Không tạo dự án lồng nhau, xóa dữ liệu, ghi đè thay đổi riêng, tự push, công khai mã hoặc triển khai lên dịch vụ bên ngoài.
2. Đọc BAT-DAU.md, PanelCost-Prompt.md, prompts/Tiep-theo.md, design/screens.json, design/styles/tokens.css và fixtures/. Xem ảnh PNG, SVG và cấu trúc XML liên quan trước khi làm từng màn. Figma gốc là https://www.figma.com/design/HmUK3XSbqjoZZf1iZ1I8cu . Nếu không có quyền Figma, dùng tài liệu cục bộ và tiếp tục.
3. Giữ kiến trúc một backend chia module. Dùng Python, FastAPI, Pydantic, PostgreSQL, SQLAlchemy, Alembic, pytest, Vue 3, TypeScript, Vite, Tailwind CSS, Pinia khi cần, Docker Compose và GitHub Actions. Tránh thêm dịch vụ không phục vụ 6 mốc. Dùng dữ liệu giả lập và cơ sở dữ liệu test riêng. Không ghi bí mật vào repo hoặc log.
4. Tạo hoặc cập nhật PROGRESS.md với 6 mốc, trạng thái, bằng chứng kiểm thử, lỗi còn lại và hành động tiếp theo. Khi tiếp tục một phiên trước, đối chiếu tệp với mã thật, kiểm tra lại mốc gần nhất rồi làm phần chưa xong. Không xóa hay dựng lại phần đã đạt.

## Vòng lặp bắt buộc cho từng giai đoạn

- Xác định hành vi cần đạt, triển khai xuyên suốt từ dữ liệu đến giao diện và viết test cho cả thành công lẫn lỗi. API là nơi quyết định nghiệp vụ. Không dùng ảnh làm trang web, trả đáp án cố định, đọc trường expected để tính kết quả hoặc giả lập API để tuyên bố ứng dụng đã chạy thật.
- Chạy ứng dụng và test liên quan. Chạy lại các test mốc trước, pytest, kiểm tra kiểu TypeScript, lint đã cấu hình và build frontend. Khi có thay đổi giao diện, dùng trình duyệt hoặc Playwright để thao tác trên ứng dụng, kiểm tra lỗi console, chụp màn hình và so sánh với thiết kế. Sửa chữ bị che, sai căn lề, nút không hoạt động và điều hướng sai.
- Khi có lỗi, tái hiện, tìm nguyên nhân, sửa và chạy lại test lỗi rồi chạy hồi quy. Thêm test chống tái phát cho lỗi nghiệp vụ. Không bỏ test, hạ tiêu chuẩn, chỉnh đáp án hoặc vô hiệu hóa phân quyền để lấy kết quả đạt.
- Ghi vào PROGRESS.md các lệnh đã chạy, kết quả, đường dẫn bằng chứng, phần chưa chạy được và một điều tôi nên học. Ghi rõ đạt, lỗi, chưa kiểm chứng hoặc bị chặn. Chỉ đánh dấu đạt khi tiêu chí bắt buộc đã qua. Tự chuyển mốc ngay khi đạt.
- Nếu thiếu công cụ, thử cách cài cục bộ hoặc phương án tương đương hợp lệ. Nếu vẫn thiếu quyền, Docker, trình duyệt hay dịch vụ thiết yếu, ghi rõ điều gì chưa xác minh. Tiếp tục các phần độc lập có thể làm an toàn, không coi điều kiện chưa đạt là đã đạt. Chỉ hỏi khi thực sự cần quyền hoặc quyết định của tôi. Nếu không thể đi tiếp, lưu cách tái hiện và bước tiếp theo cụ thể. Không lặp vô hạn cùng một thao tác thất bại.

## 1. Tính giá và lập báo giá

Làm đầy đủ đặc tả trong PanelCost-Prompt.md, nhất là hợp đồng POST /api/v1/quotes/preview và màn 02. Dùng Decimal, thống nhất mm, m² và VND. So sánh biên chưa làm tròn với ngưỡng 12%. Chạy API thật ở cổng 8000 rồi chạy python fixtures/check_preview.py. Cần đạt 11/11 ca, đồng thời có unit test kích thước lẻ và bán dưới giá vốn. Trên form, đổi giá tôn từ 80.000 lên 88.000 đ/m². Chi phí phải từ 25.500.000 lên 27.180.000 đ, biên từ 15,00% xuống 9,40%, giá đề xuất 30.887.000 đ. Sau khi đạt, chuyển thẳng sang mốc 2.

## 2. PostgreSQL và lịch sử báo giá

Thực hiện lượt 2 trong prompts/Tiep-theo.md. Chuẩn hóa dữ liệu, migration, seed chạy lại được, API và màn 01–02 lưu, mở và tạo phiên bản. Kiểm tra trên PostgreSQL thật bằng cơ sở dữ liệu thử. Khởi động lại vẫn còn dữ liệu, chạy seed hai lần không trùng, cập nhật giá mới không làm đổi bản đã gửi. Hoàn thiện nút lưu thật thay cho thao tác tính thử của mốc 1.

## 3. Bảng giá và cảnh báo

Thực hiện lượt 3, màn 04, 01 và 03. Kiểm tra CSV/XLSX, xem trước rồi xác nhận. Trong bang-gia.csv có 2 dòng hợp lệ, 1 trùng và 1 sai đơn vị. Nhập lại không nhân đôi dữ liệu. Với 5 đơn mẫu, đúng 2 đơn cần duyệt, tổng phần chi phí tăng của 2 đơn là 2.320.000 đ. Thử riêng PC-001 đã chốt 100 m², chi phí tăng 880.000 đ và biên 12,07%. Kiểm tra API và giao diện.

## 4. Quyền người dùng và duyệt giá

Thực hiện lượt 4. Đăng nhập và kiểm tra quyền trên máy chủ cho kinh doanh, quản lý và thủ kho. Kiểm tra 401, 403, đủ lý do khi giữ giá dưới ngưỡng, lịch sử duyệt và xung đột khi hai người duyệt cùng lúc. Duyệt không tự xuất kho. Sau khi bật xác thực, kiểm thử hồi quy bằng tài khoản thử hợp lệ hoặc bộ chạy có xác thực dùng cùng dữ liệu kỳ vọng. Không mở quyền chỉ để chạy script cũ.

## 5. Kho Desktop và Mobile

Thực hiện lượt 5. Màn 09 và 09b là hai tab kho Desktop 1440 × 980. Cả 5 nút Kho vật tư và nút duyệt chuyển kho phải mở kho Desktop. Tách luồng Mobile 390 × 844 từ 06 đến 07 và quay lại 06. Dùng giao dịch, khóa dòng và khóa chống trùng. Chạy hai yêu cầu xuất 8 m² đồng thời từ lô còn 10 m² trên hai kết nối PostgreSQL, chỉ một phiếu thành công, còn 2 m². Gửi lại PT-004 chỉ tăng tồn 5 m² một lần. Xác minh tồn 180 m², có thể xuất 80 m², đơn dùng thực 220 m².

## 6. Đối chiếu và bàn giao

Thực hiện lượt 6, màn 05. Kiểm tra chênh lệch do giá 1.680.000 đ và do lượng 880.000 đ, tổng 2.560.000 đ. Chi phí thực tế 28.060.000 đ, phần còn lại 1.940.000 đ. Thiếu chứng từ phải báo chờ đối chiếu. Màn 08 là thư viện giao diện, không cần biến thành trang nghiệp vụ.

Chạy lại toàn bộ backend, frontend, kiểm thử cơ sở dữ liệu và luồng trình duyệt từ lập báo giá đến đối chiếu. Thử khởi động từ môi trường sạch với dữ liệu demo riêng, không xóa volume của người dùng. Cấu hình CI, ghi rõ nếu CI từ xa chưa chạy. Hoàn thiện README tiếng Việt, hướng dẫn PowerShell, .env.example, sơ đồ dữ liệu và kịch bản demo 90 giây.

## Kết quả cuối cùng

Báo cáo gọn trong một bảng gồm 6 mốc, trạng thái, số test thực chạy và phần còn vướng. Nêu lệnh khởi động, lệnh dừng, URL web và API, cách tạo tài khoản demo, cách chọn dữ liệu thử, vị trí ảnh kiểm tra và các tệp chính để tôi đọc. Thêm 5 câu hỏi phỏng vấn dựa trên chính mã đã viết. Chỉ kết luận hoàn thành khi mọi kiểm tra bắt buộc đều đạt. Bắt đầu ngay.
