# ADR-0001: Core headless tách khỏi Workspace

Trạng thái: đang áp dụng · Ghi lại: 04/12/2026

## Bối cảnh

Đề thi yêu cầu Tầng 1 là lõi chạy ngầm, chỉ cung cấp API, không có giao diện. Ứng dụng ở Tầng 2 và Tầng 3 dùng lõi đó.
Cách dễ nhất là viết một ứng dụng nghiệp vụ duy nhất rồi gọi phần chạy nền là "lõi". Làm vậy thì ứng dụng thứ hai
không có gì để dùng lại.

## Quyết định

- `core-api` và `core-worker` chỉ phục vụ `/core/v1/`: schema và bản ghi có phiên bản, tệp, quy trình, nhật ký, phả hệ.
  Profile `core` không phục vụ trang nào (`/` và `/console/` trả 404).
- Workspace là một client như mọi client khác. Nó có CSDL riêng (`dx_workspace`), tài khoản CSDL riêng và chỉ gọi Core
  bằng token OIDC.
- Core không biết đến "hồ sơ", "phòng ban" hay "phê duyệt". Các khái niệm này thuộc về Workspace.

## Lý do

- Một ứng dụng khác dùng được Core mà không cần Workspace. `examples/core-client` là ví dụ: ứng dụng quản lý thiết bị.
- Thay giao diện hay nghiệp vụ không làm lõi phải dựng lại.

## Cái giá phải trả

- Nhiều lời gọi mạng hơn, và hai CSDL phải sao lưu, khôi phục cùng nhau.
- Phải viết contract OpenAPI và giữ nó khớp với mã.

## Bằng chứng

- `tests/test_boundaries.py`: Workspace không import mã Core; Core không phụ thuộc nghiệp vụ Workspace.
- `scripts/check_core_vocabulary.py`: chặn từ ngữ nghiệp vụ lọt vào mã Core.
- CI job "Core chạy một mình, dựng từ gói nguồn phát hành", chạy kèm `examples/core-client`.
- Contract: [`contracts/core.openapi.json`](../../contracts/core.openapi.json) (OpenAPI 3.1.0).

## Khi nào xem lại

Khi có client thứ hai dùng Core trong thực tế và cần API mà Core chưa có.
