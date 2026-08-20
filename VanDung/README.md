
---

# Module Nộp Bài Tập Trực Tuyến — API (FastAPI)

Hệ thống cung cấp API cho phép sinh viên nộp bài tập trực tuyến, giải quyết toàn diện các bài toán về: kiểm soát hạn nộp & trạng thái bài tập, giới hạn số lần nộp (tối đa 3 lần), chống trùng lặp file, ngăn chặn tấn công Path Traversal, ghi file an toàn theo chunk và rollback dữ liệu khi có sự cố.

---

## 1. Cấu trúc thư mục dự án

Dự án được phân tách layer rõ ràng, không viết logic trực tiếp trong router/endpoint, bám sát các yêu cầu tách hàm nghiệp vụ:

```text
assignment_submission/
├── app/
│   ├── main.py                  # Entrypoint khởi tạo FastAPI & exception handlers
│   ├── clock.py                 # Mock/Lấy thời gian hệ thống (phục vụ kiểm thử deadline)
│   ├── config.py                # Cấu hình hằng số (MAX_ATTEMPTS, CHUNK_SIZE, đường dẫn storage)
│   ├── data.py                  # Dữ liệu bài tập mẫu (Assignments Dataset)
│   ├── schemas.py                # Schema Pydantic cho Response thành công và chuẩn hóa lỗi
│   ├── exceptions.py             # Định nghĩa mã lỗi nghiệp vụ chuẩn hóa
│   ├── validators.py             # Hàm kiểm tra thông tin sinh viên (Regex student_id, chuẩn hóa họ tên)
│   ├── assignment_rules.py       # Hàm kiểm tra bài tập (Tồn tại, is_open, deadline)
│   ├── file_validators.py        # Hàm kiểm tra file (Tên file, đuôi file cho phép)
│   ├── file_naming.py            # Hàm sinh tên file an toàn (Chống trùng & Path Traversal)
│   ├── storage.py                # Hàm ghi file theo chunk, staging file tạm, commit & cleanup
│   ├── submissions_repository.py # Quản lý lịch sử nộp bài & kiểm tra số lần nộp (Attempt limit)
│   ├── service.py                # Service điều phối toàn bộ 10 bước xử lý
│   └── routers/
│       └── submissions.py        # Endpoint POST /submissions (nhận Form & File)
├── scripts/
│   └── demo_evidence.py          # Script chạy tự động kiểm thử toàn bộ 7 bẫy dữ liệu
├── tests/
│   └── test_submissions.py       # Bộ test case tự động (Pytest)
├── storage/                      # Thư mục lưu trữ vật lý
│   ├── staging/                  # Thư mục tạm trong quá trình stream chunk
│   └── submissions/              # Thư mục lưu trữ chính thức theo cấu trúc phân cấp
├── requirements.txt              # Danh sách thư viện phụ thuộc
├── TEST_CASES.md                 # Bảng đặc tả toàn bộ test case kiểm thử
├── TEST_EVIDENCE.txt             # Bằng chứng log chạy thực tế qua API
└── README.md                     # Hướng dẫn chi tiết

```

---

## 2. Cài đặt và Chạy hệ thống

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
# Chạy toàn bộ 12 test cases với pytest
pytest tests/ -v

# Chạy kịch bản demo và xuất bằng chứng 7 bẫy dữ liệu
python scripts/demo_evidence.py

