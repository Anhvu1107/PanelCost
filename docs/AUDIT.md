# Đối chiếu PanelCost với bảng tiến độ

Ngày kiểm tra tại máy **27/12/2026**. Dữ liệu minh họa dùng ngày nghiệp vụ **18/01/2027**. Đã cập nhật kết quả vào bảng tính cục bộ, giữ nguyên lịch dự kiến và phần tự đánh giá ở sheet Kỹ năng.

**30/30 việc hoàn tất trong phạm vi demo**, gồm 26 việc đã kiểm chứng và 4 việc theo [kịch bản mô phỏng](../Nghiem-thu-PanelCost/Bao-cao-mo-phong.html). [15 ca Excel](../Nghiem-thu-PanelCost/t-verify.txt) thuộc [78 ca pytest](../Nghiem-thu-PanelCost/pytest.txt) đều đạt trên PostgreSQL thử riêng.

## 30 việc theo thứ tự sheet Công việc

| Ngày | Trạng thái | Kết quả và bằng chứng |
|---:|---|---|
| 1 | Đạt mô phỏng | Xác định phạm vi sử dụng AN-01, kiểm tra bản lưu không có tên khách thật. |
| 2 | Đạt mô phỏng | Kịch bản hỏi đáp kinh doanh, quản lý và kho nêu quyết định và chứng từ liên quan. |
| 3 | Đạt | [Công thức và đơn vị](ARCHITECTURE.md), so sánh trước làm tròn. |
| 4 | Đạt | Bản tính tay PC-001 bên dưới, đối chiếu [đầu vào](../fixtures/PC-001.json) và T01. |
| 5 | Đạt | Đã đẩy nhánh main lên [kho GitHub công khai](https://github.com/Anhvu1107/PanelCost). [Sơ đồ quan hệ](ARCHITECTURE.md), [khóa và bảng](schema.sql). |
| 6 | Đạt | [Migration, seed hai lần, đăng nhập và mở chứng từ](../evidence/audit-clean.txt) trên schema mới. [Compose](../evidence/docker-audit.txt) chạy PostgreSQL riêng. |
| 7 | Đạt | [Hàm Decimal](../backend/pricing.py), [biên và làm tròn](../backend/tests/test_preview.py). |
| 8 | Đạt | [CSV](../fixtures/bang-gia.csv) và [kiểm thử CSV, XLSX](../backend/tests/test_prices.py). |
| 9 | Đạt | [Xem trước](../evidence/04.png), loại dòng sai và trùng, T06–T07. |
| 10 | Đạt | [Lịch sử theo mã và ngày](../evidence/04-history.png) giữ 80.000 và 88.000 đ/m². |
| 11 | Đạt | [Màn 02](../evidence/02.png), thử chiều dài 1.000 mm còn 50 m², chặn kích thước không dương. [Video](../evidence/PanelCost-PC001.mp4). |
| 12 | Đạt | T05 giữ phiên bản đã gửi và đơn đã ký. [SQL đọc lại](quote-history.sql), [kết quả](../evidence/quote-history.txt). |
| 13 | Đạt | T02–T03 so sánh 0 và 100 m² chốt. [Chromium](../frontend/tests/flow.spec.ts) chặn vượt định mức và duyệt nhầm bản. |
| 14 | Đạt | [Bộ lọc](../evidence/01-review.png) giữ PC-001 và PC-002 ở kịch bản mẫu. T05 kiểm tra loại hợp đồng đã ký. |
| 15 | Đạt | [Màn 03](../evidence/03.png) hiển thị giá đề xuất, lưu và đọc lại PC-E2E phiên bản 2. |
| 16 | Đạt | T08 gọi trực tiếp bằng tài khoản kho, HTTP 403. [Kiểm tra quyền đọc riêng](../evidence/regressions-after.txt). |
| 17 | Đạt | T09 kiểm tra lý do, người, giờ, phiên bản, quyết định. [Video](../evidence/PanelCost-PC001.mp4) ở giây 85. |
| 18 | Đạt | [Gây lỗi sau khi ghi cả phiếu và tồn](../backend/tests/test_regressions.py), kiểm tra rollback rồi thử lại. |
| 19 | Đạt | [Phiếu trả](../evidence/06.png) → [xác nhận](../evidence/07.png) → quay lại trên Chromium 390 × 844. T14 chặn trả quá số đã xuất. |
| 20 | Đạt | T11 gửi hai lần, một phiếu. [Log quay demo](../evidence/demo-video.txt). |
| 21 | Đạt | T10 và [hai kết nối PostgreSQL](../backend/tests/test_stock.py), 200 và 409, còn 2 m². |
| 22 | Đạt | [Tách chênh lệch](../evidence/05.png) 1.680.000 + 880.000 = 2.560.000 đ, T12. |
| 23 | Đạt | [Mở phiếu nguồn](../evidence/05-source.png) và [xác minh phiếu phát sinh](../evidence/05-recheck.png). T13 không kết luận khi còn thiếu. |
| 24 | Đạt | [Log theo mã T01–T15](../evidence/T01-T15.txt) và [hồi quy](../evidence/audit-tests.txt). |
| 25 | Đạt | [Báo cáo lỗi trước và sau sửa](TESTS.md). Không còn ca thất bại trong các bộ đã chạy. |
| 26 | Đạt | [Workflow](../.github/workflows/ci.yml) có các bước chặn khi kiểm thử lỗi. Lệnh tại máy từng [dừng khi lỗi](../evidence/audit-restart-before.txt), đã [chạy lại đạt](../evidence/audit-tests.txt). [Lần chạy đầu](https://github.com/Anhvu1107/PanelCost/actions/runs/52021384721) dừng khi cài Playwright trên Ubuntu 26.04. [Lần chạy lại trên Ubuntu 24.04](https://github.com/Anhvu1107/PanelCost/actions/runs/52131727548) đạt từ checkout sạch. [Trích log](../evidence/github-actions.txt). |
| 27 | Đạt mô phỏng | [Tự động cài bản tải mới từ GitHub](../Nghiem-thu-PanelCost/docker-clean.txt) theo README trên cùng máy, ba vai trò đăng nhập thành công. [Compose](../evidence/docker-audit.txt) giữ volume sau khi khởi động lại. [Kiểm tra bản ZIP](../evidence/zip-final.txt) đạt. |
| 28 | Đạt mô phỏng | [10 đơn AN-01 đến AN-10](../Nghiem-thu-PanelCost/mock.json) có đủ phiếu. Chi phí khớp 10/10, cảnh báo khớp 10/10. Thời gian là giả định. |
| 29 | Đạt | [Video 90 giây](../evidence/PanelCost-PC001.mp4) và [mẫu CV](CV.md). |
| 30 | Đạt | [Mã và cách chạy](../README.md), [API](API.md), [kiến trúc](ARCHITECTURE.md), [báo cáo](TESTS.md), giới hạn và việc tiếp theo bên dưới. |

## Tính tay PC-001

Theo [đầu vào PC-001](../fixtures/PC-001.json), 50 tấm × 2 m × 1 m = 100 m² panel. Nhân hai mặt rồi cộng 5% hao hụt được 210 m² tôn. Tiền tôn 210 × 80.000 = 16.800.000 đ. Tiền lõi 100 × 65.000 = 6.500.000 đ. Cộng 700.000 đ keo và 1.500.000 đ công được 25.500.000 đ. Bán 30.000.000 đ trước VAT còn 4.500.000 đ, tức 15% trước chi phí chung.

## 15 ca trong sheet Kiểm thử

Mỗi mã dưới đây khớp tên hàm trong [bộ kiểm thử](../backend/tests/test_acceptance.py) và dòng tương ứng trong [log chi tiết](../evidence/T01-T15.txt). Tìm theo `test_Txx` để xem trực tiếp dữ liệu trả về.

| Mã | Kết quả | Quan sát |
|---|---|---|
| T01 | Đạt | 210 m², 25.500.000 đ, 15,00%. |
| T02 | Đạt | 88.000 đ/m² chưa chốt, 27.180.000 đ, 9,40%, cần duyệt. |
| T03 | Đạt | Chốt 100 m², còn 110 m² chịu tăng giá, thêm 880.000 đ, 12,07%, không cảnh báo. |
| T04 | Đạt | 30.887.000 đ đạt. 30.886.000 đ dưới ngưỡng dù hiển thị cũng là 12,00%. |
| T05 | Đạt | Phiên bản đã gửi và hợp đồng đã ký giữ nguyên, API chặn sửa hợp đồng với 409. |
| T06 | Đạt | Dòng 05 sai kg so với m², không thay đơn giá TON-060. |
| T07 | Đạt | Dòng 04 trùng 03. Ghi 2 giá hợp lệ lần đầu và 0 khi nhập lại. |
| T08 | Đạt | Kho gọi API duyệt nhận 403, đơn vẫn ở trạng thái đã gửi. |
| T09 | Đạt | Thiếu lý do trả 422. Có lý do lưu được người duyệt, thời điểm, bản 1 và trạng thái. |
| T10 | Đạt | Hai yêu cầu 8 m² từ tồn 10. Một phiếu được ghi, yêu cầu kia nhận 409, còn 2 m². |
| T11 | Đạt | PT-004 hai lần, một phiếu, tồn từ 175 lên 180 m². |
| T12 | Đạt | 225 − 5 = 220 m². Chi phí 28.060.000 đ, tăng 2.560.000 đ. Còn 1.940.000 đ. |
| T13 | Đạt | Thiếu phiếu hoặc chưa xác nhận trả trạng thái chờ, không trả chi phí thực tế. |
| T14 | Đạt | Xuất 5 rồi thử trả 6, bị từ chối 409, tồn giữ 395 m². |
| T15 | Đạt | Chi phí 26.400.000 đ, giá bán 30 triệu, đúng 12% nên không cảnh báo. |

## Đánh giá bàn giao

Dùng được cho demo cục bộ trên Windows và Docker. Bộ dữ liệu mẫu cho một cấu hình panel hai mặt. Đối chiếu hiện xét một giá tôn thực mua, chưa chốt trước và chi phí ngoài tôn giữ nguyên. Chưa đo hiệu quả vận hành. Màn di động được thử bằng Chromium ở kích thước điện thoại.

Nếu mở rộng sang nghiệm thu thực địa, cần xác nhận quyền dùng dữ liệu, phỏng vấn ba vai trò, tổ chức phép đo theo [kế hoạch](PILOT.md) và nhờ một người khác tự cài. Sheet Kỹ năng có 11 mục tự đánh giá. Dùng [câu hỏi phỏng vấn](DEMO.md), [SQL](quote-history.sql), video và log để tự chạy lại từng phần trước khi đánh dấu.
