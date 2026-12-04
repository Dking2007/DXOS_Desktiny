# ADR-0003: Động cơ quy trình tự viết, xuất BPMN 2.0

Trạng thái: đang áp dụng · Ghi lại: 04/12/2026

## Bối cảnh

Đề yêu cầu một Workflow Engine trong lõi. Hai lựa chọn chính là:

- Dùng Flowable hoặc Camunda/Operaton: chạy BPMN 2.0 đầy đủ, nhưng là một máy chủ Java riêng, có CSDL, người dùng và quyền riêng.
- Viết động cơ nhỏ nằm trong Core.

## Quyết định

`dx-flowkit` (`packages/flowkit`) là động cơ đồ thị JSON với 5 loại nút: `start`, `map`, `if`, `human_task`, `end`.
Điều kiện là dữ liệu (đường dẫn, toán tử, giá trị), không phải mã. Core kiểm đồ thị hợp lệ và cho chạy thử trước khi
phát hành. Màn vẽ quy trình xuất được sơ đồ BPMN 2.0 để xem và trao đổi.

## Lý do

- Quy trình dùng chung PostgreSQL, quyền và nhật ký băm của Core. Không có hệ quyền thứ hai phải đồng bộ.
- Không thêm máy chủ Java. Stack nhẹ hơn, và có ít thành phần phải vá CVE hơn.
- Người không chuyên vẽ được trên canvas. Đồ thị hỏng bị chặn trước khi phát hành, không phải lúc đang chạy.
- Gói `dx-flowkit` không phụ thuộc thư viện ngoài, có 67 test riêng.

## Cái giá phải trả

- Chưa nhập và không chạy tệp BPMN. Tệp xuất ra mang `isExecutable="false"`.
- Bộ nút còn ít: chưa có nhánh song song, sự kiện hẹn giờ trong đồ thị hay quy trình con.
- Liên thông với hệ thống chạy BPMN chỉ dừng ở mức sơ đồ.

## Bằng chứng

- `pytest packages/flowkit/tests`: 67 đạt (rà soát 04/12/2026).
- Kịch bản nghiệm thu 14 bước (`tests/acceptance/nghiem-thu.mjs`): trình, trả lại, trình lại, duyệt hai cấp.
- Nút "Xuất BPMN 2.0" trên màn vẽ quy trình (0.8.4).

## Khi nào xem lại

Khi khách hàng cần chạy quy trình BPMN có sẵn, hoặc cần nhánh song song nhiều người. Lúc đó cân nhắc nhập BPMN vào
flowkit, hoặc gắn Operaton như một dịch vụ riêng sau API của Core.
