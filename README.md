# nhom05_python_khdl
# Phân tích hành vi mua sắm và xu hướng mua lại trên Instacart

Nhóm 05 — MSSV: `23110037`, `23110185`, `23110152`, `23110179`  
Học phần: **MTH10605 — Python cho Khoa học Dữ liệu**, Khoa Toán — Tin học, Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM.

## Câu hỏi phân tích

Lịch sử hoạt động mua sắm ảnh hưởng tới doanh nghiệp thế nào trong việc dự báo sản lượng sản xuất, phân phối và tối ưu hàng tồn kho?

## Nguồn dữ liệu

Dữ liệu được tải từ Kaggle — **Instacart Market Basket Analysis**:  
`https://www.kaggle.com/datasets/psparks/instacart-market-basket-analysis`

Gồm 5 tệp CSV đặt trong `data/raw/` (chỉ đọc, không chỉnh sửa tay):

| Tên logic | Đường dẫn | Mô tả |
| :--- | :--- | :--- |
| `don_hang` | `data/raw/orders.csv` | 3.421.083 đơn hàng (7 cột: mã đơn, mã khách, tập dữ liệu, thứ tự đơn, thứ, giờ, số ngày từ lần trước). |
| `chi_tiet_don_truoc` | `data/raw/order_products__prior.csv` | 32.434.489 dòng sản phẩm trong đơn hàng tập `prior` (4 cột). |
| `san_pham` | `data/raw/products.csv` | 49.688 sản phẩm (4 cột: mã sản phẩm, tên, mã kệ hàng, mã ngành hàng). |
| `ke_hang` | `data/raw/aisles.csv` | 134 kệ hàng (2 cột). |
| `nganh_hang` | `data/raw/departments.csv` | 21 ngành hàng (2 cột). |

Trong `cau_hinh.yaml`, chương trình lấy mẫu theo khách hàng với `lay_mau.ti_le_khach_hang: 0.05` và `seed: 42` (10.310 / 206.209 khách hàng, tương ứng **1.603.093 dòng thô** sau khi ghép 5 bảng) để bảo đảm thời gian chạy dưới 5 phút và kết quả tái lập được.

## Cách chạy

1. Tải 5 tệp CSV ở mục *Nguồn dữ liệu* và đặt vào thư mục `data/raw/`.
2. Mở Terminal tại thư mục gốc kho mã, tạo môi trường ảo và cài đặt phụ thuộc:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Chạy toàn bộ quy trình:
```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

4. Hoặc chạy riêng từng giai đoạn theo thứ tự:
```bash
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

5. Chạy bộ kiểm thử tự động (không cần mạng, không cần dữ liệu trong `data/`):
```bash
pytest -q
```
*(Nếu PowerShell chưa nhận lệnh `pytest`, chạy `py -m pytest -q` hoặc `python -m pytest -q`.)*

## Cấu trúc thư mjc

