from datetime import datetime, timezone
from enum import Enum
from sqlmodel import Field, Relationship, SQLModel


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class Rol(str, Enum):
    usuario = "usuario"
    administrador = "administrador"


class Estado(str, Enum):
    activo = "activo"
    suspendido = "suspendido"


class Usuario(SQLModel, table=True):
    __tablename__ = "usuarios"  # pyright: ignore[reportAssignmentType]
    id: int | None = Field(default=None, primary_key=True)
    nombre: str
    correo: str = Field(unique=True, index=True)
    contrasena: str 
    rol: Rol = Field(default=Rol.usuario)
    estado: Estado = Field(default=Estado.activo)
    fecha_registro: datetime = Field(default_factory=ahora)
    imagenes: list["Imagen"] = Relationship(back_populates="usuario")


class Categoria(SQLModel, table=True):
    __tablename__ = "categorias"  # pyright: ignore[reportAssignmentType]
    id: int | None = Field(default=None, primary_key=True)
    nombre: str = Field(unique=True, index=True)
    descripcion: str | None = None
    imagenes: list["Imagen"] = Relationship(back_populates="categoria")


class Imagen(SQLModel, table=True):
    __tablename__ = "imagenes"  # pyright: ignore[reportAssignmentType]
    id: int | None = Field(default=None, primary_key=True)
    titulo: str
    nombre_archivo: str = Field(unique=True)
    descripcion: str | None = None
    permite_guardar: bool = True
    fecha_registro: datetime = Field(default_factory=ahora)
    usuario_id: int = Field(foreign_key="usuarios.id", index=True)
    categoria_id: int = Field(foreign_key="categorias.id", index=True)
    usuario: Usuario = Relationship(back_populates="imagenes")
    categoria: Categoria = Relationship(back_populates="imagenes")


class TipoReaccion(str, Enum):
    me_gusta = "me_gusta"
    guardada = "guardada"


class Reaccion(SQLModel, table=True):
    __tablename__ = "reacciones"  # pyright: ignore[reportAssignmentType]
    usuario_id: int = Field(foreign_key="usuarios.id", primary_key=True)
    imagen_id: int = Field(foreign_key="imagenes.id", primary_key=True, index=True)
    tipo: TipoReaccion = Field(primary_key=True)


class Sesion(SQLModel, table=True):
    __tablename__ = "sesiones"  # pyright: ignore[reportAssignmentType]
    token: str = Field(primary_key=True) 
    usuario_id: int = Field(foreign_key="usuarios.id", index=True)
    expira: datetime


class MotivoReporte(str, Enum):
    inapropiado = "inapropiado"
    spam = "spam"
    derechos = "derechos"
    violencia = "violencia"
    otro = "otro"


class Reporte(SQLModel, table=True):
    __tablename__ = "reportes"  # pyright: ignore[reportAssignmentType]
    usuario_id: int = Field(foreign_key="usuarios.id", primary_key=True)
    imagen_id: int = Field(foreign_key="imagenes.id", primary_key=True, index=True)
    motivo: MotivoReporte
    detalle: str | None = None
    fecha: datetime = Field(default_factory=ahora)
    usuario: Usuario = Relationship()
    imagen: Imagen = Relationship()


class Nivel(str, Enum):
    info = "info"
    alerta = "alerta"


class Evento(SQLModel, table=True):
    # Sin claves foráneas: el registro debe sobrevivir aunque se borre el usuario.
    __tablename__ = "auditoria"  # pyright: ignore[reportAssignmentType]
    id: int | None = Field(default=None, primary_key=True)
    fecha: datetime = Field(default_factory=ahora, index=True)
    tipo: str = Field(index=True)
    nivel: Nivel = Field(default=Nivel.info, index=True)
    actor: str | None = None
    ip: str | None = Field(default=None, index=True)
    detalle: str = ""
