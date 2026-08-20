
---

# Phần A. Báo cáo phân tích và thiết kế giải pháp

### Module nộp bài tập trực tuyến

---

## A1. Phân tích Input/Output

**Bảng dữ liệu đầu vào (Input Analysis)**

| Thành phần | Dữ liệu | Kiểu dữ liệu | Bắt buộc | Quy tắc kiểm tra |
| --- | --- | --- | --- | --- |
| Sinh viên | `student_id` | String (Form) | Có | Không rỗng; đúng Regex `^SV\d{6}$` (Ví dụ: `SV000123`) |
| Sinh viên | `student_name` | String (Form) | Có | Không rỗng sau khi loại bỏ khoảng trắng thừa |
| Bài tập | `assignment_id` | Integer (Form) | Có | Phải tồn tại trong hệ thống |
| Bài tập | *(ngầm định)* | — | — | `is_open == True` và thời gian hiện tại $\le$ `deadline` |
| Ghi chú | `note` | String (Form) | Không | Cho phép để trống |
| File | `submission_file` | UploadFile (File) | Có | Phải có tên; $\ge 1$ byte; đuôi file $\in$ `allowed_extensions`; dung lượng $\le$ `max_size_mb` |
| Lịch sử | *(ngầm định)* | — | — | Số lần đã nộp thành công của `(student_id, assignment_id)` $< 3$ |

**Input của API**

* `POST /submissions`
* `Content-Type: multipart/form-data`

**Output thành công (`200 OK` / `201 Created`)**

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

**Output khi dữ liệu không hợp lệ & Bảng mã lỗi HTTP**

```json
{
  "success": false,
  "error": {
    "code": "ASSIGNMENT_CLOSED",
    "message": "Bài tập đã đóng hoặc hết hạn nộp."
  }
}

```

| Tình huống lỗi / Bẫy dữ liệu | Mã HTTP | Mã lỗi (`code`) |
| --- | --- | --- |
| `student_id` sai định dạng / `student_name` rỗng | `400 Bad Request` | `INVALID_STUDENT_DATA` |
| File rỗng, không tên, sai định dạng, vượt dung lượng (Bẫy 5, 6) | `400 Bad Request` | `INVALID_FILE` / `FILE_TOO_LARGE` |
| Bài tập không tồn tại (Bẫy 1) | `404 Not Found` | `ASSIGNMENT_NOT_FOUND` |
| Bài tập đã đóng / Quá hạn nộp (Bẫy 2) | `409 Conflict` | `ASSIGNMENT_CLOSED` |
| Sinh viên nộp vượt quá 3 lần (Bẫy 3) | `409 Conflict` | `MAX_ATTEMPTS_EXCEEDED` |
| Lỗi I/O trong quá trình ghi đĩa (Bẫy 7) | `500 Internal Error` | `FILE_WRITE_ERROR` |

---

## A2. Đề xuất giải pháp

* **Tách biệt Form Data và File:** Nhận `student_id`, `student_name`, `assignment_id`, `note` qua `Form(...)` và `submission_file` qua `UploadFile = File(...)`.
* **Quy tắc Fail-fast (Kiểm tra rẻ trước, tốn kém sau):**
* Validate regex và trim chuỗi thông tin sinh viên ngay trên bộ nhớ.
* Tra cứu `assignment_id`, kiểm tra `is_open`, `deadline` và đếm số lần nộp hiện tại ($< 3$). Nếu vi phạm $\rightarrow$ dừng và trả mã `404` / `409` ngay, **tuyệt đối không đọc file lên đĩa hay RAM**.


* **Xử lý an toàn file và ngăn Path Traversal (Bẫy 4):**
* Chỉ trích xuất đuôi mở rộng (`ext`) hợp lệ từ `submission_file.filename`.
* Tên file lưu trữ được sinh tự động: `{student_id}_assignment_{id}_attempt_{n}_{token_hex}{ext}`. Không dùng trực tiếp tên người dùng gửi lên để tránh ghi đè hệ thống (`../../main.py`).


* **Cơ chế ghi an toàn bằng Chunk & Staging File (Bẫy 6 & 7):**
* Không đọc toàn bộ file vào RAM (`await file.read()` toàn bộ). Đọc theo từng chunk ($64\text{ KB} - 1\text{ MB}$) và ghi vào một file tạm (`.tmp`).
* Theo dõi tổng dung lượng đã ghi theo thời gian thực; nếu vượt `max_size_mb` $\rightarrow$ ngắt luồng ghi, xóa ngay file tạm và trả `400 Bad Request`.


* **Atomic Commit (Chống ghi nhận khống):**
* Chỉ di chuyển (move/rename) file từ tạm sang thư mục lưu trữ chính thức `storage/submissions/assignment_{id}/{student_id}/` khi file đã toàn vẹn.
* Ghi nhận lượt nộp (tăng attempt, lưu cơ sở dữ liệu) là bước cuối cùng sau khi I/O hoàn tất $100\%$. Nếu có ngoại lệ $\rightarrow$ xóa file, trả về `500`.



---

## A3. Thiết kế các bước thực thi (10 bước chuẩn hóa)

```
[1] Nhận request (Form data + UploadFile)
        │
        ▼
[2] Kiểm tra dữ liệu sinh viên
    - student_id: Regex ^SV\d{6}$
    - student_name: strip() != ""
        │ (Không hợp lệ) ─────────────────────────► 400 Bad Request
        ▼ (Hợp lệ)
[3] Tìm bài tập theo assignment_id
        │ (Không tìm thấy) ───────────────────────► 404 Not Found (Bẫy 1)
        ▼ (Tồn tại)
[4] Kiểm tra trạng thái và deadline
    - is_open == True & now <= deadline
        │ (Đã đóng / Quá hạn) ────────────────────► 409 Conflict (Bẫy 2)
        ▼ (Đang mở & Hợp lệ)
[5] Đếm số lần đã nộp của sinh viên
    - current_attempts < 3
        │ (Đã nộp >= 3 lần) ──────────────────────► 409 Conflict (Bẫy 3 - Không lưu file)
        ▼ (attempt = current_attempts + 1)
[6] Kiểm tra file ban đầu
    - Có tên file, extension in allowed_extensions
        │ (Sai định dạng) ────────────────────────► 400 Bad Request (Bẫy 5)
        ▼ (Hợp lệ)
[7] Sinh đường dẫn lưu trữ an toàn
    - Stored name: {student_id}_assignment_{id}_attempt_{attempt}_{uuid4[:4]}{ext} (Bẫy 4)
    - Target dir: storage/submissions/assignment_{id}/{student_id}/
        │
        ▼
[8] Lưu file (Streaming vào Staging -> Verify -> Target)
    - Ghi chunk vào file .tmp, kiểm tra kích thước không vượt max_size_mb
    - Kiểm tra file không được rỗng (> 0 byte)
    - Di chuyển sang target path
        │ (Vượt size / 0 byte) ──► Xóa .tmp ─────► 400 Bad Request (Bẫy 6)
        │ (Lỗi I/O / disk) ──────► Xóa .tmp ─────► 500 Internal Error (Bẫy 7)
        ▼ (Lưu file vật lý thành công)
[9] Ghi nhận lần nộp (Cập nhật DB / Bộ nhớ hệ thống)
        │
        ▼
[10] Trả kết quả thành công (201 Created kèm dữ liệu submission)

```