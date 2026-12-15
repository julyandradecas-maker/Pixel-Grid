import io
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps

from config import BUCKET_IMAGENES, REGION, TAMANO_MAXIMO
s3 = boto3.client("s3", endpoint_url=f"https://s3.{REGION}.amazonaws.com",
                  config=Config(s3={"addressing_style": "virtual"}))
TIPOS = {".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
FORMATOS = {".jpg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
MAX_PIXELES = 40_000_000
DURACION_URL = 3600


def _extension_real(cabecera: bytes) -> str | None:
    if cabecera.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if cabecera.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if cabecera[:4] == b"RIFF" and cabecera[8:12] == b"WEBP":
        return ".webp"
    return None


def limpiar_metadatos(contenido: bytes, extension: str) -> bytes:
    try:
        with Image.open(io.BytesIO(contenido)) as original:
            if original.width * original.height > MAX_PIXELES:
                raise Image.DecompressionBombError
            girada = ImageOps.exif_transpose(original).convert("RGB" if extension == ".jpg" else "RGBA")
    except Image.DecompressionBombError as error:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "La imagen supera los 40 megapíxeles") from error
    except (OSError, ValueError) as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El archivo no es una imagen válida") from error
    limpia = Image.frombytes(girada.mode, girada.size, girada.tobytes())
    salida = io.BytesIO()
    limpia.save(salida, FORMATOS[extension], quality=90)
    return salida.getvalue()


def guardar_imagen(archivo: UploadFile) -> str:
    contenido = archivo.file.read(TAMANO_MAXIMO + 1)

    if not contenido:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El archivo está vacío")
    if len(contenido) > TAMANO_MAXIMO:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            "La imagen supera el máximo de 15 MB",
        )

    extension = _extension_real(contenido[:12])
    if extension is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Solo se aceptan imágenes JPG, PNG o WEBP",
        )
    limpia = limpiar_metadatos(contenido, extension)
    nombre_archivo = f"{uuid4().hex}{extension}"
    try:
        s3.put_object(Bucket=BUCKET_IMAGENES, Key=nombre_archivo, Body=limpia,
                      ContentType=TIPOS[extension], ServerSideEncryption="AES256")
    except (BotoCoreError, ClientError) as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "No se pudo subir la imagen a S3. Revisa backend/.env") from error
    return nombre_archivo


def url_imagen(nombre_archivo: str) -> str:
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": BUCKET_IMAGENES, "Key": nombre_archivo}, ExpiresIn=DURACION_URL)


def borrar_imagen(nombre_archivo: str) -> None:
    try:
        s3.delete_object(Bucket=BUCKET_IMAGENES, Key=nombre_archivo)
    except (BotoCoreError, ClientError) as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "No se pudo borrar la imagen de S3. Revisa backend/.env") from error
