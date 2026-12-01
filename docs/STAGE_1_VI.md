# Giai đoạn 1 của TV1 với PostgreSQL

## Mục tiêu

Nạp đúng bốn CSV gốc vào schema `sales` trong database `olist_dw`.
Mỗi bảng staging giữ nguyên các dòng và giá trị nguồn. Bước này chưa làm
DimDate, DimCustomer, FactOrders hoặc Power BI.

Bạn chỉ cần một file Python chính và một thư viện kết nối là Psycopg.
Không dùng pandas, SQLAlchemy, Docker hoặc framework trong code dự án.

## Cách chạy

1. Cài PostgreSQL và mở pgAdmin. Tạo database `olist_dw` nếu chưa có.
2. Chạy `python -m pip install -r requirements.txt` trong thư mục repo.
3. Nhân bản `config.example.ini`, đổi tên bản sao thành `config.ini`.
4. Kiểm tra host, port, dbname và user. Cấu hình mẫu dùng `localhost`, `5432`,
   `olist_dw` và `postgres`. Không thêm mật khẩu vào file này.
5. Đặt ZIP dữ liệu nguyên bản tại
   `data/raw/Olist_Brazilian_Ecommerce_Original.zip`.
6. Chạy `python run_stage1.py`, nhập mật khẩu PostgreSQL khi được hỏi.

Mật khẩu không hiện ký tự lúc gõ; đây là bình thường. Không gửi mật khẩu lên
chat hoặc đưa vào GitHub. Nếu code đã in `Stage 1 passed`, mở pgAdmin và
refresh database → Schemas → sales → Tables để thấy bốn bảng.

## Đọc code theo thứ tự

| Phần | Giải thích |
| --- | --- |
| `ROOT` | Xác định thư mục repo để đọc đúng file và ghi đúng báo cáo |
| `SCHEMA` | Cố định schema TV1 được phép dùng là `sales` |
| `EXPECTED_SHA256` | Kiểm tra đúng ZIP gốc đã được nhóm duyệt |
| `TABLES` | Bốn CSV, khóa nguồn và cột tiền cần đối chiếu |
| `load_table` | Đọc CSV, tạo bảng TEXT, nạp bằng COPY và kiểm tra dữ liệu |
| `check_relationships` | Kiểm tra đơn nối được với khách; item và payment nối được với đơn |
| `main` | Đọc cấu hình, hỏi mật khẩu, kết nối PostgreSQL và điều phối toàn bộ bước |

`COPY` là cách PostgreSQL nhận nhiều dòng hiệu quả. Vòng lặp `write_row`
đưa từng dòng vào kết nối; thư viện tự xử lý ký tự và dấu phân cách.
Tên schema và bảng được cố định trong code, còn tên cột chỉ đọc từ ZIP có
fingerprint đã kiểm tra. Không cho người dùng nhập tên bảng tùy ý.

## Vì sao staging dùng TEXT

Giữ nguyên mã, số 0 đầu mã vùng, số tiền dạng nguồn và ô trống.
Ở bước này, ô trống vẫn là chuỗi rỗng, chưa phải NULL. Không điền thiếu,
không xóa đơn hủy và không ép payment phải bằng giá hàng cộng ship.

Đối chiếu tiền vẫn chính xác vì Python dùng Decimal và PostgreSQL dùng
numeric trong phép tính kiểm tra. Giai đoạn 2 mới đổi kiểu cho bảng phân tích,
định nghĩa monetary cents và thêm cờ dữ liệu thiếu.

## Chạy lại và lỗi

Cả bốn bảng được nạp trong một transaction. Nếu có lỗi, PostgreSQL rollback,
giữ lần nạp thành công trước. Chạy lại không cộng thêm bản ghi. Chỉ bốn bảng
staging của TV1 bị thay nội dung; không xóa schema hay bảng của thành viên khác.
Không chạy đồng thời hai tiến trình nạp cùng các bảng này.

| Tình huống | Cách xử lý |
| --- | --- |
| Không tìm thấy ZIP | Kiểm tra đúng đường dẫn hoặc truyền `--data` |
| ZIP khác bản đã duyệt | Dùng bản gốc, không giải nén rồi nén lại hoặc tắt kiểm tra |
| Không có config.ini | Sao chép config.example.ini thành config.ini |
| Connection refused | Kiểm tra dịch vụ PostgreSQL đang chạy và port trong config.ini |
| Password authentication failed | Nhập lại mật khẩu đúng của tài khoản PostgreSQL |
| Database does not exist | Tạo olist_dw bằng pgAdmin trước khi chạy |
| Permission denied for schema | Dùng tài khoản sở hữu schema sales hoặc tài khoản đã được cấp quyền phù hợp |
| No module named psycopg | Cài requirements bằng đúng Python đang chạy script |

## Đầu ra cần duyệt

- `sales.stg_orders`: 99.441 dòng.
- `sales.stg_customers`: 99.441 dòng.
- `sales.stg_order_items`: 112.650 dòng.
- `sales.stg_order_payments`: 103.886 dòng.
- `reports/stage1_checks.json`: status passed, postgres_rows khớp nguồn,
  khóa không thiếu/trùng và ba quan hệ đều có orphan_rows bằng 0.

File `docs/stage1_checks_example.json` là kết quả mẫu đã kiểm chứng;
báo cáo do bạn tự chạy được ghi trong reports. Nếu lần chạy mới báo lỗi,
đừng lấy báo cáo cũ làm bằng chứng lần mới thành công.

## Bước tiếp theo sau khi duyệt

Giai đoạn 2 xây DimDate, DimCustomer và FactOrders ở mức một dòng mỗi order_id.
Items và payments sẽ được tổng hợp riêng theo đơn trước khi nối, tránh nhân
sai số tiền. Việc đổi từ SQLite sang PostgreSQL đã được áp dụng cho giai đoạn 1;
không cần chạy hoặc duy trì database SQLite nữa.
