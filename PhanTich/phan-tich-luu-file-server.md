
---

# [Phân tích] So sánh các phương án lưu file trên server

### Hệ thống quản lý hồ sơ tuyển dụng (CV + Ảnh đại diện)

---

## Phần A. Phân tích Input/Output

### A.1. Dữ liệu Form và File cần nhận

| Thành phần | Tên trường | Kiểu dữ liệu | Bắt buộc | Quy tắc kiểm tra |
| --- | --- | --- | --- | --- |
| Form Data | `full_name` | String | Có | Không rỗng, chuẩn hóa khoảng trắng thừa |
| Form Data | `email` | String | Có | Đúng định dạng email chuẩn (`Regex` / `EmailStr`) |
| Form Data | `phone` | String | Có | Đúng định dạng số điện thoại |
| Form Data | `position` | String | Có | Vị trí ứng tuyển, dùng để kiểm tra trùng hồ sơ |
| File 1 | `cv_file` | UploadFile | Có | Phần mở rộng thuộc `{PDF, DOCX}`; Kích thước $\le 10\text{ MB}$; Khớp Magic Number |
| File 2 | `avatar_file` | UploadFile | Có | Phần mở rộng thuộc `{JPG, PNG}`; Kích thước $\le 3\text{ MB}$; Khớp Magic Number |
| Nghiệp vụ | `email` + `position` | — | — | Mỗi ứng viên chỉ được gửi 1 hồ sơ cho cùng 1 vị trí |

### A.2. Kết quả thành công

* **Mã HTTP:** `201 Created`
* **Cơ sở dữ liệu:** Ghi nhận 1 bản ghi hồ sơ mới với trạng thái hoàn tất.
* **Hệ thống lưu trữ:** Cả 2 file (`cv` và `avatar`) nằm an toàn trong thư mục chính thức với định danh duy nhất (UUID).
* **Phản hồi:**

```json
{
  "success": true,
  "message": "Application submitted successfully",
  "data": {
    "application_id": "e9b2c3d4-8f1a-4c2d-9b5e-1a2b3c4d5e6f",
    "email": "candidate@example.com",
    "position": "Backend Developer",
    "cv_url": "/storage/applications/e9b2c3d4.../cv.pdf",
    "avatar_url": "/storage/applications/e9b2c3d4.../avatar.png"
  }
}

```

### A.3. Các mã lỗi và trạng thái hệ thống khi có lỗi (Atomicity & Rollback)

| Mã HTTP | Mã lỗi (`code`) | Tình huống phát sinh | Trạng thái hệ thống (Rollback) |
| --- | --- | --- | --- |
| `400 Bad Request` | `INVALID_INPUT` | Email sai định dạng, họ tên/vị trí rỗng | Không đọc/ghi bất kỳ file nào lên đĩa |
| `409 Conflict` | `DUPLICATE_APPLICATION` | Ứng viên đã nộp hồ sơ vào vị trí này | Dừng ngay lập tức, không lưu file, không tốn RAM/I/O |
| `415 Unsupported Media Type` | `INVALID_FILE_TYPE` | CV không phải PDF/DOCX hoặc Ảnh không phải JPG/PNG (sai đuôi hoặc sai chữ ký Magic Number) | Xóa toàn bộ file tạm trong thư mục staging, không ghi DB |
| `413 Payload Too Large` | `FILE_TOO_LARGE` | CV $> 10\text{ MB}$ hoặc Ảnh $> 3\text{ MB}$ | Ngắt luồng đọc ngay lập tức, xóa file dở dang, không tốn đĩa |
| `500 Internal Server Error` | `STORAGE_ERROR` | Lỗi I/O, đầy đĩa, hoặc lỗi ghi DB | Xóa sạch thư mục staging và mọi file đã move (nếu có), không ghi nhận hồ sơ |

---

## Phần B. Đề xuất các giải pháp

### Giải pháp 1: Đọc toàn bộ file vào bộ nhớ (`await file.read()`)

```python
content = await upload_file.read()
with open(file_path, "wb") as file:
    file.write(content)

```

* **Đặc điểm:** Tải toàn bộ nội dung file vào RAM của máy chủ trước khi ghi thẳng vào thư mục đích.

