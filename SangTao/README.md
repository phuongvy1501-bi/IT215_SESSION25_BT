
---

# Smart File Submission Portal — Cổng Upload Tài Liệu Học Tập

Hệ thống API xây dựng bằng FastAPI phục vụ việc tiếp nhận, phân loại, lưu trữ, tra cứu, tải về và thống kê tài liệu học tập (giáo trình, bài giảng, đề thi, tài liệu tham khảo, hình ảnh minh họa) cho sinh viên và giảng viên, thay thế hoàn toàn việc gửi file thủ công qua email.

---

## 1. Cài đặt môi trường

### Tạo môi trường ảo & Cài đặt dependencies

```bash
# Tạo môi trường ảo
python -m venv venv

# Kích hoạt môi trường ảo
# Trên Linux/macOS:
source venv/bin/activate
# Trên Windows:
venv\Scripts\activate

# Cài đặt thư viện
pip install -r requirements.txt

```

### Cấu hình biến môi trường (`.env`)

Tạo file `.env` từ file mẫu `.env.example` và cập nhật thông tin kết nối cơ sở dữ liệu:

```bash
cp .env.example .env

```

Nội dung file `.env`:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=study_material_portal
STORAGE_DIR=storage

```

> **Lưu ý:** Hệ thống tự động khởi tạo cơ sở dữ liệu MySQL (nếu chưa có) và tự động tạo bảng `tai_lieu` cùng các thư mục lưu trữ khi khởi chạy ứng dụng lần đầu.

---

## 2. Khởi chạy ứng dụng

```bash
uvicorn app.main:app --reload

