# Báo cáo kiểm thử PanelCost

## Lần kiểm tra theo Excel ngày 27/12/2026

[Toàn bộ lệnh verify.ps1](../evidence/audit-tests.txt) đã đạt **78 kiểm thử pytest, 15 ca Chromium và 11/11 ca qua HTTP**. Kiểm tra migration, Ruff, vue-tsc, ESLint, Vite build và đọc lại dữ liệu sau khi khởi động lại API đều đạt. [15 ca T01–T15](../evidence/T01-T15.txt) là một phần của 78 kiểm thử Python. Các ca Chromium kiểm tra thao tác qua trình duyệt. Bộ HTTP chạy lại các phép so sánh gốc trên dịch vụ đang hoạt động. Không cộng các nhóm thành tổng ca độc lập.

| Lỗi hoặc rủi ro | Bằng chứng và kết quả chạy lại |
|---|---|
| Mã đơn toàn khoảng trắng từng làm API kho lỗi 500. Số 1 được hiểu như đã xác nhận chứng từ. | [Tái hiện trước sửa](../evidence/bugs-before.txt). API trả 422 cho cả hai, không ghi phiếu hoặc xác nhận sai. |
| Ngày tuần ISO, giá có dấu gạch dưới, giá nền đổi sau khi kiểm tra tệp | [22 ca sau sửa](../evidence/bugs-after.txt). Chặn định dạng sai, trả 409 cho bản xem trước đã cũ, vẫn cho áp dụng nhiều ngày hợp lệ trong cùng tệp. |
| Nhập số tiền từng phím, thử chốt vượt mức và truy nguồn | Chromium gõ 88.000, thử chốt 81 m² cho PC-002, kiểm tra nút duyệt ẩn tới khi trở về giá thực. Kiểm tra [lọc đơn](../evidence/01-review.png), [lịch sử](../evidence/04-history.png), [phiếu trả](../evidence/05-source.png) và phiếu xuất. |
| Hủy phiếu khi ghi dở | [Ca rollback](../backend/tests/test_regressions.py) gây lỗi sau khi PostgreSQL đã nhận cả hai thay đổi trước commit. Tồn và phiếu cùng được hoàn tác, gửi lại thành công. |
| Màn trả tôn có thể nhận nhầm phiếu trả lõi PU cùng đơn vị m² | Ghi phiếu trả PU, kiểm tra từ chối hiển thị như tôn trên màn 07 và đường quay lại. [Lần đầu](../evidence/audit-restart-before.txt) thất bại sau khi khởi động lại vì ca mới làm mất hiệu lực xác nhận cũ. Đã bổ sung kiểm tra trạng thái chờ, [mở phiếu phát sinh](../evidence/05-recheck.png) và xác nhận lại. Sau khi khởi động lại, chi phí 28.060.000 đ được giữ nguyên. |
| Người chỉ đọc báo cáo nhận được thông tin chi tiết kho | [Ca lỗi](../evidence/grants-before.txt) phát hiện dữ liệu thừa ở API đối chiếu. Đã giới hạn trường theo quyền, xác minh API chi tiết từ chối với 403. [8 ca hồi quy sau sửa](../evidence/regressions-after.txt). |

[Cài mới](../evidence/audit-clean.txt) đạt trên thư mục tạm với môi trường Python, node_modules và schema mới. [Docker Compose](../evidence/docker-audit.txt) đạt hai vòng 11/11 trước và sau down/up. Cùng định danh cụm, 5 báo giá, 5 người dùng và revision c983ac0b614f. [Bản Windows](../evidence/audit-local.txt) đạt 5/5 đăng nhập riêng qua Vite và 11/11 ca HTTP. [Video](../evidence/demo-video.txt) ghi hai yêu cầu PT-004, một bản ghi, tồn 180 m², 2.250 khung hình.

### Cài từ tệp ZIP

Đã giải nén gói bàn giao vào thư mục mới, tạo .env mới với hai mật khẩu riêng, khởi động PostgreSQL trống trên vùng lưu tạm, API và Vite bằng Docker Compose. Dùng cổng khác vì dịch vụ Windows vẫn chạy. [Lần đầu](../evidence/zip-port-before.txt) không mở được màn quản trị. [Lần chẩn đoán](../evidence/zip-install.txt) xác nhận HTTP 403 do cổng nguồn chưa có trong danh sách cho phép. Đặt địa chỉ chính xác trong cấu hình tạm đã khắc phục được.

