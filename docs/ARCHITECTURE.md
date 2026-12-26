# Kiến trúc PanelCost

PanelCost là một ứng dụng FastAPI chia module, dùng một PostgreSQL và một giao diện Vue 3. Các màn Desktop và Mobile gọi cùng dịch vụ. Vite chuyển tiếp /api đến FastAPI. Vue Router quản lý URL, biến ref dùng chung trong session.ts giữ hồ sơ tối thiểu trong bộ nhớ. Không lưu mật khẩu hay token vào localStorage. Phần hiển thị dùng Tailwind, Inter cục bộ và biến màu từ thiết kế.

```mermaid
flowchart LR
  D[Vue Desktop] --> V[Vite]
  M[Vue Mobile] --> V
  V -->|HTTP /api/v1| A[FastAPI]
  A --> U[auth + permissions + accounts]
  A --> Q[quotes + pricing]
  A --> P[prices + approval]
  A --> S[stock]
  A --> R[reconcile]
  U --> T[SQLAlchemy Session]
  Q --> T
  P --> T
  S --> T
  R --> T
  T --> DB[(PostgreSQL)]
  AL[Alembic] --> DB
```

## Cấu trúc dữ liệu

[SQL tạo lược đồ](schema.sql) xuất từ sáu migration trong [backend/migrations/versions](../backend/migrations/versions). Dùng Alembic để khởi tạo và nâng cấp. SQL cung cấp bản đọc độc lập, tránh chạy lại trong DB đã có migration.

```mermaid
erDiagram
  CUSTOMERS o|--o{ QUOTES : owns
  QUOTES ||--|{ VERSIONS : has
  VERSIONS ||--o{ COST_LINES : contains
  MATERIALS o|--o{ COST_LINES : identifies
  MATERIALS ||--o{ VERSIONS : sheet
  MATERIALS ||--o{ PRICES : dated
  MATERIALS ||--o{ LOTS : groups
  LOTS ||--o{ MOVEMENTS : logs
  VERSIONS o|--o{ MOVEMENTS : consumes
  USERS ||--o{ MOVEMENTS : posts
  USERS ||--o{ SESSIONS : opens
  USERS ||--o{ ACCOUNT_EVENTS : actor
  USERS ||--o{ ACCOUNT_EVENTS : subject
  USERS {
    string username PK
    string role
    boolean active
    jsonb permissions
    int revision
  }
  USERS ||--o{ APPROVALS : decides
  PRICES ||--o{ APPROVALS : references
  VERSIONS ||--o| APPROVALS : approved
  VERSIONS ||--o{ RECONCILIATION_PROOFS : verifies
  USERS ||--o{ RECONCILIATION_PROOFS : confirms
  IMPORT_BATCHES {
    int id PK
    string name
    jsonb rows
    int confirmed
  }
  QUOTES {
    string code PK
    int customer_id FK
    int latest
    int revision
    string status
  }
  VERSIONS {
    int id PK
    string code FK
    int number
    date valid_until
    numeric sheet
    numeric locked
    numeric base_price
    numeric sale
    numeric cost
    jsonb inputs
    jsonb snapshot
  }
  MOVEMENTS {
    int id PK
    string reference UK
    string request_key UK
    int version_id FK
    string lot FK
    numeric quantity
    jsonb result
  }
```

### Đọc mã theo luồng