### Giải pháp 2: Ghi file theo từng khối (Chunking)

```python
with open(file_path, "wb") as file:
    while chunk := await upload_file.read(1024 * 1024):  # 1MB per chunk
        file.write(chunk)

```

* **Đặc điểm:** Chỉ nạp một khối nhỏ ($1\text{ MB}$) vào RAM tại mỗi thời điểm, ghi tuần tự và tích lũy bộ đếm dung lượng để ngắt luồng sớm.

### Giải pháp 3: Lưu file tạm trước, kiểm tra hoàn chỉnh rồi mới chuyển chính thức (Staging + Commit)

* **Đặc điểm:** Kết hợp kỹ thuật ghi theo chunk của Giải pháp 2, nhưng lưu toàn bộ file vào một thư mục tạm riêng biệt theo phiên (`storage/staging/{uuid}/`).
* Sau khi cả 2 file đều đã qua các bước kiểm tra (Dung lượng, Extension, Magic Number), hệ thống thực hiện thao tác di chuyển (`shutil.move`/atomic rename) đồng thời cả hai sang thư mục chính thức (`storage/applications/{uuid}/`) và ghi DB.

---

## Phần C. So sánh và lựa chọn

### Bảng so sánh các tiêu chí

| Tiêu chí | Đọc toàn bộ file | Ghi theo chunk | Lưu file tạm (Staging + Chunk) |
| --- | --- | --- | --- |
| **Dễ triển khai** | **Rất dễ** (2 dòng code) | **Dễ** (thêm vòng lặp `while`) | **Trung bình** (cần quản lý thư mục tạm và di chuyển file) |
| **Mức sử dụng RAM** | **Rất cao** (bằng kích thước file) | **Rất thấp** (cố định $1\text{ MB}$/stream) | **Rất thấp** (cố định $1\text{ MB}$/stream) |
| **Phù hợp file lớn** | **Kém** (dễ tràn bộ nhớ) | **Tốt** | **Tốt** |
| **Kiểm tra kích thước** | **Kém** (chỉ biết sau khi nạp hết vào RAM) | **Tốt** (đếm byte lũy kế, ngắt sớm) | **Tốt** (đếm byte lũy kế, ngắt sớm) |
| **Xử lý nhiều request** | **Rất kém** (100 user $\times 13\text{ MB} \approx 1.3\text{ GB}$ RAM) | **Tốt** (100 user $\times 1\text{ MB} \approx 100\text{ MB}$ RAM) | **Tốt** (100 user $\times 1\text{ MB} \approx 100\text{ MB}$ RAM) |
| **Khả năng rollback** | **Kém** (dễ sót file nếu file 2 lỗi) | **Kém** (dễ sót file dở dang) | **Xuất sắc** (xóa toàn bộ thư mục tạm là xong) |
| **Nguy cơ file rác** | **Cao** | **Trung bình** | **Thấp nhất** (thư mục chính thức luôn toàn vẹn) |
| **Độ dễ bảo trì** | **Cao** (code ngắn) | **Trung bình** | **Cao** (tách bạch rõ ràng giữa xử lý và lưu trữ) |
| **Hiệu năng (I/O)** | **Nhanh với file nhỏ**, nghẽn với file lớn | **Tối ưu**, stream liên tục | **Tối ưu** (thao tác `rename` trên cùng ổ đĩa diễn ra tức thì) |

### Lựa chọn và giải thích

* **Giải pháp lựa chọn:** **Giải pháp 3 (Lưu file tạm Staging kết hợp Ghi theo Chunk)**.
* **Lý do lựa chọn:**
1. **Đảm bảo tính nguyên tử (Atomicity):** Bài toán yêu cầu bắt buộc cả 2 file (CV + Ảnh) phải lưu thành công thì hồ sơ mới hợp lệ. Lưu qua Staging đảm bảo nếu File 2 bị lỗi, chỉ cần xóa thư mục tạm là hệ thống hoàn toàn sạch sẽ, không để lại file rác.
2. **Tiết kiệm tài nguyên RAM:** 100 request đồng thời chỉ tiêu tốn khoảng $100\text{ MB}$ RAM thay vì hơn $1.3\text{ GB}$ nếu dùng `read()` toàn bộ.


