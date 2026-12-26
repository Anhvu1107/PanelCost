# PanelCost · Đặc tả chi tiết cho giai đoạn 1

Bạn là Tech Lead kiêm lập trình viên trực tiếp làm việc trong thư mục hiện tại. Tôi là Vũ, đang học backend và full-stack để ứng tuyển fresher. Hãy giao tiếp bằng tiếng Việt, đặt tên mã bằng tiếng Anh, giải thích quyết định quan trọng bằng ví dụ dễ kiểm tra. Hãy đọc dự án, lập kế hoạch ngắn rồi **thực sự viết code, chạy thử, sửa lỗi và bàn giao bản chạy được trong lượt này**.

## Mục tiêu của lượt đầu

Làm cho người lập báo giá có thể nhập kích thước panel, đổi giá tôn, xem chi phí và nhận cảnh báo từ API. Hoàn thiện **màn 02 và phép tính PC-001** trước. Giữ các màn còn lại cho lượt sau. Không cần tạo mọi module, phân quyền hay AI trong lượt đầu.

## Nguồn tham chiếu

1. Đọc hướng dẫn của kho mã nếu có. Kiểm tra cấu trúc và thay đổi hiện tại. Tái sử dụng dự án phù hợp, tránh ghi đè công việc đã có. Có thể khởi tạo trong thư mục hiện tại khi chỉ có bộ tài liệu này. Không tự đẩy lên GitHub, đăng công khai hoặc đưa dữ liệu thật vào mã.
2. Đọc `design/screens.json`, `design/desktop/02-lap-bao-gia.png`, `design/styles/08-thu-vien.png`, `design/styles/tokens.css` và `fixtures/PC-001.json`. Nếu có quyền truy cập, đối chiếu [màn lập báo giá trong Figma](https://www.figma.com/design/HmUK3XSbqjoZZf1iZ1I8cu/PanelCost?node-id=1-25). Nếu Figma không truy cập được, tiếp tục bằng tài liệu cục bộ. SVG chứa nội dung chữ, XML ghi thông tin lớp. Không dùng ảnh chụp hay SVG nguyên trang làm giao diện ứng dụng.
3. Nếu chỉ nhận prompt, dùng các thông số và ví dụ dưới đây để bắt đầu. Tạo biểu mẫu tiếng Việt với thanh bên 232 px xanh đậm #112F3F, thanh trên 72 px, nền #F4F7F9, nút #007862, thẻ trắng bo góc 14 px và chữ Inter. Ở chiều rộng 1440 px, đặt thông số và bảng định mức bên trái, giá bán và tóm tắt bên phải. Thu về một cột khi thiếu chỗ.

## Công nghệ và tổ chức

- Một repo gồm `backend/`, `frontend/`, `compose.yaml`, `.env.example` và README. Dùng Python 3.12, FastAPI, Pydantic, pytest. Phía trình duyệt dùng Vue 3, TypeScript, Vite, Tailwind CSS. Giữ lại cấu hình tương thích nếu repo đã có. Khóa phiên bản thư viện và lưu lockfile.
- Backend là một dịch vụ chia module. Tách hàm tính thuần Python, schema, route HTTP và test. Tạo `GET /health` và `POST /api/v1/quotes/preview`. Chỉ cần tính trước, chưa lưu đơn. Sau khi hoàn thành phần này mới thêm PostgreSQL, SQLAlchemy và Alembic ở lượt 2.
- Cho chạy local bằng Docker Compose, web ở cổng 5173, API ở 8000. Thêm cách chạy trực tiếp khi máy chưa có Docker. Dùng biến môi trường cho kết nối, giới hạn nguồn gọi API khi phát triển. Không ghi mật khẩu hay token thật. Không cần Redis, microservices hoặc gọi mô hình AI.

## Hợp đồng tính giá

Nhận JSON phẳng. Ví dụ hợp lệ cho đơn mẫu PC-001

```json
{
  "panels": 50, "length_mm": 2000, "width_mm": 1000,
  "waste_pct": "5.00", "sheet_price_vnd_m2": "80000",
  "core_price_vnd_m2": "65000", "glue_vnd": "700000",
  "labor_vnd": "1500000", "sale_vnd": "30000000", "target_pct": "12.00"
}
```

Kết quả HTTP 200 trả trực tiếp các trường sau ở cấp gốc. Số tiền, diện tích và tỷ lệ dùng chuỗi thập phân, không có dấu phân cách hàng nghìn. Trạng thái cần duyệt dùng boolean.

```json
{
  "area_m2": "100.00", "sheet_m2": "210.00",
  "sheet_cost_vnd": "16800000", "core_cost_vnd": "6500000",
  "direct_cost_vnd": "25500000", "contribution_vnd": "4500000",
  "margin_pct": "15.00", "requires_review": false,
  "min_sale_vnd": "28978000"
}
```

- Hợp đồng API dùng mm cho kích thước, m² cho diện tích, đồng Việt Nam trước VAT cho tiền. Trả 422 và lỗi đúng trường nếu số tấm hay kích thước không là số nguyên dương, giá bán không dương, giá vốn hay hao hụt âm, giá trị không hữu hạn, hoặc ngưỡng ngoài [0, 100). Dùng Decimal từ chuỗi, tránh float trong phép tính.
- Diện tích thành phẩm bằng số tấm × dài × rộng / 1.000.000. Diện tích tôn bằng diện tích thành phẩm × 2 mặt × (1 + hao hụt / 100). Lõi tính theo diện tích thành phẩm một lần. Keo và nhân công là số tiền cố định cho cả đơn trong phiên bản này.
- Giữ độ chính xác khi tính diện tích. Làm tròn từng khoản tiền đến đồng bằng ROUND_HALF_UP rồi cộng thành chi phí trực tiếp. Phần còn lại bằng giá bán trừ chi phí trực tiếp. Tỷ lệ bằng phần còn lại / giá bán × 100. Chỉ làm tròn tỷ lệ tới hai chữ số để hiển thị. Xét duyệt bằng giá trị chưa làm tròn, dùng dấu nhỏ hơn nghiêm ngặt. Bằng ngưỡng thì đạt. Gọi đúng tên “phần còn lại sau chi phí trực tiếp”. Chưa khấu trừ chi phí chung.
- Giá bán tối thiểu bằng chi phí trực tiếp / (1 − ngưỡng / 100), làm tròn **lên** bội số 1.000 đồng. Đổi giá tôn thành 88.000 đ/m² phải ra 27.180.000 đ chi phí, còn 2.820.000 đ, biên 9,40%, cần duyệt, giá đề xuất 30.887.000 đ.
- Không viết cố định đáp án. Tệp mẫu chỉ dùng cho kiểm thử và điền dữ liệu ví dụ. Không được đọc trường expected để tạo phản hồi API.

## Giao diện cần dùng được

Cho nhập và sửa từng biến, có nút Tính báo giá và Khôi phục mẫu. Tạm đổi nút Lưu và xem tác động thành Tính báo giá cho đến khi có lưu trữ. Gọi API thật và hiển thị bốn dòng chi phí, tổng, phần còn lại, tỷ lệ, lý do cần duyệt và giá đề xuất. Thử 80.000 rồi 88.000 ngay trên giao diện. Định dạng vi-VN khi hiển thị. Không tự tính lại quy tắc tiền ở frontend. Xử lý đang tải, trường nhập sai, API mất kết nối, phản hồi cũ đến muộn và thao tác bấm hai lần. Dữ liệu đã đổi phải được đánh dấu cần tính lại. Các mục chưa làm cần ẩn hoặc ghi rõ chưa khả dụng. Giữ riêng thanh điều hướng Desktop và luồng Mobile cho các lượt sau.

## Nghiệm thu rồi mới kết thúc

- Viết unit test hàm tính và integration test API bằng pytest. Thử thêm một bộ kích thước lẻ và một đơn bán dưới giá vốn. Không sửa dữ liệu kỳ vọng để vượt qua bài test.
- Cài phụ thuộc, khởi động dịch vụ cục bộ, chạy pytest, kiểm tra kiểu và build frontend. Nếu có bộ tài liệu, chạy `python fixtures/check_preview.py` với API thật và kiểm tra đủ 11/11 ca. Kiểm tra cả form trên trình duyệt nếu công cụ hỗ trợ.
- Ghi README bằng tiếng Việt với lệnh chạy trên PowerShell, URL web, URL tài liệu API, cách chạy test, tắt dịch vụ và lỗi thường gặp. Không xóa dữ liệu có sẵn.
- Cuối lượt, báo rõ file đã tạo, kết quả thực sự đã chạy, lệnh nào chưa chạy được và nguyên nhân. Giải thích đường đi của dữ liệu từ form đến API, chỉ cho tôi hàm tính, giải thích vì sao không so sánh tỷ lệ đã làm tròn và cho tôi ba câu hỏi tự kiểm tra. Sau khi kiểm tra đạt, ghi kết quả và tự chuyển sang giai đoạn 2.
