from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, EmailStr, StringConstraints, computed_field
from sqlmodel import SQLModel

from config import CARPETA_BASE
from models import Estado, MotivoReporte, Rol
from services import archivos

CONTRASENAS_COMUNES = set((CARPETA_BASE / "contrasenas_comunes.txt").read_text(encoding="utf-8").split())


def _limite_bcrypt(contrasena: str) -> str:
    if len(contrasena.encode()) > 72:
        raise ValueError("La contraseña no puede superar los 72 bytes")
    return contrasena


def _no_comun(contrasena: str) -> str:
    if contrasena.lower() in CONTRASENAS_COMUNES:
        raise ValueError("Esa contraseña es demasiado común; elige otra")
    return contrasena


Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Titulo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Descripcion = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Contrasena = Annotated[str, StringConstraints(min_length=8), AfterValidator(_limite_bcrypt), AfterValidator(_no_comun)]

class UsuarioCrear(SQLModel):
    nombre: Nombre
    correo: EmailStr
    contrasena: Contrasena


class UsuarioActualizar(SQLModel):
    nombre: Nombre | None = None
    correo: EmailStr | None = None
    contrasena: Contrasena | None = None
    contrasena_actual: str | None = None
    rol: Rol | None = None
    estado: Estado | None = None


class Credenciales(SQLModel):
    correo: str
    contrasena: str
    recordar: bool = False


class UsuarioLeer(SQLModel):
    id: int
    nombre: str
    correo: str
    rol: Rol
    estado: Estado
    fecha_registro: datetime


class UsuarioResumen(SQLModel):
    id: int
    nombre: str


class CategoriaCrear(SQLModel):
    nombre: Nombre
    descripcion: Descripcion | None = None


class CategoriaActualizar(SQLModel):
    nombre: Nombre | None = None
    descripcion: Descripcion | None = None


class CategoriaLeer(SQLModel):
    id: int
    nombre: str
    descripcion: str | None

class ImagenActualizar(SQLModel):
    titulo: Titulo | None = None
    descripcion: Descripcion | None = None
    categoria_id: int | None = None
    permite_guardar: bool | None = None


class Reacciones(SQLModel):
    me_gusta: int
    mi_me_gusta: bool
    guardada: bool


class ImagenLeer(SQLModel):
    id: int
    titulo: str
    nombre_archivo: str
    descripcion: str | None
    permite_guardar: bool
    fecha_registro: datetime
    categoria: CategoriaLeer
    usuario: UsuarioResumen

    @computed_field
    @property
    def url(self) -> str:
        return archivos.url_imagen(self.nombre_archivo)


class ReporteCrear(SQLModel):
    motivo: MotivoReporte
    detalle: Descripcion | None = None


class ReporteLeer(SQLModel):
    motivo: MotivoReporte
    detalle: str | None
    fecha: datetime
    usuario: UsuarioResumen
    imagen: ImagenLeer