* **Điểm đánh đổi:** Phải quản lý thêm logic thư mục tạm và cần thiết lập một Background Task / Cron Job để quét dọn các thư mục tạm mồ côi nếu server bị tắt đột ngột.

### Vì sao chỉ kiểm tra phần mở rộng là chưa đủ?

* Phần mở rộng (Extension) và Header `Content-Type` hoàn toàn do phía Client tự khai báo và có thể bị kẻ tấn công thay đổi dễ dàng (ví dụ: đổi tên `malware.exe` thành `resume.pdf`).
* Nếu chỉ kiểm tra extension, file thực thi độc hại vẫn được lưu lên server và nhà tuyển dụng tải về mở ra sẽ bị dính mã độc.
* **Giải pháp bắt buộc:** Cần đọc các byte đầu tiên (Magic Number / File Signature) để xác định định dạng nhị phân thực tế của file (ví dụ: PDF bắt đầu bằng `%PDF-`, PNG bắt đầu bằng `\x89PNG`, JPG bắt đầu bằng `\xFF\xD8\xFF`).

---

## Phần D. Thiết kế và triển khai

### D.1. Lưu đồ xử lý (Flowchart)

```
[Nhận request multipart/form-data]
        │
        ▼
[1] Validate dữ liệu Form (Họ tên, Email regex, Phone, Position)
        │ ──(Không hợp lệ)──► 400 INVALID_INPUT
        ▼ (Hợp lệ)
[2] Kiểm tra trùng lặp hồ sơ (Email + Position trong DB)
        │ ──(Đã tồn tại)────► 409 DUPLICATE_APPLICATION (Dừng, không đọc file)
        ▼ (Chưa tồn tại)
[3] Validate sơ bộ phần mở rộng (Extension) của CV & Avatar
        │ ──(Sai extension)─► 415 INVALID_FILE_TYPE
        ▼ (Hợp lệ)
[4] Khởi tạo thư mục tạm: storage/staging/{uuid}/
        │
        ▼
[5] Stream ghi CV theo chunk (1MB) vào Staging + Kiểm tra Magic Number
        │ ──(Vượt 10MB)─────► Xóa Staging ──► 413 FILE_TOO_LARGE
        │ ──(Sai Magic No)──► Xóa Staging ──► 415 INVALID_FILE_TYPE
        ▼ (CV hợp lệ)
[6] Stream ghi Avatar theo chunk (1MB) vào Staging + Kiểm tra Magic Number
        │ ──(Vượt 3MB)──────► Xóa Staging (Rollback CV) ──► 413 FILE_TOO_LARGE
        │ ──(Sai Magic No)──► Xóa Staging (Rollback CV) ──► 415 INVALID_FILE_TYPE
        ▼ (Avatar hợp lệ)
[7] Di chuyển (Commit) cả 2 file sang storage/applications/{uuid}/
        │ ──(Lỗi I/O đĩa)───► Xóa Staging + Rollback Target ──► 500 STORAGE_ERROR
        ▼ (Move thành công)
[8] Ghi bản ghi hồ sơ ứng viên vào Cơ sở dữ liệu
        │ ──(Lỗi DB)────────► Xóa Target Files (Rollback) ────► 500 STORAGE_ERROR
        ▼ (Ghi DB thành công)
[9] Dọn dẹp thư mục staging & Trả về 201 Created

```

---

### D.2. Mã nguồn API hoàn chỉnh (FastAPI)

