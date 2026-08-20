# Danh sách Test Case

Tự động hoá tại `tests/test_submissions.py` (12 test, chạy `pytest tests/ -v`).
Bằng chứng chạy thật qua server thấy ở `TEST_EVIDENCE.txt`.

| # | Test case | Input chính | Kỳ vọng | HTTP | Mã lỗi |
|---|---|---|---|---|---|
| 1 | Nộp bài hợp lệ (lần 1) | student_id=SV000123, assignment_id=1, file .zip 1KB | Ghi nhận thành công, attempt=1 | 201 | — |
| 2 | Họ tên có khoảng trắng thừa | student_name="  Nguyen   Van A  " | Tên được chuẩn hoá còn 1 khoảng trắng giữa các từ | 201 | — |
| 3 | student_id sai định dạng | student_id="SV12A" | Từ chối ngay từ bước validate | 400 | INVALID_STUDENT_ID |
| 4 | **Bẫy 1** — assignment_id không tồn tại | assignment_id=999 | Không tìm thấy bài tập | 404 | ASSIGNMENT_NOT_FOUND |
| 5 | **Bẫy 2** — bài tập đã đóng | assignment_id=2 (is_open=False) | Từ chối nộp | 409 | ASSIGNMENT_CLOSED |
| 6 | **Bẫy 3** — nộp lần thứ 4 | Đã nộp đủ 3 lần trước đó | Từ chối, file KHÔNG được lưu | 409 | MAX_ATTEMPTS_REACHED |
| 7 | **Bẫy 4** — tên file chứa đường dẫn | filename="../../../etc/passwd.zip" | Lưu thành công nhưng với tên do hệ thống sinh ra, nằm trong `storage/`, không ghi đè/ghi ra ngoài | 201 | — |
| 8 | **Bẫy 4** (biến thể) — path traversal + sai định dạng | filename="../../main.py" | Bị chặn ở bước kiểm tra extension trước khi động đến việc lưu file | 400 | INVALID_EXTENSION |
| 9 | **Bẫy 5** — sai phần mở rộng | file "project.rar", assignment chỉ nhận .zip/.pdf | Từ chối | 400 | INVALID_EXTENSION |
| 10 | **Bẫy 6** — file vượt kích thước | file .zip giả lập 21MB, giới hạn 20MB | Ngắt ghi giữa chừng, xoá file dở dang, không rác trong staging | 400 | FILE_TOO_LARGE |
| 11 | File rỗng | file 0 byte | Từ chối | 400 | EMPTY_FILE |
| 12 | Hết hạn nộp bài | now > deadline (giả lập qua mock clock) | Từ chối | 409 | DEADLINE_PASSED |
| 13 | **Bẫy 7** — lỗi I/O khi ghi file | Giả lập disk full (`shutil.move` raise `OSError`) | Không ghi nhận submission, không rác staging | 500 | STORAGE_ERROR |

## Ghi chú về Bẫy 7 (lỗi I/O khi ghi file)

Đã verify thủ công (không đưa vào bộ test tự động vì chmod read-only
không có tác dụng khi chạy bằng quyền root — cần cách giả lập khác):
dùng `unittest.mock.patch("app.storage.shutil.move", side_effect=OSError(...))`
để ép lỗi I/O ngay tại bước commit, và xác nhận:

```
500 {'detail': {'success': False, 'error': {'code': 'STORAGE_ERROR', ...}}}
Staging còn lại sau lỗi: []
Số submission đã ghi nhận: 0
```

Logic xử lý tại `app/storage.py`:
- Trong `save_upload_to_staging`: mọi `OSError` khi ghi chunk đều bị bắt,
  file tạm bị xoá, và raise `StorageWriteError` → router trả `500`.
- Trong `commit_to_final_path`: mọi `OSError` khi `shutil.move` đều bị bắt,
  file tạm và file đích (nếu có) đều bị xoá, raise `StorageWriteError` → `500`.
- Ở cả hai trường hợp, `service.py` chỉ gọi `repository.add(...)` **sau**
  khi `commit_to_final_path` trả về thành công — nên nếu exception được
  raise ở bất kỳ đâu trước đó, submission chắc chắn không được ghi nhận.
