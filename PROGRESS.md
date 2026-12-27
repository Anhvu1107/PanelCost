# PanelCost · Tiến độ

Khởi đầu tại E:\panelcost, chỉ có tài liệu và fixture, chưa có Git. Không thay đổi bản thiết kế hoặc fixture. Dùng Python 3.12 cục bộ và PostgreSQL riêng. Chưa tìm thấy Docker.

| Mốc | Kế hoạch | Trạng thái hiện tại |
|---|---|---|
|1|Decimal, preview FastAPI, form Vue 02, 11 ca và trình duyệt|Đạt cục bộ|
|2|PostgreSQL, Alembic, seed, lịch sử và màn 01|Đạt cục bộ|
|3|CSV/XLSX, hiệu lực, tác động giá, màn 03–04|Đạt cục bộ|
|4|Phiên đăng nhập, quyền, duyệt cạnh tranh|Đạt cục bộ|
|5|Giao dịch kho, khóa, chống lặp, 09/09b và 06/07|Đạt cục bộ|
|6|Đối chiếu 05, E2E, CI, tài liệu và chạy sạch|Đạt cục bộ, Docker và [GitHub Actions](https://github.com/Anhvu1107/PanelCost/actions/runs/52131727548)|

[Đối chiếu Excel](docs/AUDIT.md) · [Video PC-001](evidence/PanelCost-PC001.mp4) · [Báo cáo cuối](docs/TESTS.md) · [Hướng dẫn chạy](README.md) · [Ảnh đối chiếu](docs/so-sanh.html). Các mục bên dưới là nhật ký từng vòng chạy.

## 1 · Đạt trên Windows trực tiếp
- python fixtures/check_preview.py → 11/11 qua API 8000 (evidence/preview-original.txt). python -m pytest -q → 19, ruff, npm run typecheck, lint, build và e2e → 1 luồng đạt (evidence/m1.txt, 02.png, 02-high.png).
- Đã sửa lỗi focus nối số cũ với số mới và kiểm tra đúng toàn bộ số tiền. 80.000 → 88.000 cho 15,00% → 9,40%, 30.887.000 đ đề xuất. So sánh tích chéo tránh sai ở sát ngưỡng. Figma Starter hết lượt, dùng PNG/XML/SVG cục bộ. Tiếp theo thêm DB và kiểm tra khởi động lại.

## 2 · Đạt với PostgreSQL 17.12
- scripts/postgres.ps1, python scripts/databases.py, alembic upgrade head, python -m backend.seed hai lần. pytest 22 đạt, scripts/browser.py 2 luồng đạt, khởi động lại API còn PC-E2E v2. Typecheck, build đạt. Đã sửa khoảng trắng Unicode, khai báo globals DOM và chạy lại lint đạt. evidence/m2.txt và 01-initial.png.
- Bài học là phân biệt trạng thái đơn có thể thay đổi với nội dung từng phiên bản và khóa duy nhất (code, number). Seed chỉ điền dòng chi tiết PC-001. Tiếp theo nhập giá và xét duyệt. Compose chưa có engine.

## 3 · Đạt
- pytest 27, Ruff, TypeScript, ESLint, Vite, scripts/browser.py 3 luồng qua. evidence/m3.txt, 01.png, 03.png, 04.png. Đã sửa lỗi BOM trong tiêu đề Excel, kiểm tra cả CSV, ngày kiểu Excel, trùng, xung đột, giá tương lai và hết hiệu lực.
- 2/5 đơn tăng 2.320.000 đ trong nhóm dưới ngưỡng. Chốt 100 m² làm PC-001 tăng 880.000 đ, còn 12,07%. Phân biệt thử chốt với chứng từ lưu trên phiên bản. Tiếp theo thêm quyền và khóa duyệt.

## 4 · Đạt
- pytest 30, lint, typecheck, build, 3 E2E, scripts/check_authenticated.py 11/11 qua tài khoản sales. evidence/m4.txt, auth-preview.txt, 03.png. Xác minh 401, 403, đăng xuất, hết hạn, thiếu lý do, hai quản lý cùng duyệt nhận 200 và 409. Duyệt chỉ ghi trạng thái và lịch sử.
- Bài học là khóa dòng và kiểm tra revision, price_id trước quyết định tránh duyệt nhầm giá khác. Tiếp theo kiểm chứng không sinh phiếu khi thêm kho.

## 5 · Đạt nghiệp vụ kho, kiểm tra đủ 5 liên kết cùng màn 05 ở mốc 6
- 35 pytest, 4 Playwright, Ruff, ESLint, vue-tsc, build đạt. Hai PID PostgreSQL khác nhau cùng xuất 8/10, một thành công, còn 2. Duyệt không thay tồn. Trả lại PT-004 hai lần giữ tồn 180, khả dụng 80, dùng 220. evidence/m5.txt, 06.png, 07.png, 09.png, 09b.png.
- Khóa lô ngăn âm kho, khóa yêu cầu chống trùng, cùng giao dịch. docker-compose.exe config --quiet qua nhưng ps không có docker_engine, xem evidence/compose.txt. Tiếp theo xác nhận chứng từ và kiểm tra đủ điều hướng.

## 6 · Đã chạy nghiệp vụ, đang kiểm tra khởi động sạch và tài liệu
- pytest 39, 6 Playwright, lint/typecheck/build đạt (evidence/m6.txt, 05.png). Đủ 5 nút Kho vật tư từ 01–05 đều sang Desktop. Mốc 5 đạt. PC-001 chênh 1.680.000 + 880.000 = 2.560.000 đ, còn 1.940.000 đ, 6,47%. Có thêm đơn PC-FLOW 5 tấm qua toàn bộ luồng.
- Chứng từ mới làm mất hiệu lực xác nhận trước. Bước tiếp theo sửa vị trí thanh bên trên trang dài, kiểm tra lỗi form, kiểm tra cài sạch, CI và hướng dẫn.

## Bàn giao cục bộ · 27/12/2026
- Đã sửa phần tài khoản và bảng định mức trên màn hẹp. Chạy lại .\scripts\verify.ps1 đạt Alembic check, Ruff, 43 pytest, vue-tsc, ESLint, Vite, 8 Playwright và 11/11 ca gốc qua cookie. Sau khi khởi động lại, API đọc được phiên bản 2 và báo cáo qua HTTP. Xem evidence/verification.txt.
- .venv\Scripts\python scripts/clean_smoke.py đạt cài mới các thư viện, migration lên schema trắng, seed hai lần, đăng nhập và đọc báo cáo qua proxy. scripts/run.ps1 và stop.ps1 đã bật, dừng và bật lại. Trạng thái bàn giao là review, before và after ở database riêng. Xem evidence/clean.txt, scenarios.txt, stop.txt.
- Đã kiểm tra 9 cặp ảnh ở docs/so-sanh.html, xem evidence/screens.txt. Đối chiếu bằng bản xuất cục bộ do Figma MCP hết hạn mức. Không xác nhận trùng từng pixel.
- Đọc docs/API.md, openapi.json, schema.sql, ARCHITECTURE.md, TESTS.md, DEMO.md. Khi có Docker Engine Linux, thử docker compose up --build --wait với project riêng, chạy scripts/check_authenticated.py rồi docker compose down. CLI đã kiểm tra cấu hình nhưng chưa có daemon. CI từ xa chưa chạy, không push hay triển khai.
- Bài học cuối là lưu ID giao dịch đã xác nhận để một phiếu phát sinh sau đó đưa đơn trở lại trạng thái chờ. Không xem chi phí thiếu phiếu là 0.

## Mở rộng quản trị nhân viên
- Đã rà soát đăng nhập, 3 vai trò cũ, các API nghiệp vụ và cấu trúc dữ liệu. Cơ sở dữ liệu hiện tại chưa có ràng buộc role ở PostgreSQL dù model cũ đã khai báo.
- Kế hoạch triển khai gồm migration bổ sung, tài khoản admin riêng, kiểm tra quyền trên API, màn quản lý nhân viên, thu hồi phiên, kiểm thử và cập nhật tài liệu. Giữ tên đăng nhập làm khóa liên kết chứng từ.

- Đã viết migration c983ac0b614f, API quản trị, nhật ký thay đổi, 12 quyền nghiệp vụ và cơ chế thu hồi phiên. Đã tách ADMIN_PASSWORD cho Windows, Compose và CI. 9/9 ca trong backend/tests/test_accounts.py đạt trên PostgreSQL riêng. Đang tích hợp Vue và kiểm tra các kịch bản.

- Đã nâng cấp ba DB review, before, after. Review giữ nguyên 5 báo giá, 5 phiên bản, 0 giao dịch, 0 duyệt và thêm duy nhất tài khoản admin. Web và API đã chạy lại với migration mới. Cả 52 pytest và 11 Playwright đã đạt ở lượt kiểm tra riêng. Đã xem ảnh desktop, hộp phân quyền và màn hẹp 390 px. Đang bổ sung kiểm tra phiên cho tab đang mở và chạy lại trọn bộ.

- Đã bổ sung kiểm tra phiên khi tab nhận tiêu điểm và mỗi 30 giây khi hiển thị. Thêm ca chỉ được đọc và hai admin khóa chéo đồng thời. Kiểm tra cuối qua scripts/verify.ps1 đạt Alembic check, Ruff, 54 pytest, vue-tsc, ESLint, Vite build, 11 Playwright và 11/11 ca HTTP. Xem [kết quả](evidence/admin-tests.txt).
- [Cài sạch](evidence/admin-clean.txt) và [đăng nhập admin tại máy](evidence/admin-local.txt) đạt. Đã cập nhật README, API, OpenAPI 22 đường dẫn, SQL, kiến trúc, demo và báo cáo. Compose CLI xác nhận cấu hình, chưa chạy container vì máy thiếu Docker Engine. Không push hoặc triển khai công khai. Admin sử dụng mật khẩu khởi tạo riêng qua scripts/copy-admin.ps1.

## Mật khẩu thử nghiệm cục bộ
- Đã đặt lại mật khẩu trên 5 tài khoản ở mỗi DB review, before và after. Mỗi bản ghi dùng Argon2id với salt riêng. Đã thu hồi các phiên cũ và giữ nguyên vai trò, quyền và trạng thái. Thiết lập mật khẩu dùng chung chỉ bật trong .env cục bộ cho môi trường development. Không thay đổi mật khẩu PostgreSQL hay quy định tạo nhân viên.
- Đã [thử đăng nhập](evidence/demo-logins.txt) qua cổng 5173 ở review và qua FastAPI với PostgreSQL ở hai kịch bản còn lại. Đạt 15/15. Các bộ kiểm thử tự sinh hai mật khẩu độc lập để kiểm tra quy định mặc định.

- Sau khi sửa cách chọn liên kết Tổng quan ở ca mở khóa, [kiểm thử lại](evidence/demo-tests.txt) đạt 55 pytest, 11 Playwright, 11/11 ca HTTP, kiểm tra migration, định dạng, lint, kiểu và build. [Cài sạch](evidence/demo-clean.txt) đạt, Compose CLI xác nhận cấu hình. Đang chạy review ở 127.0.0.1:5173.

## Rà soát theo Excel
- Đã đọc 6 sheet, 30 công việc và 15 ca T01–T15. Giữ file đầu vào, ghi đối chiếu riêng. Ưu tiên kiểm tra dữ liệu đầu vào, quyết định duyệt, truy nguồn phiếu, lịch sử giá và lọc đơn. Tiếp theo sẽ chạy hồi quy, quay luồng PC-001, soạn nội dung CV và hồ sơ thử tại xưởng.
- Docker Desktop hiện đã sẵn sàng. Đã dựng ba container cục bộ bằng docker compose -p panelcost-audit-27 up --build -d --wait và chạy được 11/11 ca qua HTTP. Khởi tạo Git cục bộ nhánh main theo việc 5, chưa tạo commit hay thêm remote.

- [15/15 ca Excel](evidence/T01-T15.txt) đạt trên schema PostgreSQL thử riêng. Đã tái hiện 4 lỗi ở [lần đầu](evidence/bugs-before.txt), sửa và chạy [22 ca liên quan](evidence/bugs-after.txt). Đã thêm bộ lọc, lịch sử giá, phiếu nguồn và kiểm tra tránh duyệt khi đang mô phỏng. Đang chạy Playwright.

- 14/14 ca Chromium đạt. Đã kiểm tra bộ lọc PC-001 và PC-002, lịch sử TON-045, truy phiếu PT-004 và PX-031, gõ 88.000 theo từng phím và chặn duyệt trong lúc thử chốt sai. API khởi động lại vẫn giữ phiên bản 2 và báo cáo. Đang thử hủy giao dịch sau khi cả tồn và phiếu được ghi vào PostgreSQL nhưng chưa commit.

- Đã cài sạch và xác minh 11/11 ca HTTP trước và sau khi dựng lại 3 dịch vụ Docker với cùng volume. Đã ghi video PC-001, kiểm tra hai lần gửi PT-004 trả HTTP 200, chỉ 1 phiếu và tồn 180 m².
- [Vòng kiểm tra khởi động lại](evidence/audit-restart-before.txt) phát hiện ca trả lõi PU làm báo cáo cũ hết hiệu lực theo đúng quy tắc. Bổ sung hiển thị phiếu phát sinh và yêu cầu quản lý kiểm tra rồi xác nhận lại. [Kiểm tra quyền](evidence/grants-before.txt) tái hiện việc người chỉ đọc đối chiếu nhận thừa thông tin kho. Đã giới hạn dữ liệu tóm tắt, đang chạy lại toàn bộ.

- [Kiểm tra lại thành công](evidence/audit-tests.txt) với 78 pytest, 15 Playwright, 11/11 HTTP. Sau khi mở PT-PU và xác nhận lại, PC-001 vẫn có báo cáo sau khi khởi động lại API. [Cài sạch](evidence/audit-clean.txt) và [Compose](evidence/docker-audit.txt) đều đạt trên mã mới nhất. Đã dừng riêng project Docker kiểm tra, giữ volume và mở lại review trực tiếp trên Windows. [Năm tài khoản](evidence/audit-local.txt) đều đăng nhập được qua cổng 5173.

- 27/12/2026. Đã chạy `.venv\Scripts\python -m pytest backend/tests/test_acceptance.py -v -s`, `.\scripts\verify.ps1`, `.venv\Scripts\python scripts/clean_smoke.py`, `docker compose -p panelcost-audit-27 up --build -d --wait`, `down`, `up` lại và kiểm tra proxy, đăng nhập, cụm dữ liệu. OpenAPI có 22 đường dẫn. Truy vấn [lịch sử phiên bản](docs/quote-history.sql) đã chạy ở chế độ chỉ đọc.
- [Bảng nghiệm thu](docs/AUDIT.md) ghi 25/30 việc đủ bằng chứng, hai việc còn thiếu kiểm chứng bên ngoài là 26 và 27. Các việc 1, 2, 28 chờ xưởng. Đã có [kế hoạch](docs/PILOT.md), [CV](docs/CV.md), [demo](docs/DEMO.md) và [báo cáo lỗi](docs/TESTS.md). Không chỉnh file Excel đầu vào, chưa push hoặc triển khai công khai.
- Điều nên tự chạy lại là T04. So sánh biên trên giá 30.886.000 và 30.887.000 đ trước khi làm tròn để giải thích vì sao cùng hiển thị 12,00% mà chỉ một giá đủ ngưỡng.

- Đã thử giải nén ZIP vào thư mục mới và dựng PostgreSQL trống. [Chẩn đoán lỗi 403 khi đổi cổng web](evidence/zip-install.txt) dẫn tới cập nhật compose.yaml. [Bản chạy lại](evidence/zip-final.txt) đạt với PANELCOST_WEB_PORT=15173, PANELCOST_API_PORT=18000, từ chối cổng 15174. Kiểm tra cấu hình mặc định vẫn là 5173 và 8000. Không đổi Web hay API của phiên đang dùng. Thư mục và dịch vụ chạy thử ZIP đã được dọn.

- Đã chạy lại `.\scripts\verify.ps1` với bản Windows sau khi kiểm tra cổng Docker. [Kết quả](evidence/audit-windows.txt) đạt 78 pytest, 15 Chromium, 11/11 HTTP, migration, định dạng, lint, kiểm tra kiểu, build và khởi động lại API. [9 cặp ảnh](evidence/audit-design.txt) đúng kích thước. Đã đối chiếu 29 tệp tham chiếu gốc, kiểm tra ZIP, liên kết và tách .env, dữ liệu PostgreSQL cục bộ, bảng tính gốc khỏi bản bàn giao. Ứng dụng review tại http://127.0.0.1:5173 và Swagger tại http://127.0.0.1:8000/docs.

## Đưa mã nguồn lên GitHub

- Đã tạo [kho riêng tư](https://github.com/Anhvu1107/PanelCost) theo yêu cầu mới và đẩy nhánh main. Đối chiếu bằng git ls-remote xác nhận commit 2e10b54. Không đưa .env, cơ sở dữ liệu cục bộ, sổ theo dõi Excel hoặc tệp ZIP lên Git. Không triển khai công khai.
- [Lần chạy GitHub Actions đầu](https://github.com/Anhvu1107/PanelCost/actions/runs/52021384721) dừng khi Playwright 1.57.0 không hỗ trợ Chromium headless shell trên Ubuntu 26.04. Chuyển sang Ubuntu 24.04 được phiên bản này hỗ trợ. Chỉ lưu ảnh từ lượt kiểm thử trình duyệt của chính lần chạy đó.

- [GitHub Actions trên a498b64](https://github.com/Anhvu1107/PanelCost/actions/runs/52131727548) đạt đủ các bước từ checkout đến Docker Compose. [Trích log](evidence/github-actions.txt) xác nhận 78 pytest, 15 ca Chromium và 11/11 ca HTTP. Việc 26 đạt, tổng 26/30. Còn việc 1, 2, 28 tại xưởng và việc 27 cần người cài độc lập.

## Đối chiếu bản demo ngày 27/12/2026

- Kho GitHub đã chuyển sang công khai. Tải mới bản `d581ebf` và cài tự động theo README với PostgreSQL trống, Docker Compose và Chromium. Đăng nhập, kiểm tra chức năng của quản trị, quản lý và kho đều đạt. Đây là kịch bản thay cho người cài độc lập ở việc 27.
- Đã chạy lại T01–T15 trên Windows với PostgreSQL riêng. Cả 15 ca đạt. Đã chạy thêm 10 đơn giả lập AN-01 đến AN-10 qua FastAPI và PostgreSQL trong schema tạm. Chi phí khớp 10/10, cảnh báo khớp 10/10 với phép tính độc lập. Schema đã được dọn sau khi thực hiện.
- Theo yêu cầu dùng dữ liệu giả lập, việc 01, 02, 27 và 28 được xét trong phạm vi mô phỏng. Phạm vi này không xác nhận quyền sử dụng hồ sơ thật, phỏng vấn, cài đặt bởi bên thứ ba hoặc đo thời gian tại xưởng.
- Đã cập nhật sổ Excel gốc lên **30/30 việc trong phạm vi demo**, bổ sung liên kết minh chứng, giữ nguyên tự đánh giá và ngày kế hoạch. Đã kiểm tra lại bằng Microsoft Excel với dữ liệu thay đổi tạm thời. Toàn bộ 446 công thức được giữ nguyên. Đã kiểm tra 56 liên kết và đối chiếu từng dòng với [dữ liệu chạy thử](Nghiem-thu-PanelCost/mock.json).
- [78/78 ca pytest đạt](Nghiem-thu-PanelCost/pytest.txt) trong 25,41 giây, bao gồm [15 ca của bảng tính](Nghiem-thu-PanelCost/t-verify.txt). [Báo cáo mô phỏng](Nghiem-thu-PanelCost/Bao-cao-mo-phong.html) có phạm vi, lịch minh họa, kết quả 10 đơn, ba tình huống kiểm tra kho và hướng dẫn chạy lại.
