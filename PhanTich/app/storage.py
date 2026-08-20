"""
storage.py
----------
Toàn bộ logic đọc/ghi file an toàn:
- Ghi file theo chunk (giới hạn RAM sử dụng, ngắt sớm nếu vượt kích thước)
- Lưu vào thư mục staging (tạm) trước
- Commit (move) sang thư mục chính thức chỉ khi mọi kiểm tra đều pass
- Rollback (xóa sạch) khi có bất kỳ bước nào lỗi

Đây là nơi giải quyết trực tiếp:
  Bẫy 1 (nhiều người upload đồng thời -> RAM)
  Bẫy 2 (file vượt kích thước -> ngắt sớm)
  Bẫy 3 (một file lỗi -> rollback, không rác)
  Bẫy 4 (trùng tên -> đặt tên theo application_id)
"""

import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import STAGING_DIR, FINAL_DIR
from app.exceptions import FileTooLargeError, StorageError


class StagingSession:
    """Đại diện cho một phiên upload: quản lý thư mục tạm của một request.

    Dùng như context manager để đảm bảo thư mục staging LUÔN được dọn dẹp,
    bất kể request thành công hay thất bại giữa chừng.
    """

    def __init__(self):
        self.application_id = str(uuid.uuid4())
        self.staging_path: Path = STAGING_DIR / self.application_id
        self.final_path: Path = FINAL_DIR / self.application_id

    def __enter__(self) -> "StagingSession":
        self.staging_path.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        # Dù thành công hay lỗi, thư mục staging không được tồn tại sau khi kết thúc.
        shutil.rmtree(self.staging_path, ignore_errors=True)
        # Không nuốt exception -> để nó tiếp tục lan lên router xử lý.
        return None

    async def save_chunked(
        self, upload_file: UploadFile, field_name: str, ext: str, max_size: int
    ) -> Path:
        """Ghi file vào staging theo từng chunk, ngắt ngay khi vượt max_size."""
        dest_path = self.staging_path / f"{field_name}{ext}"
        total_bytes = 0
        try:
            with open(dest_path, "wb") as f:
                while True:
                    chunk = await upload_file.read(1024 * 1024)  # 1MB / lần
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_size:
                        f.close()
                        dest_path.unlink(missing_ok=True)
                        raise FileTooLargeError(field_name, max_size)
                    f.write(chunk)
        except FileTooLargeError:
            raise
        except OSError as e:
            raise StorageError(str(e)) from e

        return dest_path

    def commit(self) -> Path:
        """Di chuyển toàn bộ nội dung staging sang thư mục chính thức.

        Chỉ được gọi sau khi TẤT CẢ file trong phiên đã pass kiểm tra
        (kích thước + magic number). Nếu move lỗi giữa chừng, rollback
        phần đã move để thư mục chính thức không có dữ liệu dở dang.
        """
        try:
            self.final_path.mkdir(parents=True, exist_ok=True)
            for item in self.staging_path.iterdir():
                shutil.move(str(item), str(self.final_path / item.name))
        except OSError as e:
            shutil.rmtree(self.final_path, ignore_errors=True)
            raise StorageError(str(e)) from e

        return self.final_path

    def rollback_final(self) -> None:
        """Xóa thư mục chính thức nếu một bước SAU khi commit bị lỗi
        (ví dụ: ghi DB thất bại)."""
        shutil.rmtree(self.final_path, ignore_errors=True)
