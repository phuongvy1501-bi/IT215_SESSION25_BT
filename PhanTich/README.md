
---

# Hệ Thống Quản Lý Hồ Sơ Tuyển Dụng — API Lưu CV & Ảnh Đại Diện

Hệ thống API xây dựng bằng FastAPI cho phép tiếp nhận hồ sơ ứng tuyển trực tuyến. Giải pháp cốt lõi kết hợp giữa **Ghi file theo từng khối (Chunking)** và **Cơ chế Staging + Commit (Lưu tạm rồi chuyển chính thức)** nhằm đáp ứng quy mô 5.000 hồ sơ/tháng, tối ưu RAM khi có nhiều request đồng thời, đảm bảo tính nguyên tử (Atomicity) và ngăn chặn triệt để file rác.

---

## 1. Cấu trúc thư mục dự án

```text
recruitment_app/
├── app/
│   ├── main.py               # Khởi tạo FastAPI app, cấu hình Middleware & Exception Handlers
│   ├── config.py             # Hằng số cấu hình (dung lượng MAX_SIZE, CHUNK_SIZE, đường dẫn storage)
│   ├── schemas.py            # Pydantic Schemas chuẩn hóa Response thành công & Báo lỗi
│   ├── exceptions.py          # Định nghĩa custom exceptions nghiệp vụ (tách biệt HTTP layer)
│   ├── validators.py          # Kiểm tra thông tin Form (Email, Phone) & File (Extension + Magic Number)
│   ├── storage.py             # Logic stream chunk, tạo staging session, commit & rollback an toàn
│   ├── db.py                  # Kho lưu trữ hồ sơ (Repository mô phỏng / SQLAlchemy ORM)
│   ├── service.py             # Service điều phối toàn bộ 9 bước trong luồng xử lý hồ sơ
│   └── routers/
│       └── applications.py    # Endpoint POST /applications nhận Multipart Form Data
├── storage/                   # Thư mục lưu trữ tệp vật lý
│   ├── staging/               # Thư mục lưu tạm theo UUID session trong lúc upload
│   └── applications/          # Thư mục lưu trữ hồ sơ chính thức (storage/applications/{app_id}/)
├── tests/
│   └── test_applications.py   # Bộ kiểm thử tự động 4 test cases (Pytest)
├── requirements.txt           # Danh sách thư viện phụ thuộc
├── TEST_CASES.md              # Bảng đặc tả các trường hợp kiểm thử
└── README.md                  # Tài liệu hướng dẫn hệ thống

```

---

## 2. Cài đặt & Chạy ứng dụng

### Cài đặt môi trường

```bash
# Cài đặt các thư viện cần thiết
pip install -r requirements.txt

```

### Khởi chạy Server

```bash
uvicorn app.main:app --reload

```

* **Swagger UI Documentation:** `http://localhost:8000/docs`
* **ReDoc:** `http://localhost:8000/redoc`

### Chạy kiểm thử tự động

```bash
# Chạy toàn bộ test suite với pytest
pytest tests/ -v

```

---

## 3. Cơ chế giải quyết 5 bẫy dữ liệu (Data Traps)

| Bẫy dữ liệu | Kịch bản phát sinh | Giải pháp xử lý |
| --- | --- | --- |
| **Bẫy 1: 100 người upload đồng thời** | 100 người đồng thời gửi CV 10 MB. Nếu dùng `read()`, RAM sẽ ngốn $\approx 1.3\text{ GB}$. | Sử dụng `upload_file.read(CHUNK_SIZE=1MB)`. Mỗi request chỉ chiếm tối đa $1\text{ MB}$ RAM tại một thời điểm $\rightarrow$ Tổng RAM chỉ tiêu tốn $\approx 100\text{ MB}$. |
| **Bẫy 2: File vượt kích thước** | File gửi lên vượt quá $10\text{ MB}$ (CV) hoặc $3\text{ MB}$ (Avatar). | Đếm byte lũy kế trong vòng lặp đọc chunk; ngắt stream và xóa file `.tmp` ngay lập tức khi vượt ngưỡng. Trả về `413 Payload Too Large`. |
| **Bẫy 3: Upload 2 file nhưng file thứ 2 lỗi** | CV lưu thành công nhưng Avatar bị lỗi (hỏng, vượt size, sai định dạng). | Toàn bộ 2 file được ghi vào `storage/staging/{uuid}/`. Khối `try...finally` đảm bảo nếu file 2 lỗi, toàn bộ thư mục tạm (gồm cả CV) bị xóa sạch và không ghi DB. |
| **Bẫy 4: Trùng tên file (`CV.pdf`)** | Nhiều ứng viên cùng upload file tên `CV.pdf`. | Tổ chức lưu trữ theo thư mục UUID riêng biệt cho từng hồ sơ (`storage/applications/{app_id}/cv.pdf`), loại bỏ hoàn toàn rủi ro ghi đè file. |
| **Bẫy 5: Giả mạo phần mở rộng (`malware.exe` $\rightarrow$ `resume.pdf`)** | File thực thi độc hại được đổi đuôi thành `.pdf` hoặc `.png`. | Kiểm tra chữ ký nhị phân đầu file (**Magic Number**) ở chunk đầu tiên (`%PDF-`, `PK\x03\x04`, `\xFF\xD8\xFF`, `\x89PNG`). Chặn ngay với mã `415 Unsupported Media Type`. |

