"""
storage.py
----------
Chịu trách nhiệm lưu file vật lý trên đĩa, an toàn và không để lại rác:

1. Ghi vào một file tạm trong STAGING_DIR theo từng chunk (không đọc toàn
   bộ file vào RAM), ngắt ngay và xóa file tạm nếu vượt kích thước cho
   phép (Bẫy 6: không để file bị ghi dở dang).
2. Nếu ghi thành công, di chuyển (move) file từ staging sang đường dẫn
   chính thức: storage/submissions/assignment_{id}/{student_id}/{stored_filename}
3. Nếu có lỗi I/O bất kỳ trong lúc ghi (Bẫy 7), xóa file tạm và raise
   StorageWriteError — service.py đảm bảo KHÔNG ghi nhận submission khi
   gặp lỗi này.
"""

import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import STAGING_DIR, SUBMISSIONS_DIR, CHUNK_SIZE
from app.exceptions import EmptyFileError, FileTooLargeError, StorageWriteError


async def save_upload_to_staging(
    upload_file: UploadFile, max_bytes: int, max_size_mb: int
) -> tuple[Path, int]:
    """Ghi file upload vào staging theo chunk.

    Trả về (đường dẫn file tạm, tổng số byte). Raise EmptyFileError nếu
    file rỗng, FileTooLargeError nếu vượt kích thước, StorageWriteError
    nếu có lỗi I/O.
    """
    staging_path = STAGING_DIR / f"upload_{uuid.uuid4().hex}.part"
    total_bytes = 0

    try:
        with open(staging_path, "wb") as f:
            while True:
                chunk = await upload_file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    f.close()
                    staging_path.unlink(missing_ok=True)
                    raise FileTooLargeError(max_size_mb)
                f.write(chunk)
    except FileTooLargeError:
        raise
    except OSError as e:
        staging_path.unlink(missing_ok=True)
        raise StorageWriteError(str(e)) from e

    if total_bytes == 0:
        staging_path.unlink(missing_ok=True)
        raise EmptyFileError()

    return staging_path, total_bytes


def commit_to_final_path(
    staging_path: Path, assignment_id: int, student_id: str, stored_filename: str
) -> Path:
    """Di chuyển file từ staging sang đường dẫn chính thức:
    storage/submissions/assignment_{id}/{student_id}/{stored_filename}

    Nếu lỗi, xóa file tạm và raise StorageWriteError (Bẫy 7).
    """
    final_dir = SUBMISSIONS_DIR / f"assignment_{assignment_id}" / student_id
    final_path = final_dir / stored_filename

    try:
        final_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(staging_path), str(final_path))
    except OSError as e:
        staging_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        raise StorageWriteError(str(e)) from e

    return final_path


def cleanup_staging_file(staging_path: Path) -> None:
    """Dọn dẹp file tạm còn sót lại (dùng trong khối except ở service.py)."""
    staging_path.unlink(missing_ok=True)