```text
nhom05_instacart/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/                  # Dữ liệu gốc, CHỈ ĐỌC
|   |-- external/             # Bảng tra cứu ngoài (nếu có)
|   |-- interim/              # Dữ liệu trung gian sinh từ mã
|   `-- processed/            # Dữ liệu sạch dùng cho phân tích
|-- src/
|   `-- instacart/
|       |-- __init__.py       # Xuất 6 hàm công khai bắt buộc
|       |-- cau_hinh.py       # Đọc cau_hinh.yaml và kiểm tra khóa
|       |-- lop_co_so.py      # Lớp trừu tượng, ngoại lệ, kiểm tra bảng
|       |-- nap.py            # Lớp và hàm nạp, ghép 5 bảng CSV
|       |-- lam_sach.py       # Lớp và hàm làm sạch, thống kê lỗi
|       |-- phan_tich.py      # Lớp và hàm tổng hợp, lập tom_tat.json
|       `-- bieu_do.py        # Lớp và hàm vẽ 4 biểu đồ PNG
|-- tests/
|   |-- conftest.py
|   |-- du_lieu_mau/          # 5 tệp CSV nhỏ (< 1 KB) dùng cho kiểm thử
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # 4 biểu đồ PNG (dpi=150)
|   |-- bang/                 # 3 bảng CSV tổng hợp
|   |-- tom_tat.json          # Các số liệu chính (UTF-8)
|   `-- nhat_ky.log           # Nhật ký lần chạy gần nhất
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sách lớp

| Tên lớp | Tệp chứa nó | Trách nhiệm |
| :--- | :--- | :--- |
| `CauHinh` | `src/instacart/cau_hinh.py` | Đọc `cau_hinh.yaml`, kiểm tra khóa bắt buộc và đổi đường dẫn tương đối thành đường dẫn đầy đủ lúc chạy. |
| `LoiDuAn` | `src/instacart/lop_co_so.py` | Lớp ngoại lệ gốc cho mọi lỗi do chương trình chủ động phát ra. |
| `CauHinhError` | `src/instacart/lop_co_so.py` | Báo lỗi khi tệp cấu hình bị hỏng, thiếu khóa hoặc chứa giá trị không hợp lệ. |
| `ThieuTepError` | `src/instacart/lop_co_so.py` | Báo lỗi khi không tìm thấy hoặc không đọc được một tệp dữ liệu cần thiết. |
| `ThieuCotError` | `src/instacart/lop_co_so.py` | Báo lỗi khi bảng dữ liệu thiếu một hoặc nhiều cột bắt buộc. |
| `DuLieuRongError` | `src/instacart/lop_co_so.py` | Báo lỗi khi bảng rỗng hoặc không có ngành hàng nào đạt ngưỡng lượt mua tối thiểu. |
| `CotToanThieuError` | `src/instacart/lop_co_so.py` | Báo lỗi khi một cột bắt buộc chỉ gồm giá trị thiếu (`NaN`). |
| `MienGiaTriError` | `src/instacart/lop_co_so.py` | Báo lỗi khi có giá trị số nằm ngoài miền cho phép khai báo trong cấu hình. |
| `KiemTraBang` | `src/instacart/lop_co_so.py` | Kiểm tra đủ cột, dữ liệu không rỗng, không toàn thiếu và đúng miền giá trị trước khi xử lý. |
| `NguonDuLieu` | `src/instacart/lop_co_so.py` | Lớp trừu tượng (`ABC`) định nghĩa giao diện chung cho mọi nguồn dữ liệu đọc thành `DataFrame`. |
| `NguonCsv` | `src/instacart/nap.py` | Kế thừa `NguonDuLieu` để đọc một tệp CSV thành bảng `DataFrame` và ghi nhật ký kích thước. |
| `NguonSanPhamTrongDon` | `src/instacart/nap.py` | Kế thừa `NguonCsv` để đọc riêng bảng chi tiết sản phẩm trong đơn `order_products__prior.csv`. |
| `BoNap` | `src/instacart/nap.py` | Quản lý 5 nguồn CSV và ghép chúng thành một bảng Instacart duy nhất theo các cột khóa. |
| `LamSach` | `src/instacart/lam_sach.py` | Chuẩn hóa chữ, ép kiểu số, loại thiếu khóa chính, bỏ trùng và loại giá trị ngoài miền mà không sửa bảng đầu vào. |
| `ThongKeLamSach` | `src/instacart/lam_sach.py` | Đếm số ô/dòng lỗi đã được xử lý theo bốn nhóm: thiếu, trùng, sai kiểu và danh mục chưa chuẩn hóa. |
| `PhanTich` | `src/instacart/phan_tich.py` | Tổng hợp dữ liệu theo nhóm, dựng ma trận nhu cầu 7 × 24, tính hệ số biến thiên và trả lời câu hỏi phân tích. |
| `TomTat` | `src/instacart/phan_tich.py` | Lập và ghi tệp `ket_qua/tom_tat.json` mã hóa UTF-8 từ cấu hình và kết quả chạy. |
| `VeBieuDo` | `src/instacart/bieu_do.py` | Dựng và lưu 4 biểu đồ PNG ở độ phân giải từ 150 dpi trở lên từ bảng dữ liệu sạch. |
| `DieuPhoi` | `chay.py` | Điều phối từng giai đoạn hoặc toàn bộ quy trình và nối các bước qua tệp trung gian. |

## Quyết định làm sạch dữ liệu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| :--- | :--- | :--- |
| Giá trị thiếu ở khóa chính `order_id` hoặc `product_id` (10.310 dòng trên mẫu 5%, phát sinh từ các đơn `train`/`test` không có chi tiết trong `order_products__prior.csv`) | Loại bỏ các dòng thiếu `order_id` hoặc `product_id` (`dropna`). | Không thể gán đúng sản phẩm hoặc ngành hàng cho các dòng này; giữ lại sẽ làm sai lệch `so_dong`, `so_don` và tỷ lệ mua lại. |
| Giá trị thiếu ở `days_since_prior_order` | Giữ nguyên `NaN` trong bảng sạch, chỉ loại khi vẽ biểu đồ chu kỳ mua lại. | Đơn đầu tiên của mỗi khách (`order_number == 1`) vốn không có đơn trước; điền `0` hoặc trung bình sẽ bóp méo phân bố chu kỳ quay lại. |
| Bản ghi trùng lặp theo cặp `(order_id, product_id)` (0 dòng trên dữ liệu thật; có kiểm thử trên `du_lieu_mau/`) | Loại bản ghi trùng, giữ dòng đầu tiên (`keep="first"`). | Mỗi sản phẩm chỉ nên tính một lần trong một đơn để không đếm gấp đôi sản lượng. |
| Kiểu dữ liệu sai ở các cột số (0 ô trên dữ liệu thật; có kiểm thử trên `du_lieu_mau/`) | Ép kiểu bằng `pd.to_numeric(..., errors="coerce")`, sau đó loại dòng ngoài miền hợp lệ. | Ngăn chuỗi lỗi làm dừng chương trình và giúp thống kê chính xác số ô sai kiểu. |
| Danh mục chưa chuẩn hóa ở `eval_set`, `aisle`, `department` (0 ô trên dữ liệu thật; có kiểm thử trên `du_lieu_mau/`) | Gom khoảng trắng thừa (`re.sub(r"\s+", " ", ...)`), cắt hai đầu và chuyển chữ thường (`casefold()`). | Tránh tách một ngành hàng thành nhiều nhóm khi `groupby` do khác biệt chữ hoa hoặc khoảng trắng. |

## Kết quả chính

Kết quả trích từ `ket_qua/tom_tat.json` (mẫu 5% khách hàng, `seed = 42`, thời gian chạy **145.7 giây**):

- **Quy mô sau làm sạch:** **1.592.783** lượt mua sản phẩm / **157.899** đơn hàng (từ 1.603.093 dòng thô, đã loại 10.310 dòng thiếu `product_id`), đủ **21** ngành hàng.
- **Khung giờ cao điểm:** **Chủ nhật (`0`), lúc 14 giờ** với **28.623** sản phẩm, gấp **3,02 lần** mức trung bình theo khung giờ.
- **Biến động nhu cầu theo thứ:** ngành biến động nhất là **`meat seafood`** (hệ số biến thiên **0,2481**); ngành ổn định nhất là **`alcohol`** (hệ số biến thiên **0,1008**).
- **Tỷ lệ mua lại:** mức chung toàn sàn **58,68%** (`0.5868`); cao nhất là **`dairy eggs`** (**66,65%**, `0.6665`); thấp nhất là **`personal care`** (**32,53%**, `0.3253`).
- **Tệp đầu ra:** 4 biểu đồ (`h1_nhu_cau_theo_gio.png`, `h2_ty_le_mua_lai_theo_nganh.png`, `h3_bien_dong_theo_thu.png`, `h4_chu_ky_mua_lai.png`) và 3 bảng CSV (`b1_tong_hop_theo_nganh_hang.csv`, `b2_tong_hop_nganh_hang_theo_ke_hang.csv`, `b3_tong_hop_theo_ngay_va_gio.csv`).
- **Kiểm thử tự động:** `pytest -q` đạt **47/47** hàm kiểm thử trong 12,56 giây.

## Moi truong

- **Hệ điều hành đã chạy thử:** Windows (PowerShell trong Visual Studio Code).
- **Phiên bản Python:** `3.14.3`.
- **Thư viện chính:** xem `requirements.txt` (ghim phiên bản bằng `==`, gồm `pandas`, `numpy`, `matplotlib`, `PyYAML`, `pytest`).