```

---

## 3. Xử lý 7 bẫy dữ liệu (Data Traps Mitigation)

| Bẫy | Mô tả kịch bản | Cách xử lý & Mã phản hồi |
| --- | --- | --- |
| **Bẫy 1** | Bài tập không tồn tại (`assignment_id = 999`) | Trả về `404 Not Found`, mã `ASSIGNMENT_NOT_FOUND`. |
| **Bẫy 2** | Bài tập đã đóng hoặc quá hạn nộp | Trả về `409 Conflict`, mã `ASSIGNMENT_CLOSED` hoặc `DEADLINE_PASSED`. |
| **Bẫy 3** | Sinh viên nộp lần thứ 4 (Vượt quá 3 lần) | Trả về `409 Conflict`, mã `MAX_ATTEMPTS_REACHED`. Dừng ngay từ memory, **tuyệt đối không lưu/đọc file**. |
| **Bẫy 4** | File chứa đường dẫn độc hại (`../../main.py`) | Không dùng tên gốc để lưu; sinh tên định dạng `{student_id}_assignment_{id}_attempt_{n}_{uuid}{ext}`. |
| **Bẫy 5** | File sai phần mở rộng hoặc file rỗng | Trả về `400 Bad Request`, mã `INVALID_EXTENSION` hoặc `EMPTY_FILE`. |
| **Bẫy 6** | File vượt dung lượng cho phép | Stream theo chunk, hủy stream và xóa file `.tmp` ngay lập tức nếu vượt ngưỡng. Trả về `400 Bad Request`. |
| **Bẫy 7** | Lỗi I/O / Đầy đĩa trong khi lưu file | Xóa sạch file tạm, không tăng attempt/lưu bản ghi submission. Trả về `500 Internal Server Error`. |

---

## 4. Hướng dẫn gọi API & Mẫu Dữ liệu

### Endpoint

* **URL:** `POST /submissions`
* **Content-Type:** `multipart/form-data`

### Ví dụ gọi qua cURL

```bash
curl -X POST http://localhost:8000/submissions \
  -F "student_id=SV000123" \
  -F "student_name=Nguyen Van A" \
  -F "assignment_id=1" \
  -F "note=Bai lam Mini Project" \
  -F "submission_file=@fastapi-project.zip"

```

### Phản hồi thành công (`201 Created`)

```json
{
  "success": true,
  "message": "Submission uploaded successfully",
  "data": {
    "student_id": "SV000123",
    "assignment_id": 1,
    "attempt": 1,
    "original_filename": "fastapi-project.zip",
    "stored_filename": "SV000123_assignment_1_attempt_1_a81c.zip",
    "file_size": 125820,
    "submitted_at": "2026-08-10T20:30:00"
  }
}

```

### Phản hồi thất bại chuẩn hóa

```json
{
  "success": false,
  "error": {
    "code": "ASSIGNMENT_CLOSED",
    "message": "Bài tập đã đóng hoặc hết hạn nộp."
  }
}

```

---

## 5. Hướng dẫn chụp ảnh kiểm thử (Swagger UI / Postman)

Để hoàn thiện yêu cầu nộp file ảnh kiểm thử:

1. Chạy server bằng lệnh `uvicorn app.main:app --reload`.
2. Truy cập vào `http://localhost:8000/docs`.
3. Mở endpoint `POST /submissions`, nhấn **Try it out** và lần lượt thực hiện các case:
* **Case Thành công:** `student_id = SV000123`, `assignment_id = 1`, đính kèm file `.zip` $\le 20\text{ MB}$.
* **Case Bẫy 1:** `assignment_id = 999` $\rightarrow$ Chụp màn hình kết quả `404`.
* **Case Bẫy 2:** `assignment_id = 2` $\rightarrow$ Chụp màn hình kết quả `409`.
* **Case Bẫy 3:** Nộp liên tiếp 4 lần cùng 1 mã sinh viên $\rightarrow$ Chụp màn hình lần 4 trả `409`.
* **Case Bẫy 4/5:** Đính kèm file `.rar` hoặc tên `../../main.py` $\rightarrow$ Chụp kết quả `400`.


4. Lưu các ảnh chụp màn hình vào thư mục `docs/images/` hoặc đính kèm khi nộp bài.

---

## 6. Lưu ý triển khai Production

* **Cơ sở dữ liệu:** Chuyển đổi `InMemorySubmissionsRepository` và dict `assignments` sang cơ sở dữ liệu quan hệ (PostgreSQL / MySQL) thông qua SQLAlchemy ORM.
* **Concurrency Control:** Sử dụng Database Transaction kết hợp khóa dòng (`SELECT FOR UPDATE`) hoặc Unique Constraint trên `(student_id, assignment_id, attempt)` để ngăn chặn triệt để Race Condition khi sinh viên spam submit đồng thời.
* **Xác thực người dùng:** Tích hợp JWT Middleware để đảm bảo `student_id` trong Form bắt buộc phải trùng khớp với `sub` (Subject ID) trong Access Token.
* **Storage Mount:** Đảm bảo thư mục `storage/staging` và `storage/submissions` nằm trên cùng một ổ đĩa/volume vật lý để thao tác `shutil.move` được thực hiện tức thì dưới dạng Atomic Rename.