---

## 4. Hướng dẫn gọi API

### Endpoint

* **URL:** `POST /applications`
* **Content-Type:** `multipart/form-data`

### Ví dụ gọi qua cURL

```bash
curl -X POST http://localhost:8000/applications \
  -F "full_name=Nguyen Van A" \
  -F "email=vana@example.com" \
  -F "phone=0912345678" \
  -F "position=Backend Developer" \
  -F "cv_file=@resume.pdf" \
  -F "avatar_file=@avatar.png"

```

### Phản hồi thành công (`201 Created`)

```json
{
  "success": true,
  "message": "Application submitted successfully",
  "data": {
    "application_id": "b3e94cf1-8d2a-4a67-9c8e-2e4b6c8a0f12",
    "email": "vana@example.com",
    "position": "Backend Developer",
    "cv_url": "/storage/applications/b3e94cf1-8d2a-4a67-9c8e-2e4b6c8a0f12/cv.pdf",
    "avatar_url": "/storage/applications/b3e94cf1-8d2a-4a67-9c8e-2e4b6c8a0f12/avatar.png"
  }
}

```

### Phản hồi lỗi chuẩn hóa

```json
{
  "success": false,
  "error": {
    "code": "INVALID_FILE_TYPE",
    "message": "Nội dung file không đúng với định dạng khai báo (Magic Number mismatch)."
  }
}

```

---

## 5. Chi tiết 4 kịch bản kiểm thử (Test Cases)

* **Case 1 (Happy Path):** Nộp hồ sơ hợp lệ (CV PDF $5\text{ MB}$, Avatar PNG $1\text{ MB}$, email chưa trùng).
* *Kết quả:* Trả về `201 Created`, 2 file nằm trong `storage/applications/{app_id}/`, staging sạch sẽ, DB có 1 bản ghi.


* **Case 2 (Rollback & Magic Number Mismatch - Bẫy 3 & 5):** CV hợp lệ, Avatar là file `.exe` đổi tên thành `.png`.
* *Kết quả:* Trả về `415 Unsupported Media Type`, file CV trong staging bị xóa sạch, không tạo thư mục chính thức, không ghi DB.


* **Case 3 (Ngắt sớm khi file quá lớn - Bẫy 2):** CV dung lượng $12\text{ MB}$ (vượt hạn mức $10\text{ MB}$).
* *Kết quả:* Trả về `413 Payload Too Large`, luồng đọc ngắt ngay khi vượt $10\text{ MB}$, file tạm bị hủy lập tức.


* **Case 4 (Chặn trùng lặp hồ sơ - Nghiệp vụ):** Ứng viên nộp lần thứ 2 với cùng cặp `(email, position)`.
* *Kết quả:* Trả về `409 Conflict`, hệ thống dừng ngay từ bước kiểm tra dữ liệu, không đọc/ghi file lên đĩa.



---

## 6. Ghi chú khi đưa vào Production

* **Cơ sở dữ liệu & Race Condition:** Thay `InMemoryApplicationRepository` bằng PostgreSQL/MySQL qua SQLAlchemy ORM với ràng buộc duy nhất `UniqueConstraint("email", "position")` để xử lý triệt để tranh chấp khi ứng viên click submit nhiều lần cùng lúc.
* **Bảo mật chuyên sâu:** Tích hợp engine quét mã độc (như ClamAV daemon) trong quy trình kiểm tra file tại staging trước khi commit.
* **Tối ưu Filesystem I/O:** Cấu hình thư mục `storage/staging` và `storage/applications` trên cùng một volume/partition đĩa vật lý để thao tác `shutil.move()` là Atomic Rename, không gây tốn I/O copy dữ liệu.
* **Dọn dẹp Staging mồ côi:** Thiết lập một Cron Job hoặc Celery Periodic Task chạy định kỳ (mỗi 1 giờ) để dọn các thư mục tạm trong `storage/staging/` có thời gian tạo $> 30\text{ phút}$ (phòng trường hợp máy chủ bị mất điện/kill process đột ngột).