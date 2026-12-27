# PanelCost

Ứng dụng quản lý báo giá, thay đổi giá mua và chi phí trực tiếp của xưởng panel. Bộ mẫu giả lập ngày 26/12/2027, theo giờ TP.HCM. Các giá trị bằng VND trước VAT. Phần còn lại sau chi phí trực tiếp chưa trừ chi phí chung.

[Kiến trúc và sơ đồ dữ liệu](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Kết quả kiểm thử](docs/TESTS.md) · [Demo phỏng vấn](docs/DEMO.md) · [Tiến độ](PROGRESS.md) · [So sánh với thiết kế](docs/so-sanh.html)

[Đối chiếu 30 đầu việc và T01–T15](docs/AUDIT.md) · [Video PC-001, 90 giây](evidence/PanelCost-PC001.mp4) · [Mẫu CV](docs/CV.md) · [Quy trình thử tại xưởng](docs/PILOT.md)

Đã hoàn tất **30/30 việc trong phạm vi demo**. Có 26 việc đã kiểm chứng và 4 việc mô phỏng. [Báo cáo 10 đơn](Nghiem-thu-PanelCost/Bao-cao-mo-phong.html) ghi chi phí, cảnh báo và chứng từ giả lập. Các số phút trong bảng tính là giả định. Để chạy lại sau khi cài dự án, dùng `.\.venv\Scripts\python.exe .\Nghiem-thu-PanelCost\run_mock.py` từ thư mục gốc với PostgreSQL đang chạy và `TEST_DATABASE_URL` trỏ đến cơ sở dữ liệu thử riêng có tên kết thúc bằng `_test`. Lệnh này ghi lại `mock.json` và dọn schema thử.