Sau khi sửa compose.yaml để tự lấy nguồn từ `PANELCOST_WEB_PORT`, [lần thử cuối](../evidence/zip-final.txt) chạy bằng hai biến cổng, không cần khai báo thủ công nguồn web. Chromium đăng nhập admin, manager và warehouse qua 15173, mở quản trị, báo giá, nhập CSV, lọc, xem giá đề xuất PC-001 và mở kho. API 18000 khỏe, yêu cầu từ cổng 15174 ngoài danh sách vẫn nhận 403. Chỉ cấu hình lưu trữ DB thử dùng tệp ghi đè để tách các dữ liệu có sẵn. Đây là lần xác minh tự động trên cùng máy.

[Lần chạy cuối trên Windows](../evidence/audit-windows.txt) dùng bản đang chạy trực tiếp. Đạt 78 pytest, 15 Playwright và 11/11 HTTP sau thay đổi cấu hình cổng. Đã kiểm tra lại cấu hình mặc định 5173 và 8000.

## Phạm vi đã chạy

Windows x64, CPython 3.12.14, PostgreSQL 17.12, Node 24.18.0, Vue 3, Playwright 1.57.0 với Chromium headless. Dữ liệu giả lập ngày 18/01/2027. FastAPI thật, tệp thật, PostgreSQL thật, không thay API bằng phản hồi mẫu. Các bộ chạy độc lập dùng schema tạm trong panelcost_test.

[Kết quả hồi quy sau khi thêm quản trị viên](../evidence/admin-tests.txt) gồm **54 pytest, 11 luồng Playwright và 11/11 ca hợp đồng qua HTTP**. Đã đạt Alembic check, Ruff, vue-tsc, ESLint và Vite build. Bộ 11 ca cũng có trong pytest nên không cộng các nhóm thành số tình huống duy nhất. Các hàng dưới đây ghi số lũy kế tại thời điểm từng vòng chạy.

| Mốc | Pytest | Playwright | Kết quả thực tế |
|---|---:|---:|---|
| [1 · Giá](../evidence/m1.txt) | 19 | 1 | Đạt. [Bộ gốc](../evidence/preview-original.txt) 11/11 trên 8000. Có kích thước lẻ, dưới vốn, bằng ngưỡng, sát ngưỡng và HALF_UP. |
| [2 · Phiên bản](../evidence/m2.txt) | 22 | 2 | Đạt sau sửa lint. Hai lần seed giữ 5 đơn, 4 dòng PC-001. Bản đã gửi giữ giá. Khi khởi động lại còn phiên bản 2. |
| [3 · Giá mua](../evidence/m3.txt) | 27 | 3 | Đạt CSV và XLSX. Hai hợp lệ, một trùng, một sai đơn vị. Nhập lại không tăng số bản. Cảnh báo PC-001 và PC-002, tổng 2.320.000 đ. |
| [4 · Quyền](../evidence/m4.txt) | 30 | 3 | Đạt 401, 403, hết hạn, đăng xuất, lý do bắt buộc, hai quản lý đồng thời nhận 200 và 409. [Preview đã đăng nhập](../evidence/auth-preview.txt) đạt 11/11. |
| [5 · Kho](../evidence/m5.txt) | 35 | 4 | Đạt giao dịch và luồng hai thiết bị. Đủ 5 liên kết kho từ Desktop được xác minh ở vòng 6. |
| [6 · Đối chiếu](../evidence/m6.txt) | 39 | 6 | Đạt nghiệp vụ. Đã bổ sung kiểm thử và chạy lại thành [43 và 8](../evidence/verification.txt). Đã kiểm tra container ở vòng Excel. Xem phần GitHub Actions bên dưới. |

## Mật khẩu demo cục bộ

Đã kiểm tra [15 lần đăng nhập](../evidence/demo-logins.txt) ở ba DB demo của máy Windows, gồm cả admin. Kịch bản review dùng proxy HTTP trên cổng 5173, hai kịch bản kho dùng FastAPI TestClient kết nối PostgreSQL tương ứng. Chế độ mật khẩu chung phải được bật rõ ràng trong môi trường development. Các schema tự động vẫn dùng hai mật khẩu ngẫu nhiên để kiểm tra chính sách thông thường.

Lần đầu chạy lại, kiểm thử mở khóa khớp cả liên kết “Tổng quan” lẫn “Về tổng quan”. Đã sửa để so khớp chính xác tên menu và kiểm tra thêm trường phiên bản báo giá sau khi đăng nhập lại. Xem [nhật ký chạy lại](../evidence/demo-tests.txt) và [kiểm tra cài mới](../evidence/demo-clean.txt).

