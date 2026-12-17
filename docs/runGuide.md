## Load Extension vào browser (Hiện tại chỉ hỗ trợ cho Chrome)
1. mở Chrome, nhập `chrome://extensions/` vào địa chỉ tìm kiếm, và nhấn vào nút "Tải tiện ích đã giải nén" <br>
![anh1](/docs/anh1.png)
<br><br>

2. tìm chọn folder `safe-browse-extension` <br>
![anh2_1](/docs/anh2_1.png)
<br><br>

3. ra được như ri là ok <br>
![anh2_2](/docs/anh2_2.png)
<br><br>

<br><br>


## Hướng dẫn chạy local
1. Khởi chạy backend model <br>
```cmd
cd safe-browse-model
myvenv\Scripts\activate     # nếu myvenv chưa active
python -m uvicorn src.api_toxicText:app --host 127.0.0.1 --port 8000



python -m uvicorn src.api_toxicImage:app --host 127.0.0.1 --port 8001
```
<br>

2. (OPTIONAL) Có thể kiểm tra bằng http://127.0.0.1:8000/health, nếu ra JSON như trong ảnh thì backend model đang chạy<br>
![anhJson](/docs/anhJson.png)

Xong, chừ có thể browse web an toàn với SafeBrowse Extension
<br><br>