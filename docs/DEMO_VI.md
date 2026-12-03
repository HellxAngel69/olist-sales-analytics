# Demo TV1 trong 2–3 phút

Chuẩn bị trước: mở VS Code terminal trong repo, pgAdmin (kết nối olist_dw) và Power BI Desktop (mở project rồi Refresh ít nhất một lần; lưu PBIX dự phòng). Không chạy demo lần đầu ngay trước lớp.

1. **0:00–0:20 — Input.** Cho xem ZIP gốc tại `data/raw/`. Nói: “Our module reads four original CSV tables from Olist: orders, customers, items and payments.”
2. **0:20–0:50 — Processing.** Chạy `python run_pipeline.py` và nhập mật khẩu (ký tự ẩn). Nói: “The pipeline loads staging, aggregates items and payments separately, builds our warehouse and reconciles totals.” Đợi `Pipeline completed`.
3. **0:50–1:10 — Warehouse.** Trong pgAdmin refresh `olist_dw > Schemas > sales > Tables`. Cho xem `dim_date`, `dim_customer`, `fact_orders`. Mở câu SQL trong `docs/POWER_BI.md` để đối chiếu KPI.
4. **1:10–2:30 — Dashboard.** Bấm Refresh. Khi không lọc, chỉ ra 96,478 delivered orders và BRL 13.22M merchandise; chọn một bang hoặc một tháng để chứng minh bộ lọc hoạt động. Chỉ ra SP chiếm 38.3% giá trị hàng đã giao và tỷ lệ mua lại là 3.00% trên toàn lịch sử. Xóa slicer nếu cần trước khi chuyển cho TV2.

Nếu máy chạy chậm, nạp dữ liệu trước và dùng lần chạy đã hoàn thành cùng dashboard đã Refresh. Không rerun nếu thời gian còn quá ít. CSV export và PBIX đã lưu là bản dự phòng. Không dùng số liệu mẫu thay cho kết quả của lần chạy hiện tại.

## Câu hỏi cho nhóm khác

“How did your group validate that joining transactional tables did not inflate your total amounts?”

## Q&A của TV1

- Why stage first? Preserve the original values and allow repeatable checks before transformations.
- Why aggregate first? Multiple order items and payments can multiply rows in a direct join.
- Why two customer IDs? Source customer_id attaches to an order and its address; customer_unique_id identifies the same buyer across orders.
- Why only delivered sales? We report realized delivered merchandise value as defined in the project, not company net revenue or profit. Missing items stay NULL.
- Why 303 discrepancies? They are observed differences greater than one cent among comparable orders, not proof of fraudulent payments. No values were forced to match.
- Why PostgreSQL? Separate schemas support independent modules and Power BI can read a warehouse view.
