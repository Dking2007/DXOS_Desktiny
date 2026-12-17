# Changelog

Định dạng theo [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Mỗi bản ghi ngày đăng GitHub Release (giờ Việt
Nam), commit hoặc PR thật; bản lớn có trang chi tiết trong [`docs/changes/`](docs/changes/). So sánh theo đợt:
[0.1.0 → 0.2.0](docs/V2_CHANGES.md), [0.2.0 → 0.3.0](docs/V3_CHANGES.md).

## Quy ước đánh số

Theo [SemVer](https://semver.org/lang/vi/), xét trên hợp đồng API (`contracts/*.openapi.json`) và cơ sở dữ liệu:

| Thay đổi | Tăng | Ví dụ |
|---|---|---|
| Sửa lỗi, tài liệu, giao diện không đổi API | PATCH `x.y.Z` | 0.4.0 → 0.4.1 |
| Tính năng hoặc thao tác API mới, migration chỉ thêm | MINOR `x.Y.0` | 0.4.0 → 0.5.0 |
| Bỏ hoặc đổi API, migration xóa dữ liệu, đổi định dạng gói/plugin | MAJOR `X.0.0`; khi còn ở dãy 0.x thì MINOR | 0.2.0 → 0.3.0 |

Từ `1.0.0` API và định dạng gói được giữ ổn định trong suốt dãy 1.x (cam kết ở [CONTRIBUTING](CONTRIBUTING.md#cam-kết-tương-thích-từ-100)). `scripts/check_version.py` chặn số
lệch giữa các tệp, API vỡ mà chưa tăng MAJOR (chạy ở mỗi PR) và mức tăng thấp hơn thay đổi API (chạy khi phát hành). Gói tách riêng (`dx-flowkit`,
`desktiny-plugin`, `dx-piivn`) có số riêng, cũng theo bảng trên.

### Đánh lại số ngày 28/11/2026

Các tag trước đây đặt số theo tên đợt (V1, V2, V3) và có một lỗi gõ (`3.0.0` thay cho `0.3.0`). Đã đánh lại theo thay
đổi thật, đối chiếu hợp đồng API và migration giữa từng cặp tag; tag cũ được thay bằng tag mới trên cùng mã:

| Tag cũ | Tag mới | Thay đổi so với bản trước |
|---|---|---|
| `v0.1.0` | `v0.1.0` | đường cơ sở |
| `v0.2.0` | `v0.1.1` | giấy phép, tài liệu, CI; API không đổi |
| `v0.2.1` | `v0.1.2` | sửa lỗi `reuse lint` |
| `v0.2.2` | `v0.2.0` | +17 thao tác API, 2 migration chỉ thêm |
| `v3.0.0` | `v0.3.0` | +115 / −15 thao tác API, xóa cột `cases.assignee_id` (phá tương thích) |
| `v3.1.0` | `v0.4.0` | plugin đóng gói `.zip`, 1 migration chỉ thêm; API không đổi |

## [Unreleased]

### Removed
- Link bản chạy trực tuyến desktiny.cloud khỏi README, README_EN, `docs/demo.md`, `docs/tu-ra-soat/KICH_BAN.md`;
  bỏ workflow `ban-truc-tuyen.yml` (so phiên bản của trang đó với bản phát hành). Ghi chép lịch sử giữ nguyên.

## [1.2.1] - 2026-12-09

**PATCH**: chỉ tài liệu và test; API và CSDL không đổi, không có migration. Nâng từ 1.2.0: thay mã rồi `up --build -d`.
Cặp nộp bài vẫn là Core v1.0.1 + Expansion Pack v1.3.3.

### Added
- `COPYRIGHT.md`: thông báo bản quyền và bảng mọi thành phần dùng trực tiếp, xếp theo ba tầng kiến trúc, bốn nguyên lý,
  AI, mã tự viết, công cụ dựng và chuỗi cung ứng CI; mỗi dòng ghi phiên bản, giấy phép, chạy ở đâu và để làm gì.
  `tests/test_copyright.py` đối chiếu phiên bản với compose, Dockerfile, tệp khóa và tệp khai báo của từng gói.

## [1.2.0] - 2026-12-09

**MINOR**: thao tác API mới `POST /ai/processes/form-draft` và `POST /ai/processes/draft`, `GET /automations/catalog`
trả thêm trường `inputs`; không có migration. Nâng từ 1.1.x: thay mã rồi `up --build -d`.
Cặp nộp bài vẫn là Core v1.0.1 + Expansion Pack v1.3.3.

### Added
- **AI dựng quy trình từ mô tả** ([#175](https://github.com/Dking2007/DXOS_Desktiny/issues/175)), tính năng AI thứ 20,
  mặc định tắt: trong trình vẽ *Quy trình nghiệp vụ*, nút *Dựng bằng AI* (hoặc thẻ *Mô tả bằng lời* khi tạo luồng) nhận
  mô tả bằng lời. Đã chọn biểu mẫu thì AI dựng các bước trên đúng trường của biểu mẫu; chưa có thì AI đề xuất biểu mẫu
  để người dùng sửa và tạo trước; canvas đã có bước thì mô tả là lời dặn sửa ("thêm bước hành chính sau kế toán").
  Máy chủ chỉ giữ 10 loại bước, người, đơn vị, trường và nhánh có thật, bỏ phần còn lại và liệt kê ở *Cần bạn xác
  nhận*; kết quả chỉ nạp lên canvas, chưa lưu, Ctrl+Z để quay lại, phát hành vẫn qua chạy thử như mọi quy trình.
- **Tìm quy trình nghiệp vụ** ([#173](https://github.com/Dking2007/DXOS_Desktiny/issues/173)): trang *Quy trình nghiệp vụ*
  có ô tìm không phân biệt dấu, khớp tên, mô tả, biểu mẫu, sự kiện kích hoạt và tên từng bước (gõ "giám đốc duyệt" ra mọi
  quy trình có bước đó), cùng bộ lọc Tất cả / Quy trình hồ sơ / Luồng tự động và số luồng khớp. Từ khóa giữ trên địa chỉ
  (`?q=`, `?kind=`).

### Changed
- **Chạy thử Quy trình nghiệp vụ không cần gõ JSON** ([#171](https://github.com/Dking2007/DXOS_Desktiny/issues/171)):
  ngăn *Chạy thử với dữ liệu mẫu* hỏi câu trả lời biểu mẫu bằng đúng loại ô (số, ngày, lựa chọn, ô tích) và thông tin
  chung của hồ sơ; mỗi bước có nhiều nhánh hiện dãy nút để chọn nhánh sẽ đi (Duyệt/Trả lại/Từ chối, Đồng ý, Thành công/
  Lỗi, câu trả lời của bước Hỏi AI…), bấm tên bước thì sơ đồ nhảy tới bước đó, bước lần chạy không đi tới được làm mờ.
  JSON vẫn xem và sửa được qua *Xem dạng JSON*. Khi chạy thử, bước Chờ đến khi, Gọi API lấy dữ liệu và Plugin đi theo
  nhánh đã chọn (trước đây luôn là Đến lúc/Thành công); bước Hỏi AI có câu trả lời chọn sẵn thì không gọi AI.
  `GET /automations/catalog` trả thêm `inputs` (khóa, nhãn, loại, lựa chọn, bắt buộc) cho từng biểu mẫu.

## [1.1.0] - 2026-12-08

**MINOR**: thao tác API mới `PUT /plugins/{id}/access`; không có migration. Nâng từ 1.0.x: thay mã rồi `up --build -d`.
Cặp nộp bài vẫn là Core v1.0.1 + Expansion Pack v1.3.3.

### Added
- **Phân quyền người dùng plugin** ([#166](https://github.com/Dking2007/DXOS_Desktiny/issues/166)): ở **Quản trị › Plugin**,
  nút *Người dùng* chọn vai trò và phòng ban được dùng từng plugin (để trống là mọi người). Người ngoài phạm vi không thấy
  khung, trang, widget, công cụ trợ lý của plugin và không lấy được token phiên; khung đang mở bị chặn ngay. Bước quy trình
  và sự kiện vẫn chạy. Giữ nguyên khi nâng cấp plugin; đổi phạm vi ghi nhật ký `plugin.access_changed`.

### Changed
- Sơ đồ kiến trúc trong README vẽ đủ ba tầng: khung riêng cho Tầng 3 (gói giao diện, plugin `.zip`, máy chủ plugin), bảng tầng
  thêm dòng Tầng 3, banner ghi nhãn Tầng 1/2/3; hình ghi Nginx 1.30, Keycloak 26.8 khớp compose
  ([#163](https://github.com/Dking2007/DXOS_Desktiny/pull/163)).

### Fixed
- **Lùi bản không còn dừng ở bước migrate** (#168). Bản mới hơn đã nâng CSDL rồi lùi về bản cũ thì `core-migrate`,
  `workspace-migrate` (và `desktiny-migrate` của bản cài từ tệp phát hành) gặp revision mã không biết và dừng lỗi
  *Can't locate revision*, kéo theo các dịch vụ chờ migrate. Nay lệnh `upgrade` ghi "CSDL đang ở revision …, mới hơn bản
  mã này" rồi kết thúc thành công, không đổi gì; các lệnh alembic khác (downgrade, stamp…) vẫn báo lỗi như cũ. Đúng như
  `docs/operations.md` hứa: migration chỉ thêm nên bản cũ chạy được trên CSDL đã nâng.

## [1.0.2] - 2026-12-08

**PATCH**: giao diện Hồ sơ và Kho tài liệu, sửa lỗi *Trao đổi*; không đổi API, không có migration. Nâng từ 1.0.1: thay mã rồi
`up --build -d`. Cặp nộp bài vẫn là Core v1.0.1 + Expansion Pack v1.3.3.

### Added
- **Kho tài liệu** tải nhiều tệp một lần: chọn hoặc kéo thả nhiều tệp, bỏ bớt từng tệp trước khi tải, thấy đang tải tệp thứ mấy; tệp nào
  lỗi thì những tệp đã tải vẫn giữ, danh sách chỉ còn các tệp chưa tải để thử lại. Trước đây mỗi lần một tệp, kéo thả nhiều tệp bị bỏ bớt.
- Nút **Sửa** cạnh tệp Word, Excel, PowerPoint trong thẻ *Tài liệu* của hồ sơ nháp hoặc bị trả lại: người lập mở ONLYOFFICE ngay từ hồ sơ, nút
  *Về hồ sơ* đưa trở lại; bản sửa được chốt khi trình. Người duyệt
  có nút **Xem** mở tệp Word, Excel, PowerPoint ở chế độ chỉ xem (trước chỉ tải về được).

### Changed
- Trang **Hồ sơ**: các tab trạng thái và nút *Tạo hồ sơ* nằm trên một hàng; tab không đủ chỗ thì cuộn ngang, có nút ‹ › ở hai đầu và cuộn được bằng bánh xe chuột, thay vì một tab
  rớt xuống dòng hai và nút xuống dòng ba.
- README mục Demo: ghi rõ bản trực tuyến dùng Google Gemini vì máy chủ thuê không có GPU (giới hạn phần cứng của bản demo); phần mềm vẫn
  hỗ trợ Ollama, vLLM, cổng tương thích OpenAI, Claude, OpenAI, DeepSeek. Mục Giới hạn ghi đã chạy Gemini thật trên bản trực tuyến.
- Vue 3.5.46 → 3.5.47 (bản vá, [#160](https://github.com/Dking2007/DXOS_Desktiny/pull/160)); các action của CI lên bản mới
  ([#161](https://github.com/Dking2007/DXOS_Desktiny/pull/161)), không vào bản chạy.

### Fixed
- Hộp *Chọn từ kho tài liệu* (đính tệp vào hồ sơ, công việc) chỉ liệt kê tệp ở thư mục gốc của mình, không mở được thư mục: nay có hai mục
  *Của tôi* / *Được chia sẻ*, mở thư mục con, đường dẫn để quay lại; tìm theo tên vẫn tìm ở mọi thư mục.
- Bấm *Trao đổi* trên một hồ sơ báo "Không thể hoàn tất thao tác" (500): mã tạo cuộc trò chuyện của hồ sơ còn đọc `assignee_id`, cột đã bỏ từ 0.3.0.
  Người tham gia là người lập và những người duyệt hồ sơ; có test.

## [1.0.1] - 2026-12-05

**PATCH**: sửa giao diện và lỗi chạy trên Windows; không đổi API, không có migration. Nâng từ 1.0.0: thay mã rồi `up --build -d`.

### Changed
- Công việc mặc định xem dạng giấy, Hồ sơ mặc định xem dạng tập hồ sơ. Ai đã tự chọn kiểu xem thì giữ nguyên lựa chọn.
- Kiểm tra truy cập (`tests/acceptance/tiep-can.mjs`) quét cả dạng giấy và dạng tập hồ sơ, không chỉ kiểu xem mặc định.
- `minimatch` 11.0.9 → 11.0.10: công cụ lúc phát triển, không vào bản chạy.

### Fixed
- Hồ sơ: mở cả một ngăn *Theo dõi* không còn bị nhớ thành lựa chọn dạng bảng; đóng ngăn thì về lại kiểu xem đang chọn.
- Chữ đủ tương phản (WCAG AA) ở hai kiểu xem này: nhãn trạng thái trên tờ giấy của việc đã xong, mã hồ sơ trên gáy tập hồ sơ
  ở chế độ tối. Lỗi có trong 1.0.0; lượt kiểm trước chỉ quét kiểu xem mặc định nên không thấy.
- Kho lưu trữ `local` trả khóa có `\` trên Windows (khóa object phải dùng `/` như S3), nên kiểm nhật ký đếm thừa `latest.json`
  là một manifest neo. `keys()` nay cũng kiểm tiền tố nằm trong thư mục gốc như `get`/`put`.
- `scripts/fix_launchers.py` (`make install`) không nhận ra lệnh cần sửa khi chạy trên Windows.
- Bước CI kiểm tương thích API đỏ khi chạy trên tag (`git fetch` không ghi đè tag có sẵn) ([#147](https://github.com/Dking2007/DXOS_Desktiny/pull/147)).
  Chỉ ảnh hưởng CI của tag `v1.0.0`, không ảnh hưởng tệp phát hành.
- Bộ test Python chạy đạt trên Windows (trước: 4 test lỗi do đường dẫn và quyền tệp kiểu POSIX).

## [1.0.0] - 2026-12-05

**MAJOR**: bản đầu tiên cam kết API ổn định. Mã chạy **giống 0.8.6**, chỉ đổi số phiên bản: không bỏ hay đổi thao tác API, không có migration. Nâng từ
0.8.x: thay mã rồi `up --build -d`.

### Added
- Cam kết tương thích cho dãy 1.x: `/core/v1`, `/workspace/v1`, API plugin, `desktiny-pack/1`, `desktiny-plugin/1` và `/2`
  ([CONTRIBUTING](CONTRIBUTING.md#cam-kết-tương-thích-từ-100)).
- CI so ba hợp đồng OpenAPI với bản phát hành mới nhất ở mỗi lần đẩy và PR, báo đỏ khi bỏ thao tác, bỏ thuộc tính hoặc thêm trường bắt buộc
  mà chưa tăng MAJOR (`scripts/check_version.py --compat`).

### Changed
- `ROADMAP.md`: điều kiện gắn 1.0.0 thu về phạm vi ổn định API. Các mục vận hành và xác nhận từ bên ngoài chưa xong chuyển sang dãy 1.x, vẫn để trống.

## [0.8.6] - 2026-12-05

**PATCH**: rà soát giao diện (chế độ tối, nhiều dữ liệu, trình dựng gói, chuyển trang plugin). Không có migration, không
thêm hay bỏ đường dẫn API; `GET /cases` nhận thêm một tham số lọc tùy chọn. Nâng từ 0.8.x: thay mã rồi `up --build -d`.

### Fixed
- Chế độ tối: chữ trắng trên nền màu chính (chip *Xếp theo*, nút chính, huy hiệu đếm, bước tiến trình, nút gửi của trợ lý…)
  còn khoảng 2,5:1 vì màu nền đổi sang sáng. Thêm token `--on-teal`, `--on-navy`, `--on-red` (sáng: trắng, tối: `#0b1220`),
  thay ở 19 quy tắc; plugin nhận `on-teal` trong context và SDK của Expansion Pack dùng nó cho nút.
- Chuyển giữa các trang plugin không còn tải lại khung: tối đa 5 trang plugin đã mở được giữ (ẩn), quay lại thấy đúng
  như lúc rời. Khung hiện skeleton tới khi đã nhận theme rồi mới hiện dần, hết chớp trắng ở chế độ tối; đổi sáng/tối
  hoặc màu gói khi đang mở thì plugin đổi theo ngay. Khung đang ẩn không được điều hướng hay hỏi xác nhận.

### Added
- `GET /cases?bucket=late|mine|moving|draft|ended`: lọc theo kệ *Theo dõi*, cùng luật với giao diện.
- Danh sách hồ sơ dạng thư mục: mỗi kệ *Theo dõi* lấy 8 hồ sơ và tổng thật từ máy chủ (trước chỉ đếm trong trang đang
  xem), có nút *Xem cả N hồ sơ trong bảng*. Thêm hàng số liệu theo kệ, thanh tỉ lệ, *Thu gọn/Mở tất cả*; kệ *Đã kết thúc*
  gập sẵn lần đầu; các cách gom khác hiện 8 thư mục mỗi kệ, bấm để hiện thêm.
- Trình dựng gói: Menu và Trang chủ sắp bằng kéo thả (chuột, cảm ứng, hoặc ↑/↓ trên tay nắm, có thông báo cho trình đọc
  màn hình), mỗi dòng có icon và tông màu của phân hệ; nút *Thứ tự mặc định*; bản xem trước vẽ các khối trang chủ theo
  thứ tự. Định dạng gói không đổi.

### Changed
- Chế độ *Tương phản cao* thêm viền cho chip và nút nhẹ. Kiểm tra truy cập (`tests/acceptance/tiep-can.mjs`) đo thêm mười
  trang ở chế độ tối.
- `docs/adr/`: sáu bản ghi quyết định kiến trúc (Core headless, gói cài đặt, động cơ quy trình, cổng Nginx, RustFS, hồ dữ liệu
  Parquet và DuckDB), mỗi bản có cái giá phải trả và bằng chứng chạy được.
- README: mục *Chuẩn mở* (OpenAPI 3.1.0, OIDC, JSON Schema 2020-12, BPMN 2.0, S3, Parquet, OpenLineage, WCAG 2.1, SBOM…) và RAM đo
  thật theo từng profile trên `v0.8.4`. Không đổi mã.
- Cặp nộp bài là Core 0.8.6 + Expansion Pack 1.3.1; thêm biên bản nghiệm thu v0.8.5 + v1.3.0 trên tệp phát hành.

## [0.8.5] - 2026-12-04

**PATCH**: sửa lỗi do 0.8.4 gây ra. Không đổi API, không có migration; nâng từ 0.8.x: thay mã rồi `up --build -d`.

### Fixed
- Trang của plugin **đóng gói** (ví dụ *Tính hạn giải quyết*, *Đọc giấy tờ*) trống hoặc mất giao diện trên 0.8.4: khung plugin chạy ở nguồn riêng nên trình duyệt
  không gửi phiên, và cổng từ chối tệp trang của plugin. Cổng nay cho qua `/workspace/v1/plugin-files/` như trước 0.8.4; đường này chỉ trả tệp trang của plugin đang
  bật, không có dữ liệu nghiệp vụ. Plugin kết nối không bị ảnh hưởng.

### Changed
- Test của cổng duyệt cả những đường không nằm trong OpenAPI; nghiệm thu mở trang của plugin đóng gói và kiểm nó tải đủ tệp, không chỉ kiểm trạng thái “đang bật”.

## [0.8.4] - 2026-12-04

**PATCH**: cổng kiểm token, Keycloak chạy chế độ production, xuất sơ đồ BPMN 2.0. Không đổi đường dẫn hay schema API, không có migration; nâng từ 0.8.3: thay mã rồi
`up --build -d`; lệnh này tạo lại cả cổng và Keycloak.

### Added
- Màn vẽ quy trình có nút "Xuất BPMN 2.0": tải sơ đồ đang vẽ thành tệp `.bpmn` có cả hình, mở được bằng công cụ đọc BPMN. Nhánh chưa nối và hạn xử lý được vẽ rõ thành
  điểm kết thúc và sự kiện hẹn giờ. Chỉ để xem và trao đổi (`isExecutable="false"`): người xử lý, biểu mẫu và điều kiện không chuyển thành lệnh chạy; chưa nhập BPMN.

### Changed
- Keycloak chạy `start` thay `start-dev`. Dữ liệu cũ dùng tiếp được, đổi qua lại hai chế độ không mất gì; lần khởi động đầu lâu hơn. HTTP và tài khoản demo của bản dùng thử giữ nguyên.

### Security
- Cổng Nginx hỏi dịch vụ trước khi chuyển một lời gọi API (`auth_request` tới `/internal/gate`): token sai, phiên hết hạn hoặc không có thì bị từ chối ngay ở cổng, kể cả
  khi đang gửi tệp lớn; không hỏi được thì từ chối (502). API vẫn kiểm lại đầy đủ như trước (token, CSRF, quyền), thân lỗi 401 không đổi. Đường không dùng phiên đăng nhập
  liệt kê trong `infra/gateway/nginx.conf`, có test giữ khớp với mã. Đo trên một máy: thêm khoảng 3 ms mỗi lời gọi.
- Image dịch vụ trong `compose.yaml` ghim theo digest; Trivy và `pip-audit` chặn CI (#132).

### Added
- `scripts/thu_nang_cap.sh`: nâng từ bản phát hành mới nhất lên mã đang có rồi lùi lại, đối chiếu nội dung 13 bảng; CI chạy ở mỗi lần đẩy mã (#132).
- `tests/acceptance/vuot-rao.mjs` thêm ba kịch bản cho cổng, thành 18.

## [0.8.3] - 2026-12-04

**PATCH**: một lỗi giao diện và image đã vá. Không đổi đường dẫn hay schema API, không có migration; nâng từ 0.8.2: thay mã, dựng lại image và khởi động lại.

### Fixed
- Hộp thoại *Tạo hồ sơ* mở khi danh sách quy trình chưa về: mục vừa chọn biến mất và không tạo được bản nháp. Hộp thoại nay chờ đủ cả biểu mẫu lẫn quy trình.
- `npm run test:e2e` chạy được cả khi đã cài gói giao diện (gói đổi chữ trên nút đăng nhập và menu).

### Security
- Image Nginx `1.28.3` → `1.30.8` (cổng và web), Alpine `3.21.3` → `3.21.10` ([#129](https://github.com/Dking2007/DXOS_Desktiny/issues/129)). Theo mô tả các CVE, cấu hình mặc định không
  rơi vào điều kiện khai thác của Nginx; ai tự bật TLS hay HTTP/2 trên Nginx này nên nâng ngay.

### Changed
- CI chặn thư viện Python có giấy phép chưa duyệt và chạy phép thử đổi gói (#127) cùng E2E ở mỗi lần đẩy mã. Bảng công nghệ ở README khớp lockfile, có test giữ khớp.

## [0.8.2] - 2026-12-03

**PATCH**: một lỗi hiển thị. Không đổi đường dẫn hay schema API, không có migration; nâng từ 0.8.1 chỉ cần thay mã và khởi động lại.

### Fixed
- Hồ sơ bị trả lại rồi trình lại có thể hiện bước duyệt lần 2 trước bước trả lại lần 1 trên *Tiến trình xử lý*: các bước nay xếp theo lần trình.

### Added
- `scripts/thu_doi_goi.sh`: gỡ gói đang dùng, cài gói khác, chạy trọn một hồ sơ của gói mới và kiểm không container nào bị dựng lại. Bản rút gọn 10 phút
  của kịch bản trình diễn ([docs/demo.md](docs/demo.md)).

## [0.8.1] - 2026-12-03

**PATCH**: sửa lỗi tìm ra khi dùng thử trọn vòng trên bản phát hành 0.8.0 và khi dựng lại trên máy sạch. Không đổi đường dẫn
hay schema API, không có migration; nâng từ 0.8.0 chỉ cần thay mã và khởi động lại. Ai đọc tự động hai thứ sau cần chỉnh lại: tệp
CSV của `/workspace/v1/reports` đổi tên cột, nhãn trạng thái và giờ; `GET /core/v1/audit-logs` và `/core/v1/workflow-runs` trả mục mới nhất
trước.

### Changed
- README, ROADMAP, SELF_REVIEW: bỏ các lỗi đã sửa khỏi mục lỗi còn mở (#50, #51, #52, #56, hồ sơ kẹt khi quy trình không có
  bước Kết thúc); nói đúng cách nhóm xem và merge PR; BUILD.md đủ lệnh cài Python 3.13 trên Ubuntu 24.04; thêm câu hỏi hội
  đồng ở `docs/doi-chieu-de-thi.md`. Mọi tệp HTML và SVG có header SPDX trong tệp.
- `docs/demo.md`: sửa theo lượt diễn thử (cấu hình plugin cùng máy, tên menu, thời gian thật của từng lệnh).

### Fixed
- Gỡ gói giao diện (hoặc nâng gói làm đổi biểu mẫu) mà biểu mẫu cũ đã có hồ sơ: biểu mẫu vẫn hiện ở mục “chưa có quy trình”, tạo
  hồ sơ theo nó thì **bỏ qua các bước duyệt của quy trình**. Nay biểu mẫu đó chuyển sang lưu trữ: hồ sơ cũ vẫn đọc được, không
  tạo được hồ sơ mới. Áp dụng cả khi gói nâng cấp cài ở dạng nháp rồi quản trị viên phát hành sau. Biểu mẫu đã bị bỏ lại từ trước
  0.8.1 được lưu trữ khi phát hành lại quy trình của gói đó.
- Hồ sơ bị trả lại: người lập thấy ngay ai trả và lý do. Trang hồ sơ cập nhật trong vài giây sau thao tác (trước: khoảng 10 giây);
  chuông báo làm mới mỗi 20 giây (trước: 60).
- Tạo hồ sơ: tải tệp lên ngay trong hộp thoại và chọn tệp ở mọi thư mục (trước chỉ thấy tệp ở thư mục gốc); rời trang khi đang
  nhập dở thì được hỏi lại. Danh sách hồ sơ có thẻ *Từ chối*.
- Ô tìm ở Hồ sơ và Công việc lọc ngay khi gõ, không cần Enter.
- Tệp CSV công việc, hồ sơ: tiêu đề cột, trạng thái bằng tiếng Việt, giờ Việt Nam (trước là mã nội bộ và giờ UTC).
- Console: nhật ký và lượt chạy quy trình xếp mới nhất trước (trước theo thứ tự ngẫu nhiên của mã).
- Ngày trong hồ sơ hiện theo định dạng người dùng chọn; lời chào trang chủ không bị cắt chữ đầu.
- `scripts/seed_demo.py` chờ dịch vụ sẵn sàng thay vì dừng ở lỗi 502 khi chạy ngay sau `docker compose up`.
- Thanh bên khi thu gọn chỉ còn logo; trước đây tên sản phẩm lộ ra và bị cắt cạnh logo. Thanh cuộn của thanh bên dùng loại
  mảnh để không lấn vào biểu tượng.
- Trang đăng nhập: tiêu đề không còn bị mờ trên iPhone (WebKit trên iOS không vẽ lại chữ `background-clip: text` sau hiệu
  ứng có `filter: blur`); tiêu đề hiện lên không dùng blur, trên iOS bỏ bóng đổ.
- `make install`: các lệnh trong `$PREFIX/bin` (`uvicorn`, `alembic`…) trỏ về `.venv` của thư mục mã nguồn, xóa mã nguồn là
  hỏng; nay trỏ về Python gốc (`scripts/fix_launchers.py`). Bản cài kèm `LICENSE`, `NOTICE`, `THIRD_PARTY.md` và giấy phép
  OFL của phông chữ web ở `share/doc/desktiny/`.
- `make dist` chạy trong thư mục giải nén báo rõ là cần bản clone Git.
- `scripts/chay_that.sh` chạy được với mọi bản Expansion Pack (trước ghi cứng số phiên bản của một plugin, lỗi với Pack 1.1.3) và chạy trọn từ gói
  nguồn đã giải nén (trước dừng ở bước tự phục hồi vì thư mục không có `.git`).
- Sửa bản nháp, hồ sơ bị trả lại: tải tệp lên, chọn tệp ở mọi thư mục và bỏ từng tệp như lúc tạo (trước chỉ thấy tệp ở thư mục
  gốc, không bỏ được tệp nằm trong thư mục).
- Hộp thoại có ô tải tệp không còn đòi đóng khi bấm Hủy ở cửa sổ chọn tệp. Tệp đang tải của một hồ sơ đã bỏ không còn rơi vào
  hồ sơ tạo sau đó. Một tệp tải lỗi không làm dừng các tệp còn lại.
- Chọn tệp từ kho qua nhiều lần tìm: giữ đủ các tệp đã chọn.
- Lý do trả lại trên trang hồ sơ là của lần trình gần nhất.
- Danh sách công việc không nháy trắng khi đang gõ ô tìm.
- `make install` từ thư mục có dấu cách trong đường dẫn: các lệnh trong `$PREFIX/bin` cũng được sửa.

### Security
- Kiểm nhật ký (`GET /core/v1/audit-logs/verify`) so với **mọi** đầu chuỗi đã chép ra hồ dữ liệu, đọc phiên bản gốc của từng
  manifest. Trước đây chỉ so với lần xuất gần nhất (mỗi giờ một lần), nên sửa nhật ký rồi tính lại cả chuỗi sẽ không còn bị phát
  hiện sau lần xuất kế tiếp.
- Tệp CSV: ô bắt đầu bằng `=`, `+`, `-`, `@` được thêm dấu nháy để Excel không chạy thành công thức.
- `cross-spawn` 7.0.6 → 7.1.2 (GHSA-ghv9-86vm-4v8m): công cụ lúc dựng giao diện, không vào bản chạy.

## [0.8.0] - 2026-11-30

**MINOR**: thêm 2 thao tác API (`PUT`, `DELETE /core/v1/ot/devices/{device}/key`) và hai trường tùy chọn `signed`, `sig`
cho `POST /core/v1/ot/readings` (`readings` thành tùy chọn khi có `signed`); không bỏ thao tác nào; không có migration
mới. Gồm các PR đã merge sau 0.7.0: #91–#93, #105–#114. Trước khi nâng cấp, đọc [docs/operations.md](docs/operations.md)
mục "Nâng cấp và lùi bản": thiết bị IT/OT cần đăng ký khóa, bucket `dx-lake` chuyển sang ghi một lần, container chạy
chỉ đọc.

### Added
- `make demo-bench` (`dx_core.bench`): cùng truy vấn phân tích trên bảng tạm PostgreSQL và trên Parquet đọc bằng DuckDB,
  dữ liệu tổng hợp 1 triệu dòng (`--rows`), trung vị 3 lần, kiểm hai bên cùng kết quả. Lượt 30/11/2026: đếm theo hành
  động và tháng 1.360 ms so với 37 ms, Parquet 10,4 MB so với 76,6 MB. CI chạy lệnh này trong `chay_that.sh` và
  `chay_chi_core.sh`.
- `.env.example` có các biến mới của 0.8.0 (`PACK_TRUSTED_KEYS`, `PACK_REVOKED`, `PACK_REQUIRE_SIGNATURE`,
  `OT_REQUIRE_SIGNATURE`, `LAKE_LOCK_MODE`, `LAKE_LOCK_DAYS`, `LAKE_EXPORT_SECONDS`) kèm giải thích;
  `tests/test_cau_hinh.py` giữ cho mọi biến trong `compose.yaml` luôn có trong `.env.example`.
- `make doctor` kiểm `PACK_TRUSTED_KEYS` (JSON, khóa 32 byte), bắt buộc ký mà chưa có khóa tin cậy, `LAKE_LOCK_MODE`,
  và nhắc khi hồ dữ liệu sẽ khóa COMPLIANCE.
- `scripts/chay_that.sh`: dựng stack, chạy `make demo-*`, luồng hồ sơ qua trình duyệt, ba ca ClamAV và tự phục hồi;
  CI chạy script này ở mỗi lần đẩy mã (job `stack`), kèm Trivy quét image.
- `reconcile.py --require-signed`: chỉ triển khai tag hoặc commit có chữ ký hợp lệ (commit merge PR do GitHub ký);
  `infra/systemd/desktiny-reconcile.{service,timer}` chạy mỗi phút.
- Bản phát hành kèm `SHA256SUMS.sigstore.json`: chữ ký Sigstore (cosign, keyless) của `SHA256SUMS`.
- `tests/test_tai_lieu.py`: liên kết trong README và `docs/` trỏ tới tệp có thật, lệnh `make` được nhắc tới đều tồn tại.
- IT/OT ký tại thiết bị: mỗi số đo mang chữ ký Ed25519 của thiết bị; `PUT`/`DELETE /core/v1/ot/devices/{device}/key`
  đăng ký, xoay, thu hồi khóa công khai (lưu như bản ghi Core có phiên bản); `POST /core/v1/ot/readings` nhận thêm
  `signed` + `sig`. Số đo thiếu, sai hay mượn chữ ký bị từ chối (401) và ghi `ot.reading_rejected`. `python -m
  dx_core.ot keygen`, `simulate --key`; `make demo-ot` gửi thử 3 số đo giả mạo qua broker.
- Hồ dữ liệu ghi một lần: `storage-init` bật versioning và S3 Object Lock cho bucket `dx-lake` (COMPLIANCE 365 ngày,
  `LAKE_LOCK_MODE`, `LAKE_LOCK_DAYS`); `make demo-lake` báo quy tắc khóa, `make demo-audit` thử xóa manifest giữ đầu
  chuỗi nhật ký và bị từ chối.
- `scripts/chay_chi_core.sh` và job CI `core`: dựng `--profile core` từ chính gói nguồn phát hành (giải nén, không
  `.git`), kiểm Workspace và mọi trang web vắng mặt, chạy `examples/core-client` bằng token client credentials và 5
  lệnh demo của Core; gói nguồn dựng hai lần phải ra cùng SHA-256.
- `scripts/check_core_vocabulary.py` (CI và `tests/test_boundaries.py`): chặn tên và chuỗi nghiệp vụ của Workspace
  (hồ sơ, phê duyệt, phòng ban…) lọt vào mã Core.
- `tests/acceptance/vuot-rao.mjs`: 15 kịch bản tấn công trên stack thật (token giả, thiếu CSRF, tệp chạy được đội lốt
  PDF, HTML có script, vượt quyền, dồn yêu cầu…); `chay_that.sh` thêm kiểm chỉ gateway mở cổng và container khóa quyền.
- `tests/acceptance/tiep-can.mjs`: axe-core đo WCAG 2.1 A/AA trên 11 trang; lỗi mức cao làm CI thất bại. axe-core chỉ
  cài vào thư mục riêng lúc đo, không vào `package.json` hay lockfile: giữ đóng băng phụ thuộc (#13).
- `scripts/thu_khoi_phuc.sh`: sao lưu stack đang chạy, khôi phục vào project tạm, đối chiếu 13 bảng và kho đối tượng;
  bước cuối của `chay_that.sh`.
- Chữ ký nhà phát hành trên gói `.zip` (gói giao diện và plugin đóng gói): `desktiny.sig` ký Ed25519 trên danh sách tệp;
  `PACK_TRUSTED_KEYS`, `PACK_REVOKED` (khóa hoặc gói đã thu hồi), `PACK_REQUIRE_SIGNATURE`. Xem trước và cài trả thêm
  `signature` (verified / untrusted / unsigned), giao diện ghi rõ; chữ ký sai hay đã thu hồi bị từ chối; nhật ký cài
  ghi nhà phát hành và SHA-256. `desktiny-plugin` 0.3.1 → 0.4.0: lệnh `keygen` và `sign` (tùy chọn `[ky]`).
- `make doctor` (`scripts/doctor.py`): tự chẩn đoán máy, `.env` và stack đang chạy, kèm cách sửa; chỉ đọc.
- Workflow `ban-truc-tuyen.yml`: mỗi ngày so phiên bản desktiny.cloud với bản phát hành mới nhất, lệch thì đỏ.
- `docs/operations.md`: mục Tự chẩn đoán, Nâng cấp và lùi bản (từ git hoặc tệp phát hành, cùng project, những thay đổi
  cần biết khi lên bản này).

### Changed
- PR của dependabot tự có `THIRD_PARTY.md` khớp lockfile: workflow `dependabot-third-party.yml` sinh lại, commit vào
  nhánh của PR và chạy lại CI (`ci.yml` nhận thêm `workflow_dispatch`). Trước đây mỗi PR cập nhật npm đều đỏ ở job
  compliance cho tới khi sửa tay (#108).
- `OT_REQUIRE_SIGNATURE=true` trong Compose: thiết bị chưa đăng ký khóa không gửi được số đo. Đặt `false` trong `.env`
  để giữ cách cũ trong lúc chuyển (thiết bị đã có khóa vẫn bắt buộc ký).
- Huy hiệu REUSE lấy từ workflow `reuse.yml` (`fsfe/reuse-action` chạy `reuse lint` trên mỗi lần push và PR), thay
  huy hiệu của api.reuse.software: kho đã đăng ký và xác nhận e-mail nhưng máy chủ REUSE chưa trả kết quả
  (`uninitialised`).

### Security
- Image nền Python 3.13.5 → 3.13.18 và cài bản vá Debian lúc dựng; image web cài bản vá Alpine lúc dựng. Trivy: lỗ hổng
  CRITICAL/HIGH đã có bản vá giảm từ 78 xuống 5 (image API, còn lại nằm trong pip/setuptools của image nền) và từ 92
  xuống 14 (image web, còn lại nằm trong nginx 1.28.3, bản mới nhất của dòng 1.28).
- CI quét khóa và mật khẩu lộ trong mã bằng gitleaks.
- Container dựng từ mã (API, worker, migrate, web) chạy với hệ tệp gốc chỉ đọc, `cap_drop: [ALL]`,
  `no-new-privileges`; gateway bỏ mọi capability trừ bốn cái nginx cần.
- Mọi GitHub Action ghim theo SHA commit; thêm CodeQL (Python, TypeScript), OpenSSF Scorecard, dependabot (Actions,
  npm, image Docker). Bản phát hành thêm SBOM SPDX (Syft) và chứng nhận nguồn gốc bản dựng (GitHub attestation),
  kiểm bằng `gh attestation verify`.
- Sửa theo CodeQL: Workspace từ chối đường dẫn gọi Core có `..`, ký tự mã hóa `%2e`/`%2f`, `?`, `#`, `\` hay ký tự
  điều khiển, nên một mã trong yêu cầu không đẩy được lời gọi mang token dịch vụ sang route khác; dán sơ đồ quy trình
  có bước mã `__proto__` không còn chạm prototype; mã DOM của thẻ hoạt động dùng `useId()` thay `Math.random()`; tải tệp
  chỉ nhận đường dẫn API tương đối; plugin mẫu ghi log bằng `%r`.
- Theo OpenSSF Scorecard: workflow CI chỉ có quyền đọc, workflow phát hành khai quyền ở cấp job; image nền ghim theo
  digest; công cụ pip trong CI ghim phiên bản; kiểm bản trực tuyến không còn đưa thẳng kết quả `curl` vào trình thông dịch.
- dependabot chỉ đề xuất bản vá cùng dòng cho thư viện npm và image (không MINOR/MAJOR trong lúc đóng băng #13).

### Fixed
- Khả năng truy cập trên các màn hình chưa đo trước đây (#94): bước đã hủy trong tiến trình hồ sơ đủ tương phản (bỏ làm
  mờ chữ); sơ đồ hoạt động nhỏ không còn phần tử nhận focus trong vùng ẩn; sơ đồ phóng to là một nhóm có tên, nút phóng
  to, thu nhỏ, vừa khung có nhãn. `tiep-can.mjs` đo 22 màn hình: thêm chi tiết hồ sơ (cả tab lịch sử), chi tiết công
  việc, sơ đồ phóng to, hộp thoại tạo hồ sơ, bảng lệnh và 5 tab console kỹ thuật.
- Khả năng truy cập (axe-core, WCAG 2.1 AA): tên đọc của logo, ô tìm kiếm, nút thông báo, hồ sơ cá nhân và liên kết
  console khớp chữ hiển thị; ảnh đại diện trong Trò chuyện đủ tương phản (≥ 4,7:1); bảng cuộn ngang dùng được bằng
  bàn phím; liên kết trong đoạn văn có gạch chân.

## [0.7.0] - 2026-11-30

**MINOR**: thêm 2 thao tác API (`GET /core/v1/lineage/incidents`, `GET /workspace/v1/cases/summary`) và tham số
lọc cho `GET /cases`, không bỏ thao tác nào; không có migration mới. Gồm các PR đã merge sau 0.6.0: #85, #86, #87,
#88.

### Added
- Danh sách hồ sơ dạng bảng (điện thoại vẫn dạng thẻ): tab trạng thái có số đếm, lọc theo loại hồ sơ, người lập, phòng,
  mức độ, quá hạn; sắp xếp theo cột, phân trang 25/50/100; bộ lọc nằm trên địa chỉ để gửi link được. API: `GET /cases`
  thêm `form_id`, `mine`, `owner_id`, `department_id`, `priority`, `overdue`, `sort`, trả `total`; mới
  `GET /workspace/v1/cases/summary` (số đếm theo trạng thái, quá hạn, của tôi và giá trị lọc, chỉ tính hồ sơ người xem
  được phép thấy) (#85).
- Cần phê duyệt chia đôi màn hình: danh sách bên trái (tìm, lọc quá hạn, phím ↑/↓), xem nhanh hồ sơ bên phải; Duyệt,
  Trả lại, Từ chối mở thẳng hộp xác nhận trên trang hồ sơ (#85).
- Công việc mặc định dạng bảng gom theo hạn (Quá hạn, Hôm nay, 7 ngày tới, Sau đó, Không hạn, Đã xong); trang chủ có 4 ô
  số liệu bấm được, mỗi nhóm việc hiện 5 dòng; báo cáo theo người có tìm tên, lọc phòng, sắp xếp (#85).
- Tập hồ sơ xếp vào ngăn tủ (Theo dõi, Hạn, Loại hồ sơ, Người lập), mỗi tập có vạch tiến độ từng bước, "Bước x/y", lần
  trình và người đang giữ; mỗi dòng `GET /cases` có thêm `progress` (`total` để trống với quy trình dạng đồ thị) (#88).
- Truy ngược chỉ số "Sự cố vượt ngưỡng đã xử lý" về dữ liệu nguồn: `GET /core/v1/lineage/incidents` (quản trị kỹ
  thuật) trả thiết bị, số đo so với ngưỡng, đường số đo đến (MQTT, HTTP, giả lập), phiên bản bản sao số, lượt chạy quy
  trình, tệp Parquet chứa chúng (đọc lại bằng DuckDB, so SHA-256) và kết quả kiểm chất lượng; Core Admin có mục
  **Phả hệ & chất lượng** (#86).
- Biên bản nghiệm thu trên cặp Core v0.6.0 + Expansion Pack v1.1.0 dựng từ tệp phát hành (`docs/nghiem-thu.md`, bằng
  chứng trong `docs/nghiem-thu/`, kịch bản Playwright trong `tests/acceptance/`): luồng hồ sơ 14/14 bước, ClamAV 3/3
  ca, tự phục hồi đạt (#86).

### Changed
- Khung AI bỏ nền tím, chỉ còn vạch tím bên trái; bản tin và nhận xét AI thành nút (#85).

### Security
- Nâng thư viện Python có lỗ hổng: PyJWT 2.10.1 → 2.15.1, cryptography 46.0.2 → 50.0.2, starlette 0.48.0 → 1.10.0
  (cùng FastAPI 0.118.0 → 0.165.0), python-multipart 0.0.20 → 0.0.34, pypdf 6.20.1 → 6.21.4, certifi 2026.7.22 →
  2026.11.20, duckdb 1.4.1 → 1.4.5; công cụ test pytest 8.4.2 → 9.2.0, pytest-cov 7.0.0 → 7.1.0; thêm `annotated-doc`
  0.0.7 (FastAPI kéo theo). `pip-audit` trên `requirements.lock`: lockfile của 0.6.0 có 78 lỗ hổng đã biết ở 8 gói,
  lockfile mới không còn. Hợp đồng API đổi nhỏ theo FastAPI: lỗi kiểm dữ liệu có thêm `input`, `ctx`; trường tệp tải
  lên ghi `contentMediaType` thay cho `format: binary`. Không đổi thao tác API.

### Fixed
- `make demo` chạy `demo-ot` trước `demo-lake` (máy mới có số đo để xuất ra hồ dữ liệu); `docs/demo.md` theo thứ tự đó,
  trỏ tới Release bản mở rộng mới nhất, ghi cảnh *Một cửa* diễn trên máy trình diễn; CONTRIBUTING bỏ số phiên bản đã cũ.
- `scripts/reconcile.py`: khi đang chạy đúng tag, so dịch vụ trong cấu hình với container thật, dựng lại dịch vụ thiếu,
  dừng hoặc không khỏe, chờ khỏe rồi báo "Đã tự phục hồi"; không khỏe lại thì báo tên dịch vụ và thoát mã 1 (#86).
- Bước duyệt đã hủy (người khác cùng bước đã ký) ghi "Đã hủy, không cần duyệt" thay cho "Đang chờ quyết định"; bước
  chưa tới lượt ghi "Chưa tới lượt" (#86).

## [0.6.0] - 2026-11-29

**MINOR**: tên cơ quan nhiều dòng trên trang đăng nhập (tính năng mới tương thích ngược), sửa bảo mật image dịch vụ
(#74), các lỗi IT/OT và hồ dữ liệu từ review #47 (#50–#52), ONLYOFFICE chế độ chỉ xem (#66), plugin `vn-document-format`
0.1.1 (#56). API và migration không đổi so với 0.5.1.

### Security
- Nâng bản vá image dịch vụ sau khi tra NVD lúc tự rà soát (#74): PostgreSQL `17.12` (CVE-2026-14662, -14663),
  Keycloak `26.8.2` (nhiều CVE của dòng 26, ví dụ CVE-2026-15572), Valkey `8.1.12` (CVE-2026-56684, -63639,
  -130822, -136156), Eclipse Mosquitto `2.0.23` (CVE-2026-126708, -126763), ClamAV `1.4.7`, Nginx `1.28.3`,
  RustFS `1.0.7`. Chạy thật trên stack mới (dữ liệu trống): healthcheck, OIDC, nạp dữ liệu mẫu, năm lệnh
  `make demo-*`, E2E 3/3, tài khoản `lanh-dao-mfa` vẫn bị bắt cài TOTP, sao lưu.

### Added
- Tên cơ quan của gói giao diện viết được nhiều dòng (xuống dòng trong ô *Tên cơ quan*): trang đăng nhập hiện mỗi
  dòng một hàng giữa hai đường kẻ, nơi khác nối bằng " · ".

### Changed
- README mục Demo: bản trực tuyến bật trợ lý AI (Google Gemini, 50 lượt/người/ngày) để người chấm dùng thử; bản cài mới
  vẫn mặc định tắt AI.
- README mục Demo ghi tài khoản cho ban giám khảo và những gì có, không có trên bản trực tuyến; huy hiệu
  desktiny.cloud và lệnh kiểm trong `docs/tu-ra-soat/KICH_BAN.md` gọi `/identity/realms/dx/.well-known/openid-configuration`
  thay cho `/health` (trang web trả `/health` nên API chết vẫn báo đang chạy).
### Fixed
- `requirements.lock` ghim `coverage==7.17.5` (gói con của `pytest-cov`, chỉ dùng khi chạy test, Apache-2.0); trước đây
  không ghim nên mỗi lần cài lấy bản mới nhất. `THIRD_PARTY.md` có thêm dòng này (#71).
- Compose đọc `COOKIE_SECURE` từ `.env` (`${COOKIE_SECURE:-false}`) như `.env.example` và `bootstrap.py` đã ghi;
  trước đây ghi cứng `"false"` nên bản triển khai HTTPS phải sửa tay `compose.yaml`.
- Gateway giữ `X-Forwarded-Proto` do reverse proxy phía trước gửi vào (Caddy, Traefik, cân bằng tải) thay vì ghi
  đè bằng `http`; trước đây ONLYOFFICE sau proxy TLS tạo địa chỉ `http://` và trình duyệt chặn (Mixed Content).
- Ô ngày hoặc ô chọn không bắt buộc để trống không còn chặn tạo hồ sơ (`ngay_van_ban: '' is not a 'date'`); chuỗi rỗng
  của hai loại ô này được coi là chưa nhập, ô bắt buộc vẫn báo "là bắt buộc".
- E2E: coi hướng dẫn lần đầu đã xem (Playwright mở hồ sơ trình duyệt mới mỗi lần nên hộp thoại hướng dẫn che nút
  *Tạo hồ sơ*) và điền cả ô chọn, ô văn bản dài bắt buộc, để chạy được trên bản có gói ngành.
- Trình soạn thảo ONLYOFFICE ở chế độ chỉ xem (tài liệu trong hồ sơ, tệp chỉ được chia sẻ quyền đọc) ghi "Chế độ chỉ xem"
  thay cho "Đang mở phiên chỉnh sửa" và không còn nhắc "Sau khi sửa xong…".
- IT/OT: số đo bị broker MQTT gửi lại (QoS 1, cùng thời điểm, cùng giá trị) không còn tạo thêm phiên bản bản sao số
  (#52); `POST /core/v1/ot/readings` trả trạng thái hiện tại kèm `"duplicate": true`.
- IT/OT: hai số đo đầu tiên của một thiết bị đến cùng lúc không còn tạo hai bản sao số (#50); bản sao số và schema
  `device_twin` được khóa theo thiết bị trên PostgreSQL (`pg_advisory_xact_lock`).
- Hồ dữ liệu: lần xuất không còn sót dòng có cùng mốc với lần xuất trước hoặc dòng commit muộn mà mốc sớm hơn (#51);
  mỗi lần đọc lùi 5 phút trước mốc, dòng đã xuất được nhớ trong sự kiện phả hệ nên không xuất trùng.
- Plugin ONLYOFFICE `vn-document-format` 0.1.1: đọc cỡ chữ và phông kế thừa từ style, không còn báo "Quốc hiệu 0 pt";
  cỡ chữ không xác định được thì bỏ qua (#56).

## [0.5.1] - 2026-11-29

**PATCH**: sửa lỗ hổng của thành phần bên ngoài; API, migration và chức năng không đổi so với 0.5.0.

### Security
- ONLYOFFICE Document Server `8.3.3` → `10.0.0.1` (profile `office`): bản sửa của CVE-2026-110385 và CVE-2026-110652
  (#57). Chạy thật 29/11/2026 trên Docker Desktop: `/office/healthcheck` trả `true`; tạo DOCX trống, mở trình soạn thảo,
  gõ tiếng Việt có dấu, đóng thì Kho tài liệu có phiên bản 2 (25 345 byte so với 929 byte), mở lại không lỗi.

## [0.5.0] - 2026-11-29

**MINOR**: thêm 7 thao tác API (Workspace: `DELETE /forms/{form_id}`, `GET /drive/files/{file_id}/pii`;
Core: `/lake/exports`, `/lake/summary`, `/lineage`, `/ot/readings`, `/ot/twins`), không bỏ thao tác nào; một migration
chỉ thêm bảng (`core_0004`). Gồm PR #40–#59 và các nhánh gộp qua `tich-hop/olp-2026-11-28`.
Chi tiết từng mục: [docs/changes/0.5.0.md](docs/changes/0.5.0.md).

### Added
- Bốn nguyên lý của đề trong Core, mỗi nguyên lý một lệnh demo (`make demo-lake`, `demo-ot`, `demo-lineage`,
  `demo-audit`, `demo-clamav`):
  - hồ dữ liệu: `core-worker` xuất lịch sử ra Parquet trong bucket `dx-lake`, manifest SHA-256 nối chuỗi, đọc bằng
    DuckDB (`dx_core/lake.py`);
  - IT/OT: số đo qua MQTT (profile `ot`, Eclipse Mosquitto) hoặc HTTP cập nhật bản sao số của thiết bị, vượt ngưỡng
    thì mở quy trình sự cố (`dx_core/ot.py`);
  - phả hệ: sự kiện OpenLineage kèm chỉ số chất lượng dữ liệu, bảng `lineage_events`, `GET /core/v1/lineage`;
  - nhật ký kiểm toán so với đầu chuỗi đã neo ra hồ dữ liệu (`/audit-logs/verify` trả thêm `anchor`);
  - GitOps: `scripts/reconcile.py` (`make reconcile`) theo tag phát hành, tự quay về khi lỗi, dựng lại container.
- An toàn: quét mã độc tệp tải lên bằng ClamAV (tùy chọn, profile `security`, `CLAMAV_HOST`; lỗi quét thì từ chối);
  cảnh báo và xem bản che dữ liệu cá nhân trong tệp (`GET /drive/files/{file_id}/pii`); tài khoản demo
  `lanh-dao-mfa` bắt buộc TOTP.
- Vận hành: `scripts/backup.py`, `scripts/restore.py` (ba cơ sở dữ liệu, kho tệp, manifest SHA-256; `--include-config`
  sao lưu kèm `.env` và `infra/identity/generated/` để khôi phục sang máy khác vẫn đăng nhập được);
  `scripts/seed_demo.py` (dữ liệu minh họa, chạy lại không trùng); `scripts/check_version.py`; Release kèm SBOM
  CycloneDX.
- Biểu mẫu xóa được khi không còn dùng (`DELETE /forms/{form_id}`); đã có hồ sơ thì lưu trữ; quy trình còn dùng hoặc
  do gói cài thì từ chối kèm lý do.
- Giao diện: Cài đặt cá nhân (`/preferences`); công việc dạng giấy; hoạt động của công việc vẽ thành sơ đồ; danh sách
  hồ sơ dạng tập; kho tài liệu dạng lưới; ONLYOFFICE toàn màn hình; bảng tin làm mới; sơ đồ cơ cấu tổ chức; bộ chọn
  người có tìm kiếm; trình thiết kế quy trình có sao chép, dán, hoàn tác, tự sắp xếp.

### Changed
- Tài liệu thiết kế chuyển từ `docs/superpowers/specs/` sang `docs/design/`; README bỏ liên kết "Dùng thử nhanh" ở đầu
  trang (đã có bản chạy trực tuyến), mục Giới hạn ghi các lỗi đã biết còn mở (#50–#52, #56, #57).
- Tài liệu: README có link bản chạy trực tuyến <https://desktiny.cloud/>; mục đóng góp ngược ghi ONLYOFFICE đã merge
  plugin `vn-document-format` (PR #730, 07/11) và PR của từng thành viên; `SELF_REVIEW.md` rà lại trên `main`, thêm
  kịch bản và mẫu tự rà cho thành viên (`docs/tu-ra-soat/`); `SECURITY.md` ghi CVE của ONLYOFFICE 8.3.3 (#57).
- `plugins/vn-document-format`: thêm `translations/langs.json` cho khớp bản ONLYOFFICE đã merge.
- Logo mới “Văn bản đã duyệt” và favicon cho Workspace, Console (`design-system/desktiny/logo/`).
- Core chạy riêng (`--profile core`) không còn giao diện; Core admin chuyển sang profile `console`.
- Gói giao diện có màu riêng thì menu, nút trợ lý và trang đăng nhập theo màu gói; trang đăng nhập mặc định có khung.
- Trang Công việc bỏ kiểu xem Kanban và “Theo hạn”; tab Giao diện chuyển sang Cài đặt cá nhân.
- Số phiên bản khai một chỗ (`__version__` trong `dx_core`, `dx_workspace`); bước kiểm `requires` của gói giao diện
  đọc số này thay cho metadata gói Python (trước báo `0.0.0` khi chạy từ mã nguồn, số cũ sau nâng cấp không cài lại).
- `desktiny-plugin` 0.3.1: `check` kiểm độ dài tiêu đề, mô tả và cấu trúc ô cấu hình như Desktiny.
- README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, mẫu issue trình bày lại; README có sơ đồ động.

### Fixed
- Khung Thông báo: hàng nút lọc (Tất cả, Chưa đọc, Phê duyệt…) không còn bị danh sách dài đè mất nửa dưới và sinh
  thanh cuộn thừa; danh sách cuộn riêng phần còn lại.
- Quy trình: hồ sơ không còn kẹt “Đang xử lý” khi nhánh hết bước mà không có bước Kết thúc (B1); người được giao gửi
  được hồ sơ do luồng tự động tạo (trước lỗi 404); hồ sơ dừng vì bước lỗi thì người tạo thu hồi được.
- PostgreSQL: index duy nhất `ux_audit_logs_application_seq` (do migration `core_0003` tạo) nay có trong model, nên
  bảng tạo từ model khớp bảng tạo bằng migration; CI chạy toàn bộ migration trên PostgreSQL và so với model.
- Đăng nhập để lâu không còn trả JSON `oidc_state_invalid` (state sống 30 phút).
- Bản cài `make install` nạp được gói giao diện dựng sẵn (`$PREFIX/share/desktiny/packs`).
- Khung plugin co lại vừa nội dung; danh sách Cần phê duyệt tự làm mới; lịch sử hồ sơ hiện “Quyết định: …”.
- Giao diện: không tràn ngang ở 360–390 px; canvas trên điện thoại đọc được; tiêu đề đăng nhập không mất dấu; tiếp cận
  bàn phím; giao việc tên rất dài không lỗi 500.
- Dữ liệu trả về muộn không còn ghi đè dữ liệu mới; giải phóng tài nguyên khi rời trang (PDF, ONLYOFFICE, hẹn giờ).

### Security
- Chưa nâng ONLYOFFICE Document Server: `8.3.3` (profile `office`, mặc định tắt) nằm trong dải ảnh hưởng của
  CVE-2026-110385 và CVE-2026-110652 (bản sửa 10.0.0, theo dõi ở #57). Không bật profile `office` trên máy mở ra
  Internet cho tới khi nâng cấp; xem `SECURITY.md`.

## [0.4.0] - 2026-11-24

Tag cũ `v3.1.0`.

Cài tính năng mới bằng một tệp `.zip`: plugin đóng gói. Gói giao diện chỉnh được trang đăng nhập; "Gói ngành" đổi
tên thành "Gói giao diện". Gộp nhánh `feat/plugin-dong-goi` (Raphael-Fug, Mai1174), không qua PR riêng; bản này vào
`main` cùng PR #40. Thêm migration `workspace_0028`, không xóa hay đổi API nên là bản MINOR. SDK
`desktiny-plugin` lên 0.3.0 (thêm định dạng `desktiny-plugin/2`).

### Added
- **Plugin đóng gói** (`desktiny-plugin/2`, migration `workspace_0028`, [docs/plugins.md](docs/plugins.md)): cài một
  tệp `.zip` là có tính năng mới, không cần máy chủ riêng.
  - Desktiny lưu và tự phục vụ trang, script, CSS, ảnh của plugin ở `/workspace/v1/plugin-files/…` khi plugin đang
    bật, luôn kèm CSP `sandbox` (mở thẳng địa chỉ cũng không chạy với origin của Desktiny); địa chỉ theo SHA-256 của
    gói.
  - Plugin mang theo **gói giao diện** (`pack`): xem trước cùng plugin, cài/nâng cấp/gỡ cùng plugin, không gỡ riêng được.
  - Quản trị › Plugin: nhãn “Đóng gói”, số tệp giao diện, gói giao diện đi kèm; duyệt plugin đóng gói không cấp khoá.
  - SDK khung tự nhận địa chỉ Desktiny với trang đóng gói; `desktiny-plugin check` kiểm trang và gói giao diện trong thư
    mục. Plugin mẫu `examples/plugins/mot-cua-mau` (trang tính hạn theo ngày làm việc, phiếu tiếp nhận, quy trình một
    cửa).
- Gói giao diện chỉnh được trang đăng nhập: nền chuyển sắc (với ảnh nền là lớp phủ) có kiểm tương phản chữ trắng
  ≥ 4,5:1 ở trình tạo gói và máy chủ; chữ trên nút đăng nhập, dòng ghi chú dưới nút, bật/tắt hiệu ứng chuyển động;
  xem trước theo giá trị mới. Gói cũ giữ trang mặc định.

### Changed
- Đổi tên **Gói ngành** thành **Gói giao diện** trên menu, tiêu đề trang, hướng dẫn, thông báo và tài liệu (mã,
  đường dẫn `/packs`, API và định dạng `desktiny-pack/1` giữ nguyên).
- Tài liệu: README mô tả kiến trúc theo hai tầng của đề thi OLP PMNM 2026 (Core headless ở Tầng 1, ứng dụng giao diện
  ở Tầng 2), Core admin ghi là client riêng, không thuộc Core, thêm liên kết trực tiếp tới bug tracker và trang
  Releases; SELF_REVIEW thêm mục 5 đối chiếu từng tiêu chí PoF, yêu cầu bắt buộc, bốn nguyên tắc kỹ thuật và quy định
  nộp bài với thể lệ và đề thi gốc trên vfossa.vn (đọc ngày 21/11/2026).

### Removed
- Bỏ khỏi kho các ghi chép nội bộ về so sánh với dự án khác; sửa một liên kết hỏng trong `docs/design/`.

## [0.3.0] - 2026-11-15

Tag cũ `v3.0.0` (lỗi gõ của `0.3.0`). Quy trình nghiệp vụ vẽ trên canvas, gói ngành, plugin kết nối và tính năng AI.
Bỏ 15 thao tác API và xóa cột nên là bản phá tương thích; ở dãy 0.x tăng số giữa. Plugin đóng gói `.zip` chưa có
trong bản này (xem 0.4.0).
Gói tách riêng (`dx-flowkit`, `desktiny-plugin`, `dx-piivn`) giữ số phiên bản của chính chúng.
Chi tiết đầy đủ: [docs/changes/0.3.0.md](docs/changes/0.3.0.md).

**Phá tương thích:**
- Migration `workspace_0014` xóa cột `cases.assignee_id`: hồ sơ bỏ "người phụ trách"; luồng tự động gửi tới người
  phụ trách nay gửi người lập hồ sơ.
- API `/business-packages*` và `/package-versions*` thay bằng `/processes`; `CaseCreate.package_version_id` đổi thành
  `process_id`; `/ai/package-versions/{id}/scenarios` đổi thành `/ai/processes/{id}/scenarios` (migration
  `workspace_0018`).

### Added
- Plugin kết nối `desktiny-plugin/1` và API plugin bản 2 (migration `workspace_0023`–`workspace_0027`, contract
  `contracts/plugin.openapi.json`, SDK `desktiny-plugin` 0.2.0; PR #39, nhánh `feat/plugin-ket-noi`).
- Gói ngành `desktiny-pack/1` (migration `workspace_0022`; PR #37, bị revert ở PR #38, áp dụng lại trong PR #39).
- Quy trình hồ sơ vẽ trên canvas tự động hóa, công việc có đính kèm tệp (migration `workspace_0017`, PR #35).
- Hồ sơ cá nhân và ảnh đại diện (migration `workspace_0021`, PR #36); trợ lý công việc và hỏi đáp AI trên trang hồ
  sơ; tài liệu theo từng bước của hồ sơ; 12 quy trình mẫu mới.
- 17 tính năng AI, mặc định tắt (migration `workspace_0016`); trợ lý AI dùng được máy chủ Ollama và vLLM tự cài.
- Đóng hồ sơ: xóa bản nháp, hủy, lưu trữ (migration `workspace_0015`); tab Nhật ký hoạt động; báo cáo theo phòng ban
  và xuất CSV hồ sơ.
- Chuỗi băm cho nhật ký audit của Core (migration `core_0003`), gói `dx-piivn` 0.1.0 và `scripts/audit_repo.mjs`
  (PR #34). Ba mục này trước đây ghi nhầm vào 0.2.0 (tag cũ `v0.2.2`).

### Changed
- Quy trình nghiệp vụ (`/processes`) gộp Tự động hóa và Gói nghiệp vụ, phát hành theo phiên bản, có kịch bản thử
  (migration `workspace_0018`); node cấu hình linh hoạt (`workspace_0019`); một loại luồng với 14 node mới
  (`workspace_0020`); hạn xử lý theo từng bước duyệt. PR #35, #36.
- Giao diện theo design system: trang đăng nhập làm lại, thanh bên gọn, chi tiết công việc có khung tóm tắt, rà soát
  giao diện theo góp ý người dùng.
- Trợ lý AI trả lời về dữ liệu của người hỏi mở rộng phạm vi (tính năng `assistant_my_data`, vẫn tắt mặc định).
- Gọn chức năng trùng lặp: bước duyệt chỉ khai ở biểu mẫu, Core dùng `dx-flowkit` 0.2.0.
- Tìm kiếm không phân biệt dấu ở mọi nơi; công việc dùng "nghiệm thu", hồ sơ dùng "phê duyệt".

### Fixed
- Tab Quy trình của hồ sơ và thao tác nhân đôi node đứng im; bố cục bảng tin và nút trợ lý AI trên điện thoại; image
  web build lỗi `vue-tsc` vì thiếu `examples/plugins`.

## [0.2.0] - 2026-10-31

Tag cũ `v0.2.2`. Bản dùng để chấm đợt PoF: thêm 17 thao tác API (trợ lý AI), 2 migration chỉ thêm; trợ lý AI, `dx-flowkit`, plugin `vn-document-format`, sửa cài đặt và bootstrap. Phần lớn thay
đổi vào `main` qua PR #31; trợ lý AI gộp thẳng từ nhánh `feat/ai-assistant`.
Chi tiết đầy đủ: [docs/changes/0.2.0.md](docs/changes/0.2.0.md).

### Added
- Trợ lý AI ở góc màn hình, trả lời từ kiến thức do quản trị viên nhập (migration `workspace_0012`,
  `workspace_0013`); dịch vụ Claude, OpenAI, Gemini, DeepSeek hoặc cổng riêng.
- Gói `dx-flowkit` 0.1.0 (`packages/flowkit`): kiểm tra và chạy thử đồ thị quy trình JSON.
- Plugin ONLYOFFICE `vn-document-format` 0.1.0: kiểm thể thức văn bản hành chính theo Nghị định 30/2020/NĐ-CP.
- `desktiny-migrate`: chạy migration từ bản đã cài; mục "Đóng góp ngược cho cộng đồng nguồn mở" trong README.

### Changed
- Workspace API bỏ hai vòng phụ thuộc giữa module, không đổi hành vi hay API.
- `psycopg[binary]` đổi thành `psycopg` dùng `libpq5` của hệ điều hành; `make install` dùng pip của `.venv`.
- Thống nhất số phiên bản trong mã (lúc đó ghi 0.2.2); thêm `.gitattributes`, `.editorconfig`, `.mailmap`; tài liệu cập nhật theo trạng
  thái thật.

### Fixed
- Chữ `WorkMMODIARY` thành `Workspace`; trường số không bắt buộc để trống bị từ chối; tài khoản demo không đăng nhập
  được với Keycloak 26; `make install` không cài `alembic.ini` và `migrations/`.

## [0.1.2] - 2026-10-26

Tag cũ `v0.2.1`.

### Fixed
- `reuse lint` lỗi do `scripts/add_spdx_headers.mjs` và `CONTRIBUTING.md` chứa mẫu header SPDX bị đọc nhầm; bỏ khóa không hợp lệ trong `REUSE.toml` — `d31d057`, `fdc0e7c`. CI toàn bộ xanh từ bản này. **Lưu ý:** `v0.1.1` (tag cũ `v0.2.0`) được build từ commit `633b9ec` khi `reuse lint` còn lỗi, vì vậy bản dùng để cài đặt là `v0.1.2` trở lên.

## [0.1.1] - 2026-10-26

Tag cũ `v0.2.0`. Hoàn thiện kho mã nguồn để đối chiếu tiêu chí PoF; chức năng và API giữ nguyên như 0.1.0: giấy phép, khai
báo thành phần ngoài, hướng dẫn biên dịch, phát hành và tài liệu cộng đồng.

### Added
- Header `SPDX-License-Identifier` + `SPDX-FileCopyrightText` cho 180 tệp mã/cấu hình; công cụ
  `scripts/add_spdx_headers.mjs` (idempotent, có `--check`).
- `LICENSES/Apache-2.0.txt` và `REUSE.toml` (khai báo tập trung cho JSON/Markdown/lockfile/HTML) — chuẩn REUSE.
- `THIRD_PARTY.md` sinh bởi `scripts/gen_third_party.mjs`: 309 gói npm, 55 gói Python, 9 dịch vụ/image với SPDX, nguồn, cách dùng.
- `Makefile` (venv, deps, build, test, lint, `install PREFIX=`, dist, up/down, reuse, licenses) và `BUILD.md`.
- `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SELF_REVIEW.md`.
- Mẫu issue (bug, tính năng), mẫu pull request, nhãn & quy ước commit.
- CI: job `compliance` (reuse lint, kiểm header, đối chiếu THIRD_PARTY.md, quét giấy phép), job build sạch.
- Workflow `release.yml`: đẩy tag `v*` tự tạo Release có `.tar.gz` + `SHA256SUMS`.
- `docs/V2_CHANGES.md`: bảng so sánh với 0.1.0 và ánh xạ 6 tiêu chí PoF.
- README: mục *Giấy phép* (lý do chọn Apache-2.0, trỏ LICENSE/THIRD_PARTY) và *Đóng góp*.

### Changed
- `package.json` (gốc và 3 workspace) khai báo `"license": "Apache-2.0"`.
- README/docs trỏ về BUILD.md làm điểm vào cài đặt.

## [0.1.0] - 2026-10-24

Đường cơ sở, tag hồi tố tại `f089bfb` (tạo ngày 26/10/2026, không có GitHub Release). Tại tag này chưa có
`CHANGELOG.md`; mục này viết sau, cùng lúc tạo CHANGELOG ở bản 0.1.1.

### Added
- Khung dự án, nền tảng Core + Workspace (FastAPI/Vue 3), SSO Keycloak, Docker Compose — `ded2d88`, `e29fa17`.
- Cập nhật nghiệp vụ Drive, hồ sơ, workflow, giao việc — `0fd1ef0`.
- Giao diện mới: banner chào, 4 ô số liệu, khối thời gian chờ theo bước — `15725c5`.
- Gói nghiệp vụ trực quan, tự động hóa theo công việc (canvas luồng), chat đa phương tiện, khung làm việc dễ dùng — `abab487`.
- Bảng tin có ảnh/video; xem PDF, ảnh, video, âm thanh ngay trong ứng dụng — `f949ab9`.

### Changed
- Đổi tên sản phẩm thành Desktiny — `f089bfb`.

### Fixed
- Thứ tự import trong `auth.py` để CI backend qua ruff — `d495abb`.

[Unreleased]: https://github.com/Dking2007/DXOS_Desktiny/compare/v1.2.1...HEAD
[1.2.1]: https://github.com/Dking2007/DXOS_Desktiny/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v1.0.2...v1.1.0
[1.0.2]: https://github.com/Dking2007/DXOS_Desktiny/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/Dking2007/DXOS_Desktiny/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.6...v1.0.0
[0.8.6]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.5...v0.8.6
[0.8.5]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.4...v0.8.5
[0.8.4]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.3...v0.8.4
[0.8.3]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/Dking2007/DXOS_Desktiny/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Dking2007/DXOS_Desktiny/releases/tag/v0.1.0
