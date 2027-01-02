# BIM Tools – pyRevit extension

**Các nút:** Sheets: Rename Sheets, Views to Sheets, Update Scale · Modify: Swap Int/Ext · Selection: Select Host, Select Hosted · Schedules: Export Excel · Utilities: 3D from View, Color by Category, Tab Color by File.

Extension pyRevit cho Revit có nút **Export Excel**: xuất một hoặc nhiều bảng thống kê (Schedule) ra file Excel `.xlsx`.

![tab](https://img.shields.io/badge/pyRevit-extension-green) ![revit](https://img.shields.io/badge/Revit-2024-blue)

## Tính năng

- Chọn nhiều bảng thống kê cùng lúc. Bảng đang mở được tick sẵn.
- Mỗi bảng thống kê thành một sheet riêng, tên sheet lấy theo tên bảng (tự cắt còn 31 ký tự, bỏ ký tự không hợp lệ).
- Dòng tiêu đề cột in đậm có nền màu, cố định khi cuộn và có bộ lọc (AutoFilter).
- Ô chỉ chứa số được ghi thành số trong Excel nên tính toán được. Các ô khác giữ nguyên chữ như trong Revit.
- Cột bị ẩn trong Revit không được xuất.
- Phía trên mỗi sheet ghi tên dự án và thời gian xuất.

## Đổi tên & đánh số Sheet (BIM Tools → Sheets → Rename Sheets)

- Bảng liệt kê mọi Sheet, sắp theo số. Sheet đang chọn trong Project Browser được tick sẵn.
- **Đánh số thứ tự**: tiền tố, số bắt đầu, bước nhảy, số chữ số (01, 001...), hậu tố. Số đánh theo thứ tự các dòng đang tick; đổi thứ tự bằng nút **Lên / Xuống**.
- **Đổi tên**: tìm/thay thế (có hoặc không phân biệt hoa thường), thêm trước, thêm sau, IN HOA / chữ thường. Cũng có thể sửa tay ô "Tên mới".
- Xem trước số và tên mới. Báo lỗi khi trùng số (giữa các sheet đổi hoặc với sheet khác), tên trống hoặc có ký tự Revit không cho dùng; khi có lỗi thì không cho áp dụng.
- Đảo số giữa các sheet được (đổi qua số tạm trong cùng một lần). Tất cả nằm trong một Transaction nên Ctrl+Z một lần là hoàn tác.

## Tự cập nhật tỉ lệ và tiêu đề trong khung 2D (BIM Tools → Bản vẽ → Cập nhật tỉ lệ)

- Family annotation (vd Khung 2D) có thông số chữ **Instance** tên `TiLe` (hoặc `Ti_le`, `Tỉ lệ`) sẽ được ghi tỉ lệ của view chứa nó, dạng `1:50`.
- Thông số chữ `Tieu_de` được ghi **tên view**; trong tên view gõ `//` ở chỗ muốn xuống dòng (vd `CHI TIẾT CỬA // TẦNG 1`). Khung nào muốn giữ tiêu đề gõ tay: thêm thông số Yes/No `Tieu_de_tu_dong` vào family và bỏ tick cho khung đó.
- **Tự động**: khi pyRevit khởi động, `startup.py` đăng ký bộ cập nhật (IUpdater). Đổi Scale hoặc tên view, đặt khung mới hoặc copy khung sang view khác thì `TiLe` tự đổi theo.
- Nút **Cập nhật tỉ lệ**: quét toàn dự án, dùng cho các khung đặt từ trước khi cài bản này.
- Bộ cập nhật đăng ký ở chế độ tuỳ chọn, nên mở file ở máy không cài BIM Tools vẫn bình thường (chỉ không tự cập nhật).

## 3D from View (BIM Tools → Utilities → 3D from View)

- Thay cho Orient to View: đang mở mặt bằng / mặt cắt / mặt đứng (hoặc chọn các view đó trong Project Browser) → bấm nút → mở ngay view 3D `3D - <tên view>` có Section Box cắt đúng theo view.
- Mặt bằng: box theo vùng Crop (không bật Crop thì theo phạm vi đối tượng) và theo View Range; nhìn xiên từ góc Đông-Nam. Mặt cắt / mặt đứng: box theo Crop + Far Clip, nhìn thẳng như view gốc.
- Đang ở 3D hoặc sheet thì hiện danh sách view để chọn. Lần sau bấm lại với cùng view thì cập nhật view 3D cũ, không tạo thêm.

## Tô màu Category (BIM Tools → Utilities → Color by Category)

- Cửa sổ liệt kê các Category trong view, mỗi dòng có ô màu. Chọn **dải màu** (Mặc định, Pastel, Kiến trúc, Lạnh, Nóng, Tự tạo) rồi bấm **Áp dải màu cho tất cả**.
- Tự tạo dải: bấm ô màu trong dải để sửa, **+ / –** để thêm/bớt màu, rồi **Lưu dải hiện tại thành 'Tự tạo'** (nhớ cho lần sau).
- Thanh **Độ nhạt** (0–80 %) làm màu dịu hơn. Bấm ô màu của từng Category để chọn màu riêng (được nhớ).
- **Tô màu** / **Xóa màu đã tô**. Chỉ đổi Visibility/Graphics của view, không đổi vật liệu; view có View Template phải bỏ template trước.

## Yêu cầu

- Revit (đã thử trên Revit 2024)
- [pyRevit](https://github.com/pyrevitlabs/pyRevit) 4.8 trở lên (đã thử trên 7.0). Thư viện `xlsxwriter` có sẵn trong pyRevit, không cần cài thêm.

## Cài đặt

**Cách 1: dùng pyRevit CLI**

```
pyrevit extend ui BIMTools https://github.com/dinhngodiem95-cmd/BIMTools.extension.git
```

**Cách 2: cài thủ công**

1. Tải repo về (Code → Download ZIP) rồi giải nén.
2. Đổi tên thư mục thành `BIMTools.extension`.
3. Chép vào `%APPDATA%\pyRevit\Extensions\`.
4. Trong Revit bấm **pyRevit → Reload**. Tab **BIM Tools** sẽ xuất hiện.

## Sử dụng

1. Mở project có bảng thống kê.
2. Bấm **BIM Tools → Schedules → Export Excel**.
3. Tick các bảng cần xuất rồi bấm **Xuất Excel**.
4. Chọn nơi lưu file. Khi xuất xong, công cụ hỏi có mở file ngay không.

## Cấu trúc

```
BIM Tools.tab/
└── Thong Ke.panel/
    ├── bundle.yaml
    └── XuatExcel.pushbutton/
        ├── bundle.yaml
        ├── icon.png
        └── script.py
```