[GitHub Actions](https://github.com/Anhvu1107/PanelCost/actions/workflows/ci.yml) kiểm tra ứng dụng từ một bản mã nguồn mới trên Ubuntu 24.04 mỗi khi có push hoặc pull request. Xem [trích log](evidence/github-actions.txt) trong gói bàn giao.

## Chạy nhanh trên Windows x64

Cần PowerShell, Node.js 24 kèm npm, [uv](https://docs.astral.sh/uv/) và mạng cho lần cài đầu. Mở PowerShell trong thư mục có `compose.yaml`. Trên máy hiện tại thư mục này là `E:\panelcost`.

```powershell
Set-Location E:\panelcost
.\scripts\run.ps1 -Install -Scenario review
```

Lần sau chỉ cần `.\scripts\run.ps1`. Nếu PowerShell chặn tệp .ps1, chạy riêng tiến trình bằng `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run.ps1 -Scenario review` sau khi xem nội dung script.

- Script tạo Python 3.12 trong `.venv`, đồng bộ thư viện đã khóa, cài frontend và PostgreSQL 17.12 cục bộ dưới `.local`. PostgreSQL chỉ nghe 127.0.0.1 cổng 55432. Không cần Docker, không đăng ký dịch vụ Windows.
- Khi chưa có .env, script tự sinh mật khẩu ngẫu nhiên. Với cách chạy này hãy để script sinh file. `.env.example` mô tả biến cho cấu hình thủ công. Giữ .env để lần sau còn đăng nhập được vào cụm đã tạo.
- Sau migration và seed, mở [web](http://127.0.0.1:5173/bao-gia), [phiếu Mobile](http://127.0.0.1:5173/m/kho), [Swagger](http://127.0.0.1:8000/docs) hoặc [health](http://127.0.0.1:8000/health). Đợi cả API và Vite sẵn sàng.
- Bấm Ctrl+C tại cửa sổ đang chạy để dừng API và web. Cũng có thể dùng cửa sổ PowerShell thứ hai.

```powershell
.\scripts\stop.ps1
# Hoặc dừng thêm PostgreSQL của dự án
.\scripts\stop.ps1 -Database
```

### Đăng nhập và đổi vai trò

Lệnh `python -m backend.seed` do script tự chạy tạo các tài khoản dưới đây cho môi trường demo. Mật khẩu ban đầu của `admin` là `ADMIN_PASSWORD` trong .env. Bốn tài khoản mẫu còn lại dùng `DEMO_PASSWORD`. Xem tại máy với `notepad .env`. Không gửi file này đi hoặc dán vào log. Chạy lại seed giữ nguyên mật khẩu các tài khoản đã có. Bấm biểu tượng đăng xuất cạnh tên để đổi người dùng. Dùng cửa sổ riêng tư nếu cần hai phiên cùng lúc.

| Tài khoản | Quyền mặc định |
|---|---|
| admin | Quản lý tài khoản và có đủ 12 quyền nghiệp vụ. Chỉ vai trò Quản trị viên được cấp quyền cho nhân viên. |
| sales | Xem, lập, tạo phiên bản và đánh dấu đã gửi, thử giá, xem trước tệp và đọc kho, đối chiếu |
| manager, manager2 | Quyền văn phòng, xác nhận bảng giá, duyệt giữ giá, xác nhận chứng từ đối chiếu |
| warehouse | Xem kho và lập phiếu nhập, xuất, trả. Không xem, duyệt báo giá hoặc xác nhận giá mua |

**Chế độ thử cục bộ.** Trên máy đang thử, cả năm tài khoản trên dùng cùng mật khẩu trong `DEMO_PASSWORD`. Cấu hình này chỉ áp dụng khi `APP_ENV=development`, `ALLOW_SHARED_DEMO_PASSWORD=1` và hai biến mật khẩu demo và admin trùng nhau. Mặc định máy cài mới dùng hai mật khẩu riêng. Seed chỉ tạo tài khoản còn thiếu. Đổi biến môi trường không đặt lại mật khẩu đã lưu. Khi kết thúc thử nghiệm, đổi mật khẩu các tài khoản trong màn Nhân viên và tắt tùy chọn dùng chung.

### Quản trị nhân viên

Mở [Nhân viên](http://127.0.0.1:5173/quan-tri/nhan-vien) và đăng nhập bằng `admin`. Nếu đang dùng tài khoản khác, hãy đăng xuất hoặc mở cửa sổ riêng tư. Trong PowerShell tại thư mục dự án, chạy `.\scripts\copy-admin.ps1` để sao chép mật khẩu admin ban đầu rồi dán vào ô mật khẩu. Sau khi đổi mật khẩu trong ứng dụng, dùng mật khẩu mới. Script chỉ đọc mật khẩu khởi tạo.

1. Chọn **Tạo tài khoản**, nhập họ tên, tên đăng nhập và mật khẩu riêng từ 12 ký tự. Tên đăng nhập dài 3–64 ký tự, bắt đầu bằng chữ thường không dấu hoặc số, có thể thêm dấu chấm, gạch dưới và gạch ngang. Tên này liên kết với chứng từ nên được giữ cố định.
2. Chọn một vai trò để lấy bộ quyền mặc định. Đánh dấu hoặc bỏ dấu trong bốn nhóm Báo giá, Bảng giá vật tư, Kho vật tư và Đối chiếu chi phí. Ví dụ chọn Thủ kho rồi bỏ Xuất kho và Trả kho để nhân viên chỉ được xem và nhập kho. **Khôi phục theo vai trò** đưa lựa chọn về mặc định. Thay đổi chỉ có hiệu lực sau khi lưu.
3. Chọn **Chỉnh sửa** để sửa họ tên, đổi vai trò, đặt lại mật khẩu hoặc cập nhật quyền. Để trống mật khẩu nếu muốn giữ nguyên. Khi nâng lên Quản trị viên, phải đặt mật khẩu mới. Tài khoản admin vẫn quản lý được nhân viên kể cả khi bỏ hết quyền nghiệp vụ. Nhân viên không có quyền nào sẽ chỉ thấy thông báo và nút đăng xuất.
4. Chọn **Khóa** hoặc **Mở khóa** và xác nhận. Khóa, đổi quyền, đổi vai trò hoặc đổi mật khẩu sẽ thu hồi các phiên của tài khoản đó. Mở khóa cần đăng nhập lại. Admin không thể tự khóa hoặc tự hạ vai trò. Tải lại danh sách nếu có người khác vừa sửa cùng tài khoản.

Mỗi kịch bản demo có danh sách tài khoản và quyền độc lập. Chạy lại chương trình không ghi đè các thay đổi. Bản cập nhật tự thêm `ADMIN_PASSWORD` vào .env cũ nếu chưa có dòng này. Xem [danh sách nhân viên](evidence/admin.png), [cấu hình quyền](evidence/admin-permissions.png) và [giao diện màn hẹp](evidence/admin-small.png).

### Ba thời điểm độc lập

Dừng web/API trước khi đổi kịch bản. Mỗi lựa chọn có một database riêng, dùng lại khi khởi động lại. Chạy `-PrepareOnly` nếu chỉ muốn tạo DB và nạp mẫu.

| Lệnh | Database | Thao tác đầu tiên |
|---|---|---|
| `.\scripts\run.ps1 -Scenario review` | panelcost | Đăng nhập manager, chọn Bảng giá vật tư, mở fixtures/bang-gia.csv và áp dụng 2 dòng hợp lệ |
| `.\scripts\run.ps1 -Scenario before` | panelcost_before | Đơn đã duyệt, 4 phiếu, lô T-012 còn 175 m². Mở /m/kho với warehouse và xác nhận PT-004 |
| `.\scripts\run.ps1 -Scenario after` | panelcost_after | Có 5 phiếu và xác nhận mua mẫu, mở [đối chiếu](http://127.0.0.1:5173/don-hang/PC-001/doi-chieu) với manager |

Trạng thái trước trả sau khi tự ghi PT-004 sẽ có 5 phiếu. Quản lý cần nhập mã chứng từ và đơn giá thực mua ở màn 05. Seed không xóa giao dịch để quay ngược thời gian. Muốn tạo bộ khác, đặt biến DATABASE_URL trỏ đến tên DB cục bộ mới bắt đầu bằng panelcost, dùng cùng máy chủ. Không xóa volume hoặc thư mục .local/data.

## Thử luồng nghiệp vụ

1. Chọn Báo giá. Nhấp ngay số tiền trong cột Đơn giá để sửa. Nhập giá tôn 88000, bấm Tính báo giá. Chi phí tăng từ 25.500.000 lên 27.180.000 đ. Biên từ 15,00% xuống 9,40%. Giá đề xuất 30.887.000 đ.
2. Lưu và xem tác động, đặt mã mới như PC-006. Bỏ trống lượng chốt khi chưa xác minh. Ghi 0 nếu đã xác minh chưa chốt. Lượng dương cần mã chứng từ. Chọn Đánh dấu đã gửi để ghi nhận trạng thái, không phát email. Sửa báo giá tạo bản kế tiếp. Chọn số phiên bản để mở lại.
3. Nạp CSV UTF-8 hoặc XLSX một trang có tiêu đề đúng như tệp mẫu. Giá nguyên dương, ngày YYYY-MM-DD. Nếu có hai giá cùng mã và ngày, sửa tệp trước khi xác nhận. Nhập lại cùng giá không tạo phiên bản trùng. Khi giá cũ đổi giữa hai bước, chọn lại tệp để xem trước. Mở **Lịch sử giá**, chọn TON-045 để kiểm tra giá từng ngày.
4. Ở Tổng quan, chọn **Chỉ xem đơn cần duyệt**, mở PC-001. Thử chốt giá 100 m² để xem thay đổi, bấm Giá thực để trở lại. Giữ giá dưới ngưỡng cần lý do. Sau duyệt, màn kho chỉ mang theo mã đơn.
5. Với warehouse, vào /kho/ton-kho để ghi phiếu theo lô. Trên điện thoại dùng /m/kho. Luồng điện thoại không có nút chuyển vai trò ở màn xác nhận.
6. Với manager, vào Đối chiếu chi phí. Chỉ xác nhận khi đã kiểm tra phiếu xuất, phiếu trả, giá mua chung và các khoản ngoài tôn. Dữ liệu thiếu hoặc mới thay đổi sẽ báo chờ đối chiếu. Người có quyền xem kho có thể nhấp vào số phiếu để xem chi tiết. Khi có phiếu phát sinh, kiểm tra cả phiếu mới trước khi xác nhận lại.

## Kiểm thử tại máy

Dùng PowerShell thứ hai khi API 8000 đang chạy. Cần cổng 8001, 5174 cho Chromium. Database panelcost_test được tạo riêng bởi script. Cả pytest và Playwright đều tạo schema tạm với tên ngẫu nhiên.

```powershell
$env:PYTHONUTF8 = '1'
Push-Location frontend
npx playwright install chromium --only-shell
Pop-Location
.\scripts\verify.ps1
.venv\Scripts\python scripts/clean_smoke.py
```

Chạy đúng 15 ca trong bảng tính bằng `.venv\Scripts\python -m pytest backend/tests/test_acceptance.py -v -s`. Đối chiếu mã T01–T15 với [log từng ca](evidence/T01-T15.txt).

Chạy riêng bằng `.venv\Scripts\python -m pytest -q`, `.venv\Scripts\python scripts/browser.py` hoặc `.venv\Scripts\python scripts/check_authenticated.py`. Sau khi bật đăng nhập, script gốc gọi trực tiếp bị 401. Trình chạy có xác thực mở phiên sales và dùng nguyên bộ so sánh gốc. Cài sạch dùng thư mục tạm, cổng 8012 và 5176, cluster PostgreSQL đang chạy và schema thử riêng.

## Docker Compose

Cần Docker Engine chạy Linux containers và Compose. [Đã chạy ba dịch vụ](evidence/docker-audit.txt) trên Docker Engine 29.10.2 và Compose v5.8.1 với volume riêng trên Windows. Dùng .env đã sinh hoặc tạo .env tối thiểu như dưới đây nếu chỉ chạy Docker. Dừng web và API chạy trực tiếp trước để giải phóng cổng. Với .env Docker cũ, bổ sung ADMIN_PASSWORD ngẫu nhiên tối thiểu 12 ký tự và khác DEMO_PASSWORD.

```powershell
if (!(Test-Path .env)) {
  @("POSTGRES_PASSWORD=$([Guid]::NewGuid().ToString('N'))","DEMO_PASSWORD=$([Guid]::NewGuid().ToString('N'))","ADMIN_PASSWORD=$([Guid]::NewGuid().ToString('N'))") | Set-Content .env -Encoding ascii
}
$env:SCENARIO = 'review'
docker compose -p panelcost-review config --quiet
docker compose -p panelcost-review up --build -d --wait --wait-timeout 180
docker compose -p panelcost-review ps
Invoke-RestMethod http://127.0.0.1:5173/api/v1/auth/session
```

Mở [ứng dụng](http://127.0.0.1:5173). Dùng mật khẩu từ tệp .env như hướng dẫn đăng nhập ở trên. Khi dùng xong chạy `docker compose -p panelcost-review down` để dừng ba dịch vụ.

Đổi cả SCENARIO và tên project (-p panelcost-before hoặc -p panelcost-after) để tách volume. Compose tự tạo DB trong mạng nội bộ, kiểm tra health, chạy Alembic rồi seed. Lệnh down giữ volume. Cách chạy này dành cho demo cục bộ.

Nếu cần dùng Docker cùng lúc với bản Windows, chọn hai cổng khác đang trống trong PowerShell. Compose tự cấu hình hai địa chỉ web cục bộ theo cổng đã chọn. Các script kiểm thử trực tiếp ở trên vẫn dùng cổng 8000.

```powershell
$env:PANELCOST_WEB_PORT = '15173'
$env:PANELCOST_API_PORT = '18000'
docker compose -p panelcost-alt up --build -d --wait --wait-timeout 180
```

Mở [web cổng 15173](http://127.0.0.1:15173) và [API cổng 18000](http://127.0.0.1:18000/docs). Dùng cửa sổ riêng tư để tránh dùng chung cookie theo hostname giữa hai bản. Khi xong, chạy `docker compose -p panelcost-alt down` và đóng cửa sổ PowerShell này.

## Khi gặp lỗi

- Nếu cổng đang bận, dừng đúng phiên PanelCost đang chạy. Dùng `Get-NetTCPConnection -State Listen -LocalPort 8000,5173,55432` để kiểm tra. PostgreSQL ghi log tại .local/pg.log.
- Nếu proxy báo mất kết nối, mở /health, kiểm tra .env và chạy lại migration bằng `.venv\Scripts\alembic upgrade head` với đúng DATABASE_URL. Dùng cùng một hostname suốt phiên trình duyệt.
- Khi thấy 409, tải lại dữ liệu và kiểm tra mã phiếu, phiên bản hoặc số còn có thể xuất. Không đổi khóa để thử lại một giao dịch chưa rõ kết quả.
- Nếu cookie hết hạn, đăng nhập lại. Nếu màn 05 chờ, kiểm tra chứng từ và chế độ chốt giá. PC-002 đến PC-005 chỉ có số tóm tắt nên không có bảng định mức hoặc chi phí thực tế.

Bản này phục vụ học và phỏng vấn. Không có số đo hiệu quả thực tế tại xưởng. Không đưa mật khẩu demo hoặc chế độ phát triển lên máy chủ công khai.
