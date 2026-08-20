"""
file_naming.py
--------------
Chịu trách nhiệm:
- Trích xuất phần mở rộng an toàn từ tên file gốc (bỏ qua mọi thành phần
  đường dẫn, chống bẫy '../../main.py').
- Sinh tên file lưu trữ theo quy tắc:
    {student_id}_assignment_{assignment_id}_attempt_{attempt}_{random4}{ext}

Nguyên tắc cốt lõi: TÊN FILE GỐC DO NGƯỜI DÙNG GỬI LÊN KHÔNG BAO GIỜ được
dùng trực tiếp để đặt tên hoặc xác định đường dẫn lưu trữ. Ta chỉ lấy phần
mở rộng, và chỉ lấy nó từ "basename" (phần cuối cùng sau mọi dấu / hoặc \\),
nên dù client gửi filename='../../main.py' hay '..%2F..%2Fmain.py' (đã được
FastAPI decode), giá trị đó không bao giờ được ghép trực tiếp vào path.
"""

import os
import uuid


def extract_safe_extension(original_filename: str) -> str:
    """Lấy phần mở rộng (vd: '.zip') một cách an toàn.

    - Chỉ lấy basename (bỏ mọi thư mục cha trong tên file, dù dùng / hay \\).
    - Trả về đuôi ở dạng chữ thường để so khớp với allowed_extensions.
    """
    basename = os.path.basename(original_filename.replace("\\", "/"))
    _, ext = os.path.splitext(basename)
    return ext.lower()


def generate_stored_filename(
    student_id: str, assignment_id: int, attempt: int, extension: str
) -> str:
    """Sinh tên file lưu trữ, KHÔNG chứa bất kỳ ký tự nào từ tên file gốc.

    Ví dụ: SV000123_assignment_1_attempt_2_a81c.zip
    """
    unique_suffix = uuid.uuid4().hex[:4]
    return f"{student_id}_assignment_{assignment_id}_attempt_{attempt}_{unique_suffix}{extension}"
