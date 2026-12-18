## Load Extension vào browser (Hiện tại chỉ hỗ trợ cho Chrome)
1. mở Chrome, nhập `chrome://extensions/` vào địa chỉ tìm kiếm, và nhấn vào nút "Tải tiện ích đã giải nén" <br>
![anh1](/docs/anh1.png)
<br><br>

2. tìm chọn folder `safe-browse-extension` <br>
![anh2_1](/docs/anh2_1.png)
<br><br>

3. ra được như ri là ok <br>
![anh2_2_new](/docs/anh2_2_new.png)
<br><br>

<br><br>


## Hướng dẫn chạy local
1. Terminal 1, khởi chạy backend model phân biệt ngôn từ<br>
```cmd
cd safe-browse-model
myvenv\Scripts\activate     # nếu myvenv chưa active
python -m uvicorn src.api_toxicText:app --host 127.0.0.1 --port 8000
```
> kiểm tra bằng http://127.0.0.1:8000/health, nếu ra JSON như trong ảnh thì OK
![anhJson_text](/docs/anhJson_text.png)

<br><br>

2. Terminal 2, khởi chạy backend model phân biệt hình ảnh<br>
```cmd
cd safe-browse-model
myvenv\Scripts\activate     # nếu myvenv chưa active
python -m uvicorn src.api_toxicImage:app --host 127.0.0.1 --port 8001
```
> kiểm tra bằng http://127.0.0.1:8001/health, nếu ra JSON như trong ảnh thì OK
![anhJson_image](/docs/anhJson_image.png)

<br><br>

tắt thì cứ `Ctrl + C` tại terminal