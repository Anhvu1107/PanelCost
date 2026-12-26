# API PanelCost v1

Mở [Swagger UI](http://127.0.0.1:8000/docs) khi API chạy hoặc đọc [OpenAPI JSON](openapi.json). Các đường dẫn trong bảng dùng tiền tố `/api/v1`, riêng `GET /health` kiểm tra kết nối DB ở cấp gốc. Giao diện Vue gọi cùng nguồn qua proxy Vite. Đơn vị tiền là VND trước VAT, kích thước mm, diện tích m², ngày YYYY-MM-DD, hiển thị giờ theo Asia/Ho_Chi_Minh.

## Ví dụ PowerShell có phiên đăng nhập

Chạy tại thư mục gốc với .env do script tạo và API đang chạy. Ví dụ này chỉ tính thử và đăng xuất.

```powershell
$base = 'http://127.0.0.1:8000/api/v1'
$password = ((Get-Content .env | Where-Object { $_ -match '^DEMO_PASSWORD=' }) -replace '^DEMO_PASSWORD=', '')
$body = @{username='sales'; password=$password} | ConvertTo-Json
Invoke-RestMethod "$base/auth/login" -Method Post -Body $body -ContentType application/json -SessionVariable pc
$sample = (Get-Content -Raw -Encoding UTF8 fixtures/PC-001.json | ConvertFrom-Json).cases[0].request
Invoke-RestMethod "$base/quotes/preview" -WebSession $pc -Method Post -ContentType application/json -Body ($sample | ConvertTo-Json)
Invoke-RestMethod "$base/auth/logout" -WebSession $pc -Method Post
```

## Danh mục

| Phương thức và đường dẫn | Quyền hoặc vai trò | Nội dung |
|---|---|---|
| POST /auth/login | Công khai | username, password. Trả hồ sơ và đặt cookie panel_session. |
| GET /auth/session | Công khai | user hoặc null, ngày, cờ demo. |
| POST /auth/logout | Phiên hiện tại | Xóa phiên DB và cookie. |
| GET /admin/users | admin | Danh sách users, bộ quyền presets, nhãn labels và quyền phụ thuộc requires. |
| POST /admin/users | admin | Tạo mới, trả 201 và hồ sơ. |
| POST /admin/users/{username} | admin | Sửa họ tên, vai trò, quyền, tùy chọn đặt lại mật khẩu. |
| POST /admin/users/{username}/status | admin | Khóa bằng active=false hoặc mở khóa bằng active=true. |
| POST /quotes/preview | `quotes.write` | JSON phẳng, nhận kết quả trực tiếp, không lưu. |
| POST /quotes | `quotes.write` | code, project, customer tùy chọn, inputs, valid_until tùy chọn, locked_m2 và lock_ref. Trả 201. |
| GET /quotes | `quotes.read` | Phiên bản hiện hành, ảnh hưởng giá, review_count và total_delta. |
| GET /quotes/{code} | `quotes.read` | Thêm ?version=1 để đọc bản cũ và ?locked_m2=100 để thử lượng chốt. snapshot là dữ liệu gốc, impact là phép tính hiện tại. |
| POST /quotes/{code}/versions | `quotes.write` | revision, inputs và thông tin chốt, hạn mới. Tạo bản nháp tiếp theo. |
| POST /quotes/{code}/send | `quotes.send` | revision. Ghi sent_at nếu còn hạn và đã rõ lượng chốt. |
| POST /quotes/{code}/approve | `quotes.approve` | revision, price_id lấy từ impact, reason bắt buộc khi dưới ngưỡng. Không ghi phiếu. |
| GET /quotes/{code}/approvals | `quotes.read` | Người, giờ, phiên bản, trước và sau, lý do, biên và mã giá. |
| POST /prices/preview | `prices.preview` | multipart/form-data trường file. Trả id và từng dòng valid, invalid, duplicate hoặc conflict. |
| POST /prices/{batch_id}/confirm | `prices.confirm` | Dùng id từ xem trước. Trả inserted. Chỉ áp dụng dòng hợp lệ nếu không có xung đột. HTTP 409 nếu giá nền đã thay đổi, cần xem trước lại. |
| GET /prices | `prices.preview` | Lịch sử gồm sku, name, unit, price và effective_date, từ ngày mới đến cũ. |
| GET /stock | `stock.read` | lots, orders, selected, movements. Có thể truyền ?order=PC-001. |
| GET /stock/returns/{order} | `stock.return` | ?lot=T-012&quantity=5. Tính trước lượng dùng sau trả, không ghi. |
| POST /stock/movements | `stock.receipt`, `stock.issue` hoặc `stock.return` | Phiếu nhập, xuất, trả. Ví dụ bên dưới. |
| GET /stock/movements/{reference} | `stock.read` | Đọc kết quả phiếu đã lưu. |
| GET /orders/{code}/reconciliation | `reconciliation.read` | pending kèm reason hoặc ready với các thành phần chênh lệch. Trường new_references cho biết phiếu phát sinh khi cần xác nhận lại và có quyền xem kho. |
| POST /orders/{code}/reconciliation | `reconciliation.confirm` | revision, movement_ids đúng danh sách GET, mã chứng từ reference, actual_price và confirmed=true. Cần giá trị boolean true, số 1 và chuỗi trả 422. |

Hồ sơ đăng nhập có username, name, role và mảng permissions chứa các quyền nghiệp vụ có hiệu lực. Trong Swagger, gọi login ở cùng host để trình duyệt tự đính kèm cookie. Với cookie HttpOnly không cần chép token. Phiên 8 giờ tính theo đồng hồ thật kể cả ngày demo cố định.

### Dữ liệu preview

```json
{
  "panels":50, "length_mm":2000, "width_mm":1000,
  "waste_pct":"5.00", "sheet_price_vnd_m2":"80000",
  "core_price_vnd_m2":"65000", "glue_vnd":"700000",
  "labor_vnd":"1500000", "sale_vnd":"30000000", "target_pct":"12.00"
}
```

Ba trường đầu là số nguyên dương. Dùng chuỗi thập phân không phân nhóm cho giá, tỷ lệ. Kết quả trả area_m2, sheet_m2, sheet_cost_vnd, core_cost_vnd, glue_vnd, labor_vnd, direct_cost_vnd, contribution_vnd, margin_pct, min_sale_vnd và boolean requires_review. Bộ dữ liệu chuẩn ở fixtures/PC-001.json.

### Phiếu trả cho trạng thái before

```json
{
  "reference":"PT-004", "key":"PT-004", "kind":"RETURN",
  "lot":"T-012", "unit":"m2", "quantity":"5", "order":"PC-001",
  "note":"Tôn dư còn sử dụng được"
}
```

Gửi lại cùng nội dung và key để nhận đúng kết quả lúc ghi, kể cả khi lô đã có giao dịch khác. RECEIPT yêu cầu order=null. ISSUE và RETURN cần mã đơn được duyệt hoặc đã ký. Đơn vị phải trùng vật tư của lô.

### Quản trị nhân viên

Các đối tượng tạo và sửa đều cần `name` (1–120 ký tự) và `role` (sales, manager, warehouse hoặc admin). Khi tạo, truyền thêm `username` và `password` từ 12–256 ký tự, khác mật khẩu dùng chung. Khi sửa cần `revision` hiện hành, có thể bỏ qua `password` trừ khi nâng nhân viên lên admin. Tên đăng nhập không thay đổi. Máy chủ không trả mật khẩu hoặc giá trị băm.

Trường `permissions` là **toàn bộ danh sách** quyền được cấp. Giá trị `null` khôi phục mặc định theo vai trò, còn `[]` thu hồi mọi quyền nghiệp vụ. Nếu bỏ qua trường này khi sửa mà không đổi vai trò, quyền cũ được giữ. Khi tạo hoặc đổi vai trò, bỏ qua trường này sẽ dùng mặc định mới. Đối tượng trả về có `custom`, `active` và `revision`. Quyền quản trị tài khoản luôn đi cùng vai trò admin, không nằm trong permissions.

Ví dụ sửa nhân viên ở lần cập nhật đầu tiên để chỉ cho xem và nhập kho bằng `POST /api/v1/admin/users/ngoc.kho`.

```json
{"name":"Trần Ngọc Mai","role":"warehouse","revision":1,"permissions":["stock.read","stock.receipt"]}
```

Dùng revision mới nhất từ kết quả để gửi `{"revision":2,"active":false}` đến `POST /api/v1/admin/users/ngoc.kho/status`. Sai revision, tự khóa hoặc tự hạ vai trò trả 409. Quyền không tồn tại, bị lặp hoặc thiếu điều kiện trả 422. Cần quyền xem báo giá để xem đối chiếu, cần xem đối chiếu để xác nhận. Giao diện áp dụng các điều kiện từ `requires`. Tra [danh mục](../backend/permissions.py) để biết đầy đủ quan hệ.

### Lỗi

401 chưa xác thực, 403 thiếu quyền, sai vai trò hoặc nguồn POST, 404 không tìm thấy bản ghi, 409 dữ liệu cũ, tồn không đủ hoặc trùng khóa khác nội dung, 413 vượt giới hạn tệp, 422 sai trường hoặc thiếu bằng chứng. Đọc `detail`, trường không hợp lệ có vị trí `loc`. Giới hạn 2 MB, XLSX một trang, tối đa 5.000 dòng dữ liệu, không quy đổi đơn vị tự động.

## Giới hạn dữ liệu và kiểm tra đầu vào

- Với quyền đọc đối chiếu, `movements` chứa các phiếu tôn. Khi thiếu `stock.read`, mỗi phiếu chỉ có `reference, kind, quantity, lot, sku, unit`. API đọc chi tiết phiếu trả 403 cho tài khoản đó. Trường `movement_ids` đại diện cho toàn bộ phiếu của đơn, kể cả vật tư khác. Gửi nguyên danh sách vừa đọc khi xác nhận. Khi nhận 409, tải lại báo cáo và kiểm tra chứng từ mới.
- Phiếu xuất và trả bắt buộc có mã đơn. Mã chỉ gồm khoảng trắng trả 422. Mã đơn không gắn với phiếu nhập.
- Bảng giá yêu cầu ngày lịch YYYY-MM-DD và giá nguyên dương tính bằng đồng. Dùng 88000 trong CSV. Dấu phân cách nhóm hàng nghìn dùng khi gõ trong biểu mẫu báo giá. Các giá trị 88_000 hoặc ngày tuần ISO không hợp lệ trong tệp nhập.
