# TỪ ĐIỂN DỮ LIỆU – INSTACART

## 1. Giới thiệu

Bộ dữ liệu Instacart mô tả lịch sử đặt hàng trực tuyến của khách hàng, bao gồm thông tin đơn hàng, sản phẩm, danh mục ngành hàng và các sản phẩm được thêm vào từng đơn hàng.

Dự án sử dụng 5 bảng dữ liệu:

| Bảng | Mô tả |
|---|---|
| `orders` | Thông tin các đơn hàng |
| `order_products` | Sản phẩm thuộc từng đơn hàng |
| `products` | Thông tin sản phẩm |
| `aisles` | Danh mục ngành hàng nhỏ |
| `departments` | Danh mục ngành hàng lớn |

## 2. Bảng `orders`

Mô tả thông tin các đơn hàng của khách hàng.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `order_id` | int64 | Mã định danh đơn hàng | Mã | Số nguyên dương |
| `user_id` | int64 | Mã định danh khách hàng | Mã | Số nguyên dương |
| `eval_set` | object | Phân loại tập dữ liệu của đơn hàng | Không có | `prior`, `train`, `test` |
| `order_number` | int64 | Số thứ tự đơn hàng của khách hàng | Đơn hàng | Từ 1 trở lên |
| `order_dow` | int64 | Ngày trong tuần khách hàng đặt hàng | Ngày | 0–6 |
| `order_hour_of_day` | int64 | Giờ trong ngày khách hàng đặt hàng | Giờ | 0–23 |
| `days_since_prior_order` | int64 | Số ngày kể từ đơn hàng trước đó | Ngày | 0–30 hoặc thiếu |

**Ghi chú:**
- `order_dow`: 0 là Chủ nhật, 1 là Thứ hai, ..., 6 là Thứ bảy.
- `days_since_prior_order` bị thiếu ở đơn hàng đầu tiên của khách hàng do không có đơn hàng trước đó.

## 3. Bảng `order_products`

Mô tả các sản phẩm được thêm vào từng đơn hàng.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `order_id` | int64 | Mã định danh đơn hàng | Mã | Số nguyên dương |
| `product_id` | int64 | Mã định danh sản phẩm | Mã | Số nguyên dương |
| `add_to_cart_order` | int64 | Thứ tự sản phẩm được thêm vào giỏ hàng | Vị trí | Từ 1 trở lên |
| `reordered` | int64 | Cho biết sản phẩm đã từng được khách hàng mua trước đó hay chưa | Không có | 0 hoặc 1 |

**Ghi chú:**
- `reordered = 0`: Sản phẩm chưa được khách hàng mua trước đó.
- `reordered = 1`: Sản phẩm đã từng được khách hàng mua trước đó.

## 4. Bảng `products`

Mô tả thông tin các sản phẩm trong hệ thống.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `product_id` | int64 | Mã định danh sản phẩm | Mã | Số nguyên dương |
| `product_name` | object | Tên sản phẩm | Không có | Chuỗi ký tự |
| `aisle_id` | int64 | Mã danh mục ngành hàng nhỏ | Mã | Số nguyên dương |
| `department_id` | int64 | Mã danh mục ngành hàng lớn | Mã | Số nguyên dương |

## 5. Bảng `aisles`

Mô tả các danh mục ngành hàng nhỏ của sản phẩm.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `aisle_id` | int64 | Mã định danh ngành hàng nhỏ | Mã | Số nguyên dương |
| `aisle` | object | Tên ngành hàng nhỏ | Không có | Chuỗi ký tự |

## 6. Bảng `departments`

Mô tả các danh mục ngành hàng lớn của sản phẩm.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `department_id` | int64 | Mã định danh ngành hàng lớn | Mã | Số nguyên dương |
| `department` | object | Tên ngành hàng lớn | Không có | Chuỗi ký tự |

## 7. Quan hệ giữa các bảng

Các bảng được liên kết thông qua những cột khóa sau:

| Bảng nguồn | Cột liên kết | Bảng đích | Cột liên kết |
|---|---|---|---|
| `orders` | `order_id` | `order_products` | `order_id` |
| `order_products` | `product_id` | `products` | `product_id` |
| `products` | `aisle_id` | `aisles` | `aisle_id` |
| `products` | `department_id` | `departments` | `department_id` |

Sơ đồ quan hệ:

```text
orders
   |
   | order_id
   |
order_products
   |
   | product_id
   |
products
   |              |
   | aisle_id     | department_id
   |              |
aisles        departments
```

## 8. Quy ước dữ liệu

- Các cột có hậu tố `_id` là mã định danh, không phải đại lượng đo lường.
- Các cột biểu diễn số lượng, thứ tự và thời gian được lưu dưới dạng số nguyên.
- Các cột phân loại và tên gọi được lưu dưới dạng chuỗi ký tự.
- Giá trị thiếu trong `days_since_prior_order` là trường hợp hợp lệ đối với đơn hàng đầu tiên.
- Miền giá trị được sử dụng làm căn cứ kiểm tra và phát hiện dữ liệu bất thường trong quá trình khảo sát, làm sạch dữ liệu.