```python
import os
import re
import shutil
import uuid
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, status

app = FastAPI(title="Recruitment Application Portal")

# Cấu hình đường dẫn và hằng số
STORAGE_STAGING = Path("storage/staging")
STORAGE_APPLICATIONS = Path("storage/applications")
CHUNK_SIZE = 1024 * 1024  # 1 MB

CV_MAX_SIZE = 10 * 1024 * 1024       # 10 MB
AVATAR_MAX_SIZE = 3 * 1024 * 1024    # 3 MB

MAGIC_NUMBERS = {
    ".pdf": [b"%PDF-"],
    ".docx": [b"PK\x03\x04"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".png": [b"\x89PNG\r\n\x1a\n"]
}

# Giả lập Database
applications_db = set()  # Lưu các cặp (email, position)


async def save_and_validate_chunked(upload_file: UploadFile, dest_path: Path, max_size: int, allowed_exts: dict):
    """Ghi file theo chunk, kiểm tra kích thước tối đa và magic number."""
    ext = dest_path.suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(status_code=415, detail=f"Phần mở rộng {ext} không được hỗ trợ.")

    total_bytes = 0
    first_chunk = True

    with open(dest_path, "wb") as f:
        while chunk := await upload_file.read(CHUNK_SIZE):
            total_bytes += len(chunk)
            
            # Bẫy 2: Kiểm tra dung lượng trong lúc đọc
            if total_bytes > max_size:
                f.close()
                dest_path.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail=f"File vượt quá dung lượng cho phép ({max_size // (1024*1024)}MB).")
            
            # Bẫy 5: Kiểm tra Magic Number ở chunk đầu tiên
            if first_chunk:
                signatures = allowed_exts.get(ext, [])
                if not any(chunk.startswith(sig) for sig in signatures):
                    f.close()
                    dest_path.unlink(missing_ok=True)
                    raise HTTPException(status_code=415, detail="Nội dung file không đúng với định dạng khai báo.")
                first_chunk = False
                
            f.write(chunk)

    if total_bytes == 0:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="File không được rỗng.")


@app.post("/applications", status_code=status.HTTP_201_CREATED)
async def submit_application(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    position: str = Form(...),
    cv_file: UploadFile = File(...),
    avatar_file: UploadFile = File(...)
):
    # 1. Validate Form
    if not full_name.strip() or not position.strip():
        raise HTTPException(status_code=400, detail="Họ tên và vị trí ứng tuyển không được để trống.")
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
        raise HTTPException(status_code=400, detail="Email không hợp lệ.")

    # 2. Kiểm tra trùng lặp hồ sơ
    app_key = (email.lower().strip(), position.lower().strip())
    if app_key in applications_db:
        raise HTTPException(status_code=409, detail="Bạn đã nộp hồ sơ cho vị trí này rồi.")

    # 3. Tạo thư mục staging riêng biệt (UUID)
    app_id = str(uuid.uuid4())
    session_staging = STORAGE_STAGING / app_id
    session_staging.mkdir(parents=True, exist_ok=True)

    target_dir = STORAGE_APPLICATIONS / app_id

    try:
        # 4. Ghi và kiểm tra CV
        cv_ext = Path(cv_file.filename).suffix.lower()
        cv_temp_path = session_staging / f"cv{cv_ext}"
        await save_and_validate_chunked(
            cv_file, cv_temp_path, CV_MAX_SIZE, 
            {".pdf": MAGIC_NUMBERS[".pdf"], ".docx": MAGIC_NUMBERS[".docx"]}
        )

        # 5. Ghi và kiểm tra Avatar (Bẫy 3: Nếu ảnh lỗi -> tự động dọn sạch staging chứa cả CV)
        avatar_ext = Path(avatar_file.filename).suffix.lower()
        avatar_temp_path = session_staging / f"avatar{avatar_ext}"
        await save_and_validate_chunked(
            avatar_file, avatar_temp_path, AVATAR_MAX_SIZE, 
            {".jpg": MAGIC_NUMBERS[".jpg"], ".jpeg": MAGIC_NUMBERS[".jpeg"], ".png": MAGIC_NUMBERS[".png"]}
        )

        # 6. Chuyển sang thư mục chính thức (Commit)
        target_dir.mkdir(parents=True, exist_ok=True)
        cv_final_path = target_dir / f"cv{cv_ext}"
        avatar_final_path = target_dir / f"avatar{avatar_ext}"

        shutil.move(str(cv_temp_path), str(cv_final_path))
        shutil.move(str(avatar_temp_path), str(avatar_final_path))

        # 7. Ghi nhận vào Cơ sở dữ liệu
        applications_db.add(app_key)

    except HTTPException:
        # Rollback dọn dẹp nếu có lỗi validation/file
        shutil.rmtree(session_staging, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
        raise
    except Exception as e:
        # Rollback nếu có lỗi hệ thống I/O không lường trước
        shutil.rmtree(session_staging, ignore_errors=True)
        shutil.rmtree(target_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống lưu trữ: {str(e)}")
    finally:
        # Luôn đảm bảo xóa thư mục staging
        shutil.rmtree(session_staging, ignore_errors=True)

    return {
        "success": True,
        "message": "Nộp hồ sơ thành công.",
        "data": {
            "application_id": app_id,
            "email": email,
            "position": position,
            "cv_filename": f"cv{cv_ext}",
            "avatar_filename": f"avatar{avatar_ext}"
        }
    }

```

