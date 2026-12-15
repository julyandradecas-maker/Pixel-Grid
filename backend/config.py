import os
from pathlib import Path

from dotenv import load_dotenv

CARPETA_BASE = Path(__file__).resolve().parent
load_dotenv(CARPETA_BASE / ".env")
for variable in ("AWS_DEFAULT_REGION", "S3_BUCKET_IMAGENES"):
    if not os.getenv(variable):
        raise RuntimeError(f"Falta {variable} en backend/.env")

RUTA_BD = CARPETA_BASE / "galeria.db"
BUCKET_IMAGENES = os.environ["S3_BUCKET_IMAGENES"]
REGION = os.environ["AWS_DEFAULT_REGION"]
TAMANO_MAXIMO = 15 * 1024 * 1024
ORIGEN_PUBLICO = os.getenv("ORIGEN_PUBLICO", "").rstrip("/")
ORIGENES_PERMITIDOS = [
    "http://localhost:5501",
    "http://127.0.0.1:5501",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    *([ORIGEN_PUBLICO] if ORIGEN_PUBLICO else []),
]
