## Quy tắc branch/push lên Github
- Branch Main đã được bảo vệ nên không thể push trực tiếp vào main, chỉ có thể pull request để các member review rồi sau đó mới gộp vào main

**Quy tắc đặt tên branch như sau:**
- **`feature/<branch-name>`**: Dành cho cập nhật tính năng mới.
  - _Example:_ `feature/login`, `feature/caregiver-schedule`
- **`bugfix/<branch-name>`**: Dành cho vá lỗi.
  - _Example:_ `bugfix/payment-retry`, `bugfix/session-expiry`
- **`refactor/<branch-name>`**: Dành cho việc sửa code cũ mà không thêm tính năng mới
  - _Example:_ `refactor/auth-middleware`

<br><br>


## Cách cập nhật branch main mới nhất từ GitHub về máy local của mình
```cmd
git checkout main
git fetch --all --prune
git pull origin main
```
<br><br>


## Các lệnh thông dụng khi làm việc với python venv
> Mục này không phải guide, không chạy từng bước, đây chỉ là tài liệu tham khảo

1. bật venv (nếu chưa bật) <br>
```cmd
myvenv\Scripts\activate 
```
<br>


2. tắt venv (sau khi xong việc) <br>
```cmd
deactivate
```
<br>


3. tải package riêng cho venv <br>
```cmd
python -m pip install <package>
```
<br>