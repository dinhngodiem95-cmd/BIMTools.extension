# BIM Tools – pyRevit extension

Extension pyRevit cho Revit có nút **Xuất Excel**: xuất một hoặc nhiều bảng thống kê (Schedule) ra file Excel `.xlsx`.

![tab](https://img.shields.io/badge/pyRevit-extension-green) ![revit](https://img.shields.io/badge/Revit-2024-blue)

## Tính năng

- Chọn nhiều bảng thống kê cùng lúc. Bảng đang mở được tick sẵn.
- Mỗi bảng thống kê thành một sheet riêng, tên sheet lấy theo tên bảng (tự cắt còn 31 ký tự, bỏ ký tự không hợp lệ).
- Dòng tiêu đề cột in đậm có nền màu, cố định khi cuộn và có bộ lọc (AutoFilter).
- Ô chỉ chứa số được ghi thành số trong Excel nên tính toán được. Các ô khác giữ nguyên chữ như trong Revit.
- Cột bị ẩn trong Revit không được xuất.
- Phía trên mỗi sheet ghi tên dự án và thời gian xuất.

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
2. Bấm **BIM Tools → Thống kê → Xuất Excel**.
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