## Các phép kiểm quan trọng

- Trong [test_stock.py](../backend/tests/test_stock.py), hai Session đồng thời có hai pg_backend_pid khác nhau và đồng bộ bằng Barrier. Lô 10 m² có hai yêu cầu xuất 8 m², một ghi được, một 409, còn 2 và một phiếu. Gửi trùng PT-004 trả đúng JSON ban đầu. Đổi nội dung với cùng khóa hoặc dùng lại mã phiếu khác khóa đều 409. Tồn 175 → 180, khả dụng 80, thực dùng 220 m². Duyệt không tạo giao dịch.
- Trong [test_reconcile.py](../backend/tests/test_reconcile.py), tổng bằng 1.680.000 + 880.000 = 2.560.000 đ, khớp 28.060.000 − 25.500.000 đ. Còn 1.940.000 đ tương ứng 6,47%. Thiếu chứng từ, phiên bản tóm tắt và trường hợp có chốt trước không trả số thực tế. Phiếu mới yêu cầu xác nhận lại.
- Trong [flow.spec.ts](../frontend/tests/flow.spec.ts), đơn PC-FLOW tạo trên form có 5 tấm. Chạy qua kinh doanh → quản lý → thủ kho Desktop → trả trên Mobile → xác nhận chứng từ. Chi phí 4.530.000 → 4.786.000 đ. API khởi động lại vẫn đọc được PC-E2E bản 2 và báo cáo PC-001 qua HTTP đã xác thực.
- Kiểm thử giao diện bắt lỗi JavaScript và console. Ca lỗi chủ động yêu cầu đúng HTTP 422 và ERR_INTERNET_DISCONNECTED trước khi nối lại mạng. Ca phản hồi muộn giữ yêu cầu thật rồi chuyển tiếp đến API, kiểm tra không ghi đè biểu mẫu vừa đổi. Đã sửa lỗi chọn ô nối số cũ, BOM ở tiêu đề Excel, dữ liệu 0 bị hiểu nhầm là rỗng, tên tài khoản bị cắt trên trang dài và bảng giá khi màn hẹp.
- Ruff, vue-tsc, ESLint, vite build, alembic check đều đạt. [Cài sạch](../evidence/clean.txt) dùng venv, node_modules và schema mới trên cùng cụm PostgreSQL. Đã thử [hai kịch bản kho](../evidence/scenarios.txt) và [lệnh dừng](../evidence/stop.txt). Có cảnh báo npm về ESLint 9 đã ngừng hỗ trợ và chính sách install script của esbuild. Build thực tế thành công.

## Quản trị nhân viên

- [11 ca backend mới](../backend/tests/test_accounts.py) kiểm tra danh mục, 401/403, quyền riêng thay thế quyền mặc định, cấm tự khóa hoặc hạ quyền, thu hồi phiên, đổi mật khẩu và nhật ký không chứa bí mật. Đã thử hai phiên sửa cùng revision, một yêu cầu đạt và một yêu cầu nhận 409. Hai admin khóa chéo đồng thời nhận 200 và 401, còn một tài khoản dùng được.
- [3 luồng trình duyệt mới](../frontend/tests/users.spec.ts) thao tác với API thật. Admin tạo nhân viên chỉ được xem và nhập kho, thay đổi cấu hình, kiểm tra mật khẩu, khóa và mở lại. Tab nhân viên trở về đăng nhập khi nhận lại tiêu điểm. Quản lý không thể truy cập màn quản trị qua URL hoặc gọi trực tiếp API quản trị. Màn hẹp kiểm tra biểu mẫu và trạng thái chưa được cấp quyền.
- Ảnh [danh sách](../evidence/admin.png), [chỉnh quyền](../evidence/admin-permissions.png) và [màn hẹp](../evidence/admin-small.png) chụp bằng Chromium trên schema tạm. Tài khoản mới trong ảnh chỉ tồn tại trong lần chạy thử. Màn Nhân viên mới sử dụng kiểu chữ, màu và bố cục của ứng dụng. Gói thiết kế không có mẫu riêng cho màn này.
- [Cài sạch](../evidence/admin-clean.txt) đã tạo môi trường Python mới, cài npm, migration, seed hai lần, đăng nhập manager và admin qua Vite, đọc báo cáo và danh mục nhân viên. [Kiểm tra tại máy](../evidence/admin-local.txt) xác nhận đăng nhập admin trên cổng 5173, API trả 401 sau đăng xuất và cả ba DB ở c983ac0b614f. Cấu hình Compose mới hợp lệ.