1. [Editor.vue](../frontend/src/Editor.vue) thu số liệu và gửi JSON. [schemas.py](../backend/schemas.py) kiểm tra, [pricing.py](../backend/pricing.py) tính. Với 50 tấm 2.000 × 1.000 mm, diện tích là 100 m². Hai mặt nhân 1,05 thành 210 m². Giữ đủ chữ số diện tích khi tính, chỉ định dạng hai chữ số khi trả. Từng khoản làm tròn HALF_UP tới đồng.
2. Điều kiện duyệt là `(sale − cost) × 100 < target × sale`. Không chia rồi làm tròn trước khi so sánh. Với sale bằng 30 triệu, cả cost 26.400.000 và 26.400.001 đều hiển thị 12,00%, chỉ trường hợp sau cần duyệt. Giá đề xuất làm tròn lên bội 1.000 đồng.
3. [quotes.py](../backend/quotes.py) ghi từng phiên bản với inputs, snapshot và chi tiết định mức. Khóa duy nhất (code, number) bảo vệ số thứ tự. Bản đã gửi không có API cập nhật nội dung. Chọn Sửa tạo bản nháp mới và tăng revision. Đơn ký hoặc đã phát sinh giao dịch kho không thể thay phiên bản qua API. Dữ liệu mẫu PC-002 đến 005 chỉ lưu số tóm tắt. Tên khách hàng là tùy chọn vì fixture chỉ nêu công trình.
4. [prices.py](../backend/prices.py) đưa kết quả kiểm tra tệp vào import_batches, chưa cập nhật bảng giá. Khi xác nhận, khóa lô nhập và các mã vật tư theo thứ tự, kiểm tra lại giá nền và xung đột cho toàn bộ dòng hợp lệ trước khi ghi. Một dòng trong tệp không làm mất hiệu lực các dòng ngày sau của chính tệp đó. Khóa duy nhất (sku, effective_date) vì mỗi mã có đơn vị quản lý cố định. Lấy giá có ngày lớn nhất không vượt ngày xét.
5. Tác động chỉ tính phần chưa chốt. Giá chốt 100 m² khác hàng giữ kho 100 m². Trường locked bằng null là chưa rõ, khác với 0. Thử chốt bằng query chỉ ảnh hưởng câu trả lời đó. Tổng hợp cảnh báo chỉ xét phiên bản hiện hành đã gửi, còn hiệu lực và chưa ký.
6. [approval.py](../backend/approval.py) khóa đầu báo giá và vật tư, so revision và price_id rồi xét lại lý do trên dữ liệu thật. Ghi quyết định và trạng thái trong một giao dịch. Chuyển trang là hành vi frontend. Không trừ tồn khi duyệt.
7. [stock.py](../backend/stock.py) khóa theo key và reference bằng advisory lock có thời hạn giao dịch. Gửi lại khớp nội dung trả JSON đã lưu. Khác nội dung trả 409. Với phiếu mới, khóa FOR UPDATE trên đơn trước rồi trên lô để cập nhật đúng lượng dùng cộng dồn kể cả khi xuất từ hai lô khác nhau, tính lại phần còn xuất được hoặc phần được trả của đúng đơn và lô. Lỗi làm rollback cả tồn và phiếu. Tồn thực bằng tồn đầu cộng nhập và trả rồi trừ xuất. Khả dụng trừ lượng giữ cho đơn khác. Mức thấp được xét riêng từng lô.
8. [reconcile.py](../backend/reconcile.py) yêu cầu phiếu xuất, phiếu trả tôn và quản lý xác nhận một giá mua cùng danh sách ID giao dịch. Nếu có phiếu khác sau đó, kể cả phiếu vật tư ngoài tôn, bằng chứng cũ hết hiệu lực. Người có quyền xem kho mở được phiếu phát sinh để kiểm tra trước khi xác nhận lại. Chỉ phần tôn đi vào tính chênh lệch. Báo cáo chỉ áp dụng khi không chốt giá trước, chi phí ngoài tôn giữ nguyên. Giá thực mua do người xác nhận nhập theo chứng từ, độc lập với bảng giá dự kiến. Kịch bản after đã có xác nhận mẫu.

## Vì sao hai khoản chênh luôn khớp

Gọi A là tiền tôn gốc, B là tiền tôn theo định mức ở giá thực, C là tiền tôn thực dùng. Cả ba làm tròn tới đồng. Chênh do giá bằng B − A. Chênh do lượng bằng C − B. Cộng lại đúng C − A kể cả khi có phần lẻ. Với PC-001, B − A bằng 210 × 8.000 = 1.680.000 đ. C − B bằng (225 − 5 − 210) × 88.000 = 880.000 đ. Tổng chi phí trực tiếp tăng từ 25.500.000 lên 28.060.000 đ.

