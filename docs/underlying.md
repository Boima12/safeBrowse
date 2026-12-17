# Cách SafeBrowse Extension giao tiếp với 2 Model AI

Khi bạn lướt web, extension **SafeBrowse** sẽ tự động đọc chữ và ảnh trên trang, gửi về 2 mô hình AI chạy trên máy bạn để kiểm tra, rồi làm mờ những nội dung độc hại.

---

## 1. Luồng hoạt động chung

```mermaid
flowchart LR
    Web["Trang web"] --> CS["content.js<br/>(Đọc chữ & ảnh trên trang)"]
    CS --> BG["background.js<br/>(Cầu nối trung gian)"]
    BG -->|"Chữ (cổng 8000)"| TextAI["Model lọc chữ<br/>(toxicTextFilter)"]
    BG -->|"Ảnh (cổng 8001)"| ImgAI["Model lọc ảnh<br/>(toxicImageFilter)"]
    TextAI -->|"Nên che hay không?"| BG
    ImgAI -->|"Nên che hay không?"| BG
    BG --> CS
    CS -->|"Làm mờ nếu độc hại"| Web
```

**Vì sao cần `background.js` làm cầu nối?**  
Trình duyệt không cho trang web gọi trực tiếp API chạy trên máy cá nhân (`127.0.0.1`) hoặc tự tải ảnh từ trang khác để gửi đi. Vì vậy, `content.js` chỉ thu thập nội dung và nhờ `background.js` gửi sang 2 API rồi nhận kết quả trả về.

---

## 2. Cách xử lý Văn bản (Text)

1. **Thu thập chữ:** `content.js` quét các thẻ chữ (`p`, `span`, `h1`, `h2`, `h3`) chưa từng kiểm tra và gom tối đa **32 đoạn mỗi lần** để gửi nhanh hơn.
2. **Gửi cho Model chữ:** `background.js` gửi danh sách chữ sang `http://127.0.0.1:8000/predict`.
3. **Model quyết định:** Model phân loại từng đoạn vào 3 nhóm:
   - `CLEAN` (an toàn)
   - `OFFENSIVE` (xúc phạm)
   - `HATE` (thù ghét)

   Nếu kết quả **không phải `CLEAN`** và mức độ độc hại từ **50% trở lên**, model trả về `should_blur = true`.
4. **Che mờ:** `content.js` làm mờ đoạn chữ đó (`blur 6px`).

---

## 3. Cách xử lý Hình ảnh (Image)

1. **Thu thập ảnh:** `content.js` quét các thẻ `<img>` đã tải xong và có kích thước từ **48×48 pixel trở lên** (bỏ qua icon nhỏ).
2. **Tải và gửi ảnh:** `background.js` kiểm tra bộ nhớ tạm (cache) xem ảnh này đã chấm điểm trước đó chưa:
   - Nếu có rồi → trả kết quả ngay.
   - Nếu chưa → tải ảnh về, chuyển sang JPEG nếu cần (ví dụ ảnh AVIF/GIF), rồi gửi sang `http://127.0.0.1:8001/predict`.
3. **Model quyết định:** Model MobileNetV2 phân loại ảnh vào 4 nhóm:
   - `Safe` (an toàn)
   - `Sensitive` (nhạy cảm)
   - `Violence` (bạo lực)
   - `Gore` (máu me, ghê rợn)

   Nếu nhãn có xác suất cao nhất **không phải `Safe`**, model trả về `should_blur = true`.
4. **Che mờ:** `content.js` làm mờ ảnh đó (`blur 18px`).

---

## 4. Khi trang web tải thêm nội dung mới

Khi bạn cuộn trang (ví dụ Facebook, Reddit, trang tin tức), `content.js` tự động phát hiện chữ hoặc ảnh mới xuất hiện và lặp lại 2 quy trình trên mà không cần tải lại trang.

---

## 5. Tóm tắt nhanh

| Nội dung | Cổng API | Các nhãn | Khi nào bị làm mờ? | Mức độ mờ |
| :--- | :--- | :--- | :--- | :--- |
| **Văn bản** | `8000` | `CLEAN`, `OFFENSIVE`, `HATE` | Không phải `CLEAN` và độ độc hại >= 50% | `blur(6px)` |
| **Hình ảnh** | `8001` | `Safe`, `Sensitive`, `Violence`, `Gore` | Nhãn dự đoán khác `Safe` | `blur(18px)` |

> **Lưu ý:** Hai API chạy độc lập. Nếu bạn chỉ bật 1 trong 2 API (hoặc API gặp lỗi), trang web vẫn hiển thị bình thường chứ không bị treo.