---

### D.3. Xử lý chi tiết 5 bẫy dữ liệu

* **Bẫy 1 (100 người upload đồng thời 10MB CV):** Hệ thống dùng `await upload_file.read(CHUNK_SIZE)`. RAM mỗi luồng chỉ chiếm $1\text{ MB}$, tổng cộng chỉ khoảng $\approx 100\text{ MB}$ RAM, không bị quá tải bộ nhớ.
* **Bẫy 2 (File vượt kích thước):** Biến đếm `total_bytes` được cộng dồn theo từng chunk. Ngay khi vượt ngưỡng ($10\text{ MB}$ với CV, $3\text{ MB}$ với Avatar), hàm lập tức đóng stream và xóa file ngay, không nạp tiếp.
* **Bẫy 3 (CV lưu thành công nhưng Avatar bị lỗi):** Cả hai file đều nằm trong `staging/{app_id}/`. Khi avatar ném lỗi, khối `except` kích hoạt xóa toàn bộ `session_staging`, file CV bị hủy ngay lập tức và không có bản ghi nào được ghi vào DB.
* **Bẫy 4 (File trùng tên):** Tất cả file được tổ chức lưu trữ vào thư mục riêng mang mã `app_id` sinh bằng UUID (`storage/applications/{uuid}/cv.pdf`), hoàn toàn vô hiệu hóa nguy cơ ghi đè khi nhiều ứng viên cùng upload tên file `CV.pdf`.
* **Bẫy 5 (Đổi tên file độc hại `malware.exe` thành `resume.pdf`):** Kiểm tra chữ ký Magic Number ở khối byte đầu tiên (`first_chunk`). File thực thi `.exe` bắt đầu bằng `MZ` (`4D 5A`) sẽ lập tức bị chặn với lỗi `415 Unsupported Media Type`.

---

### D.4. Kịch bản kiểm thử (Tối thiểu 3 Test Cases)

**Case 1: Nộp hồ sơ hợp lệ hoàn toàn (Happy Path)**

* **Đầu vào:** `full_name="Nguyen Van A"`, `email="a@gmail.com"`, `position="Backend Dev"`, CV là file PDF chuẩn $5\text{ MB}$, Avatar là file PNG chuẩn $1\text{ MB}$.
* **Kết quả kỳ vọng:** Mã phản hồi `201 Created`. Hai file xuất hiện trong `storage/applications/{uuid}/`. Thư mục staging sạch sẽ, DB ghi nhận `(a@gmail.com, Backend Dev)`.

**Case 2: CV hợp lệ nhưng Avatar bị lỗi Magic Number / Giả mạo (Bẫy 3 & Bẫy 5)**

* **Đầu vào:** CV file PDF $2\text{ MB}$ hợp lệ; Avatar là file `avatar.png` nhưng nội dung bên trong thực chất là file `.exe` (Magic number `4D 5A`).
* **Kết quả kỳ vọng:** Mã phản hồi `415 Unsupported Media Type`. Không có thư mục nào được tạo trong `storage/applications/`, file CV đã lưu tạm bị xóa hoàn toàn khỏi staging, không ghi nhận DB.

**Case 3: CV vượt quá dung lượng cho phép (Bẫy 2)**

* **Đầu vào:** CV file PDF $12\text{ MB}$ (vượt hạn mức $10\text{ MB}$), Avatar hợp lệ $1\text{ MB}$.
* **Kết quả kỳ vọng:** Mã phản hồi `413 Payload Too Large`. Quá trình đọc dừng lại ngay khi bộ đếm byte vượt $10\text{ MB}$, file tạm bị xóa ngay lập tức, không lưu Avatar và không ghi nhận DB.