## Xác thực và môi trường

[auth.py](../backend/auth.py) dùng argon2-cffi với Argon2id. Token ngẫu nhiên được đặt trong cookie HttpOnly, SameSite Strict, đường dẫn /api. PostgreSQL chỉ lưu digest SHA-256 và thời hạn tuyệt đối 8 giờ. Đăng xuất xóa phiên. Kiểm tra Origin cho POST và giới hạn CORS. Ngoài môi trường development/test, cookie yêu cầu HTTPS và seed demo bị chặn. Vai trò được kiểm tra bằng dependency của FastAPI. Ngày nghiệp vụ demo tách khỏi thời gian hết hạn phiên.

Mỗi yêu cầu dùng một Session và transaction. db.py sử dụng Depends với scope function để hoàn tất giao dịch trước khi gửi phản hồi. Tiền và lượng dùng NUMERIC trong PostgreSQL. Dữ liệu nghiệp vụ trả dạng chuỗi thập phân khi cần giữ độ chính xác. Không có tác vụ nền gửi email, dịch vụ AI hoặc kết nối xưởng thật.

### Quản trị tài khoản

[permissions.py](../backend/permissions.py) mô tả 12 quyền và bốn bộ mặc định. PostgreSQL lưu `users.permissions` dạng JSONB. SQL NULL dùng bộ mặc định, mảng cụ thể thay thế bộ mặc định. API kiểm tra quyền làm việc cho từng endpoint và loại phiếu. Chỉ admin được truy cập [accounts.py](../backend/accounts.py). [Accounts.vue](../frontend/src/Accounts.vue) lấy danh mục và quan hệ phụ thuộc từ API. Vue lọc đường dẫn, menu và từng nút thao tác.

Mỗi lần sửa lấy khóa giao dịch chung cho các thao tác quản trị, kiểm tra lại phiên của người sửa, khóa hàng đích và đối chiếu revision. Cách này ngăn hai quản trị viên khóa lẫn nhau đồng thời. Đăng nhập dùng khóa đọc trên hàng tài khoản để tránh cấp phiên dựa trên mật khẩu vừa bị đổi. Thay đổi quyền, vai trò, mật khẩu hoặc trạng thái sẽ xóa phiên hiện có trong cùng giao dịch. API kiểm tra trạng thái cho từng yêu cầu. Tab đang mở kiểm tra lại sau mỗi 30 giây khi hiển thị và khi nhận lại tiêu điểm.

Bảng `account_events` lưu người thực hiện, tài khoản đích, thời điểm thực tế, hai trạng thái và cờ đặt lại mật khẩu. Không lưu thông tin đăng nhập bí mật trong nhật ký. Không xóa tài khoản hoặc thay đổi khóa người dùng đã gắn với chứng từ. Migration [c983ac0b614f](../backend/migrations/versions/c983ac0b614f_admin.py) giữ nguyên hồ sơ hiện có. Downgrade bị chặn nếu còn admin, tài khoản bị khóa hoặc quyền tùy chỉnh vì ứng dụng cũ không kiểm tra được các trạng thái này.

## Giới hạn bản thử

Mẫu sản phẩm duy nhất là panel PU 100 mm với hai mặt tôn 0,45 mm. Tệp nguồn hỗ trợ các đơn vị đã đăng ký, không tự chuyển kg sang m². Phần đối chiếu không tính phí chung, không phân bổ lô mua nhiều mức giá. Giao diện ghi nhận xác nhận chứng từ và số tham chiếu, không lưu tệp hóa đơn. Hệ thống nhận biết trạng thái signed để bảo vệ dữ liệu, không triển khai ký điện tử. Trước sử dụng thực tế cần kiểm tra các giả định và thiết lập vận hành, sao lưu, tài khoản cá nhân, hạ tầng HTTPS.