## So sánh thiết kế

Mở [trang so sánh có thanh kéo](so-sanh.html) sau khi giải nén đầy đủ thư mục. Figma MCP Starter báo hết lượt truy cập. Đã dùng PNG, SVG, XML, tokens và screens.json trong gói tham chiếu. Đối chiếu trực quan và [kiểm tra kích thước](../evidence/screens.txt), không tuyên bố khớp tuyệt đối từng pixel. Không sửa file thiết kế. [Kiểm tra trang so sánh](../evidence/audit-design.txt) xác nhận cả chín cặp ảnh tải được và có cùng kích thước với từng bản tham chiếu. Đã thử thanh kéo ở 0%, 50% và 100%.

| Giao diện | Ảnh trình duyệt | Nội dung kiểm tra |
|---|---|---|
| Desktop 1440 × 980 | [01](../evidence/01.png) · [02](../evidence/02.png) · [đổi giá](../evidence/02-high.png) · [03](../evidence/03.png) · [04](../evidence/04.png) · [05](../evidence/05.png) | Thanh bên, số tiền, dòng lỗi, cảnh báo, lý do và hai thanh chi phí. Có thêm thao tác cần thiết cho nhập thật, chọn phiên bản, thử chốt và đăng xuất. |
| Kho Desktop | [09](../evidence/09.png) · [09b](../evidence/09b.png) | Tồn theo lô, cảnh báo lõi PU, nhật ký, tab và liên kết đối chiếu. Giờ ghi do thao tác thật nên có thể khác giờ minh họa. |
| Mobile 390 × 844 | [06](../evidence/06.png) · [07](../evidence/07.png) | 06 → 07 → 06, không có điều hướng Desktop. [Form báo giá màn hẹp](../evidence/02-small.png) có chiều dài toàn trang. |

Màn 08 chỉ là thư viện tham khảo. Chênh lệch nội dung có chủ ý gồm mã báo giá mới chưa được cấp, số phiên bản, tên tệp do người dùng chọn, nhãn tài khoản theo phiên và các thông báo liên quan chứng từ.

## GitHub Actions

[Chạy lần đầu](https://github.com/Anhvu1107/PanelCost/actions/runs/52021384721) trên nhánh main đã dừng ở bước cài đặt. Playwright 1.57.0 không có Chromium headless shell cho Ubuntu 26.04. Các bước kiểm thử phía sau chưa chạy ở lần này. Đã ghim Ubuntu 24.04 và tách ảnh đã lưu trong kho khỏi ảnh do mỗi lần chạy mới tạo ra. [Lịch sử chạy trên GitHub](https://github.com/Anhvu1107/PanelCost/actions/workflows/ci.yml).

[Lần chạy thành công trên commit a498b64](https://github.com/Anhvu1107/PanelCost/actions/runs/52131727548) dùng Ubuntu 24.04. Kết quả gồm 78 kiểm thử pytest, 15 luồng Chromium, đọc lại dữ liệu qua HTTP sau khi khởi động lại API và 11/11 ca HTTP sau khi dựng Docker Compose. Kiểm tra migration, Ruff, ESLint, vue-tsc và Vite build đều đạt. Xem [trích log từ GitHub](../evidence/github-actions.txt). Workflow chạy khi push hoặc mở pull request, dừng các bước kiểm thử tiếp theo khi một bước thất bại. Chưa đặt quy tắc bắt buộc CI trước khi hợp nhất vào main.

## Phần chưa xác minh

Docker đã chạy tại máy. Chưa có xác nhận từ người thứ hai cài đặt theo README trên máy khác. [Workflow GitHub Actions](../.github/workflows/ci.yml) đã cấu hình kiểm tra PostgreSQL, Vue, Playwright và Compose. Kho GitHub ở chế độ riêng tư. Chưa triển khai công khai. Chưa thử trên chứng từ xưởng hoặc máy điện thoại vật lý.

Để lặp lại, dùng lệnh trong [README](../README.md). Chạy `.\scripts\verify.ps1` khi web và API đã hoạt động. Mỗi lần chạy browser.py tạo dữ liệu thử riêng và cập nhật ảnh. Không dùng phiên demo đang làm việc để chạy kịch bản ghi phiếu.
