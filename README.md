# Olist Retail Analytics

A PostgreSQL warehouse for the Brazilian Olist marketplace powers a Streamlit application for investigating late orders and three Power BI reports for exploring marketplace performance.

**[Mở demo ngay · Open the browser app](https://hellxangel69.github.io/olist-sales-analytics/)** — mở trên điện thoại hoặc máy tính, chọn một đơn để xem. The browser app uses a snapshot from the warehouse. The Streamlit app queries PostgreSQL directly.

## Mở app sau khi tải toàn bộ repo

1. [Tải toàn bộ dự án (.zip)](https://github.com/HellxAngel69/olist-sales-analytics/archive/refs/heads/main.zip) rồi **giải nén**.
2. Trong thư mục vừa giải nén, mở thư mục **demo**. Nhấp đúp **Olist.html**. Nếu máy hỏi dùng ứng dụng nào, chọn Chrome, Edge, Firefox hoặc Safari. Bản này chạy ngay trong trình duyệt trên Windows, macOS và Linux, kể cả khi máy không có Internet.
3. Chọn bang và khoảng ngày mua. Chọn một dòng trong danh sách đơn giao trễ để xem **người mua, ngày hẹn, ngày giao, phí vận chuyển và từng sản phẩm**. Chọn **Đặt lại bộ lọc** để quay về dữ liệu ban đầu.

Bản HTML dùng dữ liệu thực đã xuất sẵn. Muốn trình diễn app Python truy vấn trực tiếp kho PostgreSQL, làm theo phần [chạy Streamlit](#chạy-streamlit-với-postgresql). Ba dashboard Power BI là một cách xem riêng trên Windows.

## Chạy Streamlit với PostgreSQL

**Chọn 5 đơn để điều tra.** Trong demo web, chọn bang khách hàng rồi bật **Ưu tiên 5 đơn cần xem trước**. Trong Streamlit, bật **Prioritize five orders**. Đặt số ngày trễ tối thiểu và điểm đánh giá tối đa, sau đó chọn xếp theo giá trị hàng hoặc số ngày trễ. Ba KPI đầu trang vẫn mô tả toàn bộ nhóm theo bang và ngày mua. Danh sách ưu tiên chỉ xét đơn có đánh giá và hiển thị tối đa năm đơn. Nếu hai đơn bằng nhau ở tiêu chí chính, ứng dụng dùng tiêu chí còn lại, rồi mã đơn để phân hạng. Chọn một dòng để xem sản phẩm, bang người bán và khoản thanh toán.

Trên máy chạy app, cài **Python 3.11 hoặc 3.12** và chuẩn bị một PostgreSQL đang chạy. Tạo database riêng tên `olist_dw` (trong pgAdmin: **Databases → Create → Database**). Tài khoản chạy ETL cần quyền tạo schema và bảng trong database này. Ghi nhớ tên đăng nhập và mật khẩu.

Mở terminal trong thư mục đã giải nén **có file `app.py` và `demo.py`**. Nếu dùng cài đặt mặc định (`localhost:5432`, user `postgres`, database `olist_dw`), giữ nguyên cấu hình. Nếu dùng thông tin khác, sao chép `config.example.ini` thành `config.ini` và sửa host, port, user hoặc dbname. Chỉ nhập mật khẩu khi được hỏi.

**Windows · PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

Nếu Windows nhận lệnh `python` thay cho `py`, dùng `python -m venv .venv` ở dòng đầu.

**macOS hoặc Linux · Terminal**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-app.txt
.venv/bin/python demo.py
.venv/bin/python -m streamlit run app.py --server.address localhost
```

Lần đầu, đợi `demo.py` báo đủ **PASS Sales**, **PASS Catalog** và **PASS Service** trước khi chạy dòng cuối. Mở địa chỉ **Local URL** hiện trong terminal, nhập mật khẩu PostgreSQL ở thanh bên của app nếu được hỏi. Giữ terminal mở khi dùng app, nhấn **Ctrl+C** để dừng. Lần sau chỉ cần bật PostgreSQL và chạy lại dòng cuối. Power BI Desktop chỉ cần khi muốn mở các báo cáo Power BI.

Across **96,203 eligible deliveries** from January 2017 through August 2018, **6.79% arrived late**. Among reviewed orders in this group, on-time deliveries averaged **4.29/5**, compared with **2.27/5** for late deliveries. The Service dashboard lets you explore how this gap varies by customer state.

[Quick start](#quick-start-on-windows) · [Delivery investigation app](#delivery-investigation-app) · [Reports](#reports-and-demo-checks) · [How it works](#how-it-works) · [Troubleshooting](#troubleshooting)

![Sales dashboard showing delivered merchandise value, order volume and sales by state](docs/images/sales.png)

## Quick start on Windows

### 1. Download and extract main

On the repository's **main** branch, choose **Code → Download ZIP** (or [download main directly](https://github.com/HellxAngel69/olist-sales-analytics/archive/refs/heads/main.zip)). Extract the outer ZIP to a short path, for example `C:\Olist`. It contains the original data ZIP, all three reports and the code. No Git, Kaggle login or separate Release download is required. Leave the inner ZIP in `data/raw/` unchanged.

### 2. Set up PostgreSQL

Install **Python 3.10+**, **PostgreSQL with pgAdmin** and [Power BI Desktop for Windows](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop). In pgAdmin, connect to your local PostgreSQL server. Under **Databases**, create `olist_dw` if it doesn't exist. Use a dedicated local demo database: the pipeline rebuilds its project tables.

The defaults are `localhost:5432`, database `olist_dw`, username `postgres`. If these differ, copy `config.example.ini` to `config.ini` and edit the connection settings without adding a password. If the server or database differs, update the Power BI sources as well.

### 3. Build the warehouse

Open the extracted folder containing `demo.py`. Type **powershell** in File Explorer's address bar and press Enter. Run:

```powershell
python -m pip install -r requirements.txt
python demo.py
```

If Windows uses the Python launcher, substitute `py` for `python` in both commands. Enter the **PostgreSQL password** when prompted; the characters are hidden. Wait for **PASS Sales**, **PASS Catalog** and **PASS Service**. Those lines verify the warehouse outputs; they do not refresh Power BI.

### 4. Open the reports

Under `Dashboards/`, open the matching subfolder in the table below. Open its numbered file in Power BI Desktop and choose **Home → Refresh**. If asked, select **Database** authentication and enter your PostgreSQL username and password, not your Microsoft account. Keep Sales and Service with their companion folders.

## Delivery investigation app

After building the warehouse in step 3, run these commands from the project directory:

```powershell
python -m pip install -r requirements-app.txt
python -m streamlit run app.py --server.address localhost
```

Open the local URL printed in the terminal. Enter the PostgreSQL password in the sidebar if prompted. The app uses the connection in `config.ini`, falling back to `config.example.ini`. To use a separate read-only account, set `OLIST_APP_USER` to its username before launching.

Choose a customer state and purchase date range. The late rate counts late orders among eligible deliveries in that selection. Select a late order to see its promised and actual dates, customer rating, merchandise value, freight, recorded payment and itemized products. These details come directly from the Service, Sales and Catalog schemas.

The buyer profile shows the city, state and postal code prefix recorded for the selected order. It uses the anonymous buyer ID to count all orders and late deliveries for that buyer across the full warehouse, including orders outside the current filters.

## Reports and demo checks

| Open in Power BI Desktop | Business question | Expected after Refresh |
| --- | --- | --- |
| [Sales / 01 Sales.pbip](Dashboards/Sales/01%20Sales.pbip) | How much merchandise was sold, and who bought again? | With slicers cleared: **96,478** delivered orders with items, **BRL 13,221,498.11** merchandise, **BRL 137.04** per order. |
| [Catalog / 02 Catalog.pbix](Dashboards/Catalog/02%20Catalog.pbix) | Which categories and sellers contribute, and how much goes to freight? | Jan 2017–Aug 2018, category and seller filters cleared: **109,880** delivered item rows, **96,211** distinct orders, **14.26%** freight share. |
| [Service / 03 Service.pbip](Dashboards/Service/03%20Service.pbip) | Which orders arrived late, and how did customers rate them? | `is_core_period = True`, other filters cleared: **96,203** valid deliveries, **6.79%** late, **4.29/5** on-time vs **2.27/5** late reviews. |

Try one filter per report: a purchase month in Sales, a category in Catalog, or a customer state in Service. Clear it before comparing numbers. See the [dashboard guide](docs/DASHBOARDS.md) for additional checks.

## Dashboard previews

Previews show saved filter selections. Use the settings above when checking the exact demo totals.

<details>
<summary>Products &amp; Sellers · Month = All</summary>

![Catalog dashboard with delivered item value, top categories and seller metrics](docs/images/catalog.png)
</details>

<details>
<summary>Delivery &amp; Reviews · Jan 2017–Aug 2018</summary>

![Service dashboard comparing late delivery rates and on-time versus late review scores](docs/images/service.png)
</details>

## How it works

```mermaid
flowchart LR
    A["Original Olist ZIP"] --> B["Python ETL and validation"]
    B --> C[("PostgreSQL · olist_dw")]
    C --> D["Sales · orders and customers"]
    C --> E["Catalog · items and sellers"]
    C --> F["Service · delivery and reviews"]
    C --> G["Streamlit · investigate late orders"]
    C --> H["Portable browser demo · exported snapshot"]
```

- **Sales** aggregates items and payments before joining them at the order level, avoiding double-counting. Merchandise subtotal excludes freight and is not profit or platform revenue.
- **Catalog** keeps one row per item within an order. A multi-category order can appear in more than one category, so distinct order counts are not additive.
- **Service** compares promised and actual delivery dates. Orders missing a required valid date are excluded from the late rate; one representative review is used per order. The rating gap is an association, not evidence that lateness caused the score.

The original files reconcile to **99,441 orders** and **112,650 item rows**. The warehouse retains all dates; the core reporting window is **Jan 2017–Aug 2018**. Sales headline totals use all dates unless filtered.

| Location | Contents |
| --- | --- |
| [Dashboards/](Dashboards/) | Three report folders and their Power BI entry files |
| [data/raw/](data/raw/) | Original, unchanged Olist ZIP |
| [sql/](sql/), [catalog/](catalog/), [service/](service/) | Warehouse SQL and subject-area pipelines |
| [docs/](docs/) | Model, data source and validation notes |
| [tests/](tests/) | Report packaging, delivery-date boundaries and order aggregation tests |

The [validation workflow](.github/workflows/validate.yml) runs the tests, builds all three schemas in a fresh PostgreSQL database and verifies Sales and Service against the source CSVs. To run the tests locally after installing dependencies, use `python -m unittest discover -s tests -v`. Set `OLIST_TEST_DSN` to a PostgreSQL connection string to include the Sales aggregation test. It builds a temporary schema inside a transaction that rolls back.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| Missing ZIP, report or `demo.py` | Re-extract the **main** download. Open PowerShell at the folder containing `demo.py`. Run `python demo.py --preflight` to check files without touching PostgreSQL. |
| Cannot connect to PostgreSQL | Verify the server, database and login in pgAdmin. Server **Properties → Connection** shows the host, port and username. |
| Blank report or credential prompt | Run ETL first and refresh. For PBIP, make sure both companion folders are alongside the launch file. Use **Database** credentials and point the report to the same PostgreSQL source used for ETL. |
| Sales cards are blank for `approved`, `shipped` or `canceled` | Delivered-only cards can be blank for these filters. Use **All orders in selected status**. `shipped` is a recorded status, not every order ever shipped. |
| Payment mismatches appear | The check flags differences over BRL 0.01 between payment and item value plus freight where both are known. It does not determine why an order was canceled or whether it was refunded. |

[Warehouse model](docs/MODEL.md) · [Validation](docs/WAREHOUSE_VALIDATION.md) · [Data provenance and checksum](docs/DATA_SOURCE.md)

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Local credentials, Power BI caches and generated exports are excluded from Git.
