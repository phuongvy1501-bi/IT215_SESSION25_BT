import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv(".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "study_material_portal")

DATABASE_URL = (
    f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

BASE_STORAGE_DIR = os.path.abspath(os.getenv("STORAGE_DIR", "storage"))
TEMP_DIR = os.path.join(BASE_STORAGE_DIR, "temp")
DOCUMENT_DIR = os.path.join(BASE_STORAGE_DIR, "tai_lieu")
IMAGE_DIR = os.path.join(BASE_STORAGE_DIR, "hinh_anh")

MAX_DOCUMENT_SIZE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024

DOCUMENT_LOAI_TAI_LIEU = {"GIAO_TRINH", "BAI_GIANG", "DE_THI", "TAI_LIEU_THAM_KHAO"}
IMAGE_LOAI_TAI_LIEU = {"HINH_ANH_MINH_HOA"}
ALL_LOAI_TAI_LIEU = DOCUMENT_LOAI_TAI_LIEU | IMAGE_LOAI_TAI_LIEU

DOCUMENT_EXTENSIONS = {".pdf", ".docx", ".pptx"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
