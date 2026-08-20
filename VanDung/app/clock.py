"""
clock.py
--------
Tách việc lấy thời gian hiện tại ra một hàm riêng, thay vì gọi
datetime.now() trực tiếp trong service.

Lý do: các quy tắc nghiệp vụ (hết hạn nộp bài) phụ thuộc vào "thời điểm
hiện tại". Nếu gọi datetime.now() rải rác trong code, việc viết test cho
các tình huống "trước hạn" / "sau hạn" sẽ không ổn định (phụ thuộc ngày
chạy test thật). Tách ra một hàm duy nhất giúp test dễ dàng mock/patch
đúng một điểm.
"""

from datetime import datetime


def get_now() -> datetime:
    return datetime.now()