```

* **API Base URL:** `[http://127.0.0.1:8000](http://127.0.0.1:8000)`
* **Interactive Swagger UI:** `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)`
* **ReDoc Documentation:** `[http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)`

---

## 3. Cấu trúc thư mục dự án

```text
smart_portal/
├── app/
│   ├── core/
│   │   ├── config.py             # Cấu hình hằng số, đường dẫn storage, limit size
│   │   ├── database.py           # Kết nối Database (SQLAlchemy Engine & Session)
│   │   ├── exceptions.py         # Custom Exception Classes nghiệp vụ
│   │   └── response_utils.py     # Chuẩn hóa JSON Response Envelope
│   ├── models/
│   │   └── document.py           # SQLAlchemy Model bảng tai_lieu
│   ├── schemas/
│   │   └── document.py           # Pydantic Schemas định dạng Response
│   ├── services/
│   │   ├── file_service.py       # Xử lý file (Chunk stream, Magic Number, Staging, Rollback)
│   │   └── document_service.py   # Điều phối nghiệp vụ Form + File + Database
│   ├── routers/
│   │   ├── document.py           # Router tiếp nhận API /files
│   │   └── storage.py            # Router tiếp nhận API /storage/statistics
│   └── main.py                   # Entrypoint khởi tạo FastAPI & Exception Handlers
├── storage/                      # Thư mục lưu trữ tệp vật lý
│   ├── temp/                     # Lưu tạm file trong lúc stream chunk
│   ├── tai_lieu/                 # Lưu file văn bản chính thức (.pdf, .docx, .pptx)
│   └── hinh_anh/                 # Lưu file hình ảnh chính thức (.jpg, .jpeg, .png)
├── sample_data/                  # Dữ liệu mẫu phục vụ kiểm thử
│   ├── giao_trinh_mau.pdf
│   └── anh_minh_hoa_mau.png
├── tests/
│   └── test_portal.py            # Bộ kiểm thử tự động
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md

```

---

## 4. Hướng dẫn upload thử nghiệm

### Danh mục loại tài liệu và quy chuẩn file

| Nhóm tài liệu | Danh mục `loai_tai_lieu` hợp lệ | Định dạng cho phép | Kích thước tối đa |
| --- | --- | --- | --- |
| **Văn bản** | `GIAO_TRINH`, `BAI_GIANG`, `DE_THI`, `TAI_LIEU_THAM_KHAO` | `.pdf`, `.docx`, `.pptx` | $\le 20\text{ MB}$ |
| **Hình ảnh** | `HINH_ANH_MINH_HOA` | `.jpg`, `.jpeg`, `.png` | $\le 5\text{ MB}$ |

### Upload qua lệnh cURL

**Upload tài liệu văn bản (PDF):**

```bash
curl -X POST "http://127.0.0.1:8000/files/upload" \
  -F "ho_ten=Nguyen Van A" \
  -F "email=nguyenvana@example.com" \
  -F "ma_sinh_vien=SV001" \
  -F "loai_tai_lieu=GIAO_TRINH" \
  -F "tieu_de=Giao trinh mon Toan roi rac" \
  -F "mo_ta=Chuong 1 den chuong 3" \
  -F "file=@sample_data/giao_trinh_mau.pdf"

```

**Upload hình ảnh minh họa (PNG):**

```bash
curl -X POST "http://127.0.0.1:8000/files/upload" \
  -F "ho_ten=Nguyen Van A" \
  -F "email=nguyenvana@example.com" \
  -F "ma_sinh_vien=SV001" \
  -F "loai_tai_lieu=HINH_ANH_MINH_HOA" \
  -F "tieu_de=Anh minh hoa so do he thong" \
  -F "file=@sample_data/anh_minh_hoa_mau.png"

```

*Hoặc thao tác trực tiếp trên giao diện Swagger UI tại `/docs` $\rightarrow$ chọn `POST /files/upload` $\rightarrow$ nhấn **Try it out**.*

---

## 5. Hướng dẫn kiểm tra và quản trị file

```bash
# 1. Lấy danh sách toàn bộ tài liệu
curl -X GET "http://127.0.0.1:8000/files"

# 2. Lọc danh sách theo loại tài liệu hoặc mã sinh viên
curl -X GET "http://127.0.0.1:8000/files?loai_tai_lieu=GIAO_TRINH"
curl -X GET "http://127.0.0.1:8000/files?ma_sinh_vien=SV001"

# 3. Xem chi tiết thông tin một tài liệu theo ID
curl -X GET "http://127.0.0.1:8000/files/1"

# 4. Tải file gốc về máy (tự động gán đúng tên file gốc)
curl -OJ "http://127.0.0.1:8000/files/1/download"

# 5. Xóa tài liệu (xóa cả file vật lý trên đĩa và bản ghi trong database)
curl -X DELETE "http://127.0.0.1:8000/files/1"

# 6. Xem thống kê dung lượng lưu trữ (tổng quan và chi tiết từng loại)
curl -X GET "http://127.0.0.1:8000/storage/statistics"

```

**Cơ chế lưu trữ an toàn:**

* Tên file thực tế lưu trong ổ đĩa (`storage/tai_lieu/` hoặc `storage/hinh_anh/`) được sinh ngẫu nhiên theo định dạng `{UUID}.{ext}` nhằm tránh trùng lặp và ngăn chặn tấn công Path Traversal.
* Tên file gốc ban đầu (`ten_file_goc`) và metadata được lưu trữ trọn vẹn trong CSDL để phục vụ hiển thị và tải về.

---

## 6. Danh mục các ngoại lệ đã xử lý

Hệ thống bắt và đóng gói tất cả các ngoại lệ thành định dạng JSON Envelope chuẩn hóa (`statusCode`, `message`, `error`, `data: null`), đảm bảo máy chủ không bị dừng/crash:

1. **Thiếu trường Form bắt buộc:** Bắt lỗi nếu thiếu `ho_ten`, `email`, `ma_sinh_vien`, `loai_tai_lieu`, `tieu_de`.
2. **Chuỗi chỉ chứa khoảng trắng:** Tự động cắt tỉa (`strip()`), coi là chuỗi rỗng và từ chối.
3. **Email sai định dạng:** Kiểm tra regex `^[\w\.-]+@[\w\.-]+\.\w+$`.
4. **Loại tài liệu không hợp lệ:** Kiểm tra đối chiếu với danh sách 5 loại cho phép.
5. **File không hợp lệ:** Chặn file không có tên, không có phần mở rộng hoặc file rỗng ($0\text{ byte}$).
6. **Xử lý tên file phức tạp:** Tách chính xác phần mở rộng cuối cùng đối với file có nhiều dấu chấm (ví dụ: `bai_tap.v1.final.pdf`).
7. **Sai định dạng so với danh mục:** Chặn gửi file `.exe`, `.zip`, hoặc nộp file ảnh vào mục giáo trình.
8. **Vượt dung lượng cho phép:** Stream chunk và ngắt sớm nếu vượt quá $20\text{ MB}$ (văn bản) hoặc $5\text{ MB}$ (hình ảnh).
9. **Chặn Path Traversal:** Xác thực đường dẫn tuyệt đối khi tải file, nghiêm cấm truy cập file ra ngoài thư mục `storage/`.

---

## 7. Cơ chế Rollback & Tính nguyên tử (Atomicity)

* **Ghi tạm (Staging):** File upload được stream theo từng chunk $1\text{ MB}$ vào thư mục `storage/temp/` trước để kiểm tra toàn vẹn và chữ ký nhị phân (Magic Number).
* **Commit an toàn:** Sau khi kiểm tra thành công, file được chuyển sang thư mục đích (`storage/tai_lieu/` hoặc `storage/hinh_anh/`) và tiến hành tạo bản ghi trong MySQL.
* **Tự động Rollback:**
* Nếu ghi Database thất bại: Giao dịch DB bị hủy (`db.rollback()`), đồng thời file vật lý vừa chuyển sang thư mục chính thức sẽ bị xóa ngay lập tức để tránh sinh ra file "mồ côi".
* Nếu quá trình lưu file bị lỗi (đầy đĩa, ngắt kết nối): File tạm trong `storage/temp/` bị xóa sạch và không có bản ghi nào được tạo trong DB.