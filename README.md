# Models phân biệt nội dung không lành mạnh và Extension làm mờ
> **Tất cả những gì viết trong file này người viết, AI không chỉnh sửa file này**

<br><br>


## (Quan trọng) Setup lần đầu sau khi clone:
1. Tải các requirements cho venv của model (khuyên dùng wifi đừng dùng 3G/4G/5G)
```cmd
cd safe-browse-model
myvenv\Scripts\activate
python -m pip install -r requirements.txt
```
<br><br>

2. Giải nén `data.zip` và bỏ vào `safe-browse-model` như hình ảnh
> file `data.zip` chỉ lưu hành nội bộ!
![setup1.png](/docs/setup1.png)
![setup2.png](/docs/setup2.png)
<br><br>

3. `chạy safe-browse-model\checkProject.ipynb` kiểm tra <br>
[checkProject.ipynb](safe-browse-model\checkProject.ipynb)
(bấm "Open in notebook editor" nếu hiển thị xml)
<br><br>


## Project file structure (file chính)

```text
safe-browse-model/
├── textFilterModel.ipynb          # file .ipynb trọn bộ để build model phân biệt ngôn từ
├── imageFilterModel.ipynb         # file .ipynb trọn bộ để build model phân biệt hình ảnh
├── imageDataProcess.ipynb         # file .ipynb trọn bộ để xây dựng image_manifest.csv từ thư mục raw
└── data/
    └── image_filter/
        ├── image_manifest.csv
        └── raw/
```
<br><br>


## Đọc các file tài liệu liên quan:
| File tài liệu | Mô tả |
| :--- | :--- |
| [runGuide.md](docs/runGuide.md) | File hướng dẫn chạy |
| [contributeGuide.md](docs/contributeGuide.md) | Đọc file này trước khi bắt tay vào làm code (or vibe) |
| [underlying.md](docs/underlying.md) | Cách extension giao tiếp với backend models (AI viết) |

<br><br>