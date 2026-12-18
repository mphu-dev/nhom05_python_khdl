# Cach lay du lieu goc (Instacart Market Basket Analysis)

Bo du lieu goc trong `data/raw/` vuot qua gioi han 200 MB khi dong goi nop bai, vi vay duoc thay bang tep nay theo yeu cau muc 7 cua de an.

## 1. Nguon va duong dan tai

- **Ten bo du lieu:** Instacart Market Basket Analysis (Kaggle)
- **Duong dan tai:** https://www.kaggle.com/datasets/psparks/instacart-market-basket-analysis
- **Giay phep:** Tham khao trang Kaggle cua bo du lieu (su dung cho muc dich hoc tap, nghien cuu phi thuong mai).
- **Luu y:** Can dang nhap tai khoan Kaggle de tai ve.

## 2. Cac buoc tai va dat du lieu

### Cach 1 — Tai bang trinh duyet
1. Mo duong dan Kaggle o muc 1 va dang nhap.
2. Nhan **Download** de tai tep nen `.zip` va giai nen.
3. Chep dung **5 tep CSV** sau vao thu muc `data/raw/` (giu nguyen ten, khong mo va luu lai bang Excel):
   - `orders.csv`
   - `order_products__prior.csv`
   - `products.csv`
   - `aisles.csv`
   - `departments.csv`

### Cach 2 — Tai bang Kaggle CLI (tuy chon)
```bash
kaggle datasets download -d psparks/instacart-market-basket-analysis -p data/raw --unzip
```
*(Khong bat buoc giu `order_products__train.csv` neu chuong trinh khong dung toi.)*

## 3. Danh sach tep, kich thuoc va ma bam SHA-256

> Dien kich thuoc that va ma bam SHA-256 lay tu lenh o muc 4 tren may cua nhom truoc khi nen nop bai.

| Ten tep | Duong dan dich | So dong (da ghi nhan trong `nhat_ky.log`) | Kich thuoc | SHA-256 |
| :--- | :--- | ---: | :--- | :--- |
| `orders.csv` | `data/raw/orders.csv` | 3.421.083 | `[dien_kich_thuoc]` | `[dien_sha256]` |
| `order_products__prior.csv` | `data/raw/order_products__prior.csv` | 32.434.489 | `[dien_kich_thuoc]` | `[dien_sha256]` |
| `products.csv` | `data/raw/products.csv` | 49.688 | `[dien_kich_thuoc]` | `[dien_sha256]` |
| `aisles.csv` | `data/raw/aisles.csv` | 134 | `[dien_kich_thuoc]` | `[dien_sha256]` |
| `departments.csv` | `data/raw/departments.csv` | 21 | `[dien_kich_thuoc]` | `[dien_sha256]` |

## 4. Lenh tinh nhanh kich thuoc va SHA-256 de dien vao bang tren

Chay tai thu muc goc du an (`p3/`):

**Windows (PowerShell):**
```powershell
Get-ChildItem data\raw\*.csv | ForEach-Object {
    $h = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
    "{0} | {1:N0} bytes ({2:N2} MB) | {3}" -f $_.Name, $_.Length, ($_.Length / 1MB), $h
}
```

**macOS / Linux:**
```bash
for f in data/raw/*.csv; do
    echo "$(basename "$f") | $(wc -c < "$f") bytes | $(sha256sum "$f" | awk '{print $1}')"
done
```

## 5. Kiem tra sau khi tai

Sau khi dat du 5 tep vao `data/raw/` va doi chieu ma SHA-256 voi bang tren, chay:
```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```
Chuong trinh se thoat voi ma `0` va sinh lai day du `data/interim/`, `data/processed/` va `ket_qua/`.
