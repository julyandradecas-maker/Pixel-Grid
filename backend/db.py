import os
from typing import Annotated

from cryptography.fernet import Fernet
from fastapi import Depends
from sqlalchemy import event
from sqlmodel import Session, create_engine

from config import RUTA_BD

engine = create_engine(
    f"sqlite:///{RUTA_BD.as_posix()}",
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def activar_claves_foraneas(conexion, _registro):
    cursor = conexion.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def migrar() -> None:
    with engine.begin() as conexion:
        columnas = {fila[1] for fila in conexion.exec_driver_sql("PRAGMA table_info(imagenes)")}
        if "permite_guardar" not in columnas:
            conexion.exec_driver_sql("ALTER TABLE imagenes ADD COLUMN permite_guardar BOOLEAN NOT NULL DEFAULT 1")
        columnas = {fila[1] for fila in conexion.exec_driver_sql("PRAGMA table_info(usuarios)")}
        if "correo_huella" in columnas:
            clave = os.getenv("CLAVE_CIFRADO")
            if not clave:
                raise RuntimeError("Falta CLAVE_CIFRADO en backend/.env para descifrar los usuarios existentes")
            fernet = Fernet(clave)
            for id_, nombre, correo in conexion.exec_driver_sql("SELECT id, nombre, correo FROM usuarios").all():
                conexion.exec_driver_sql(
                    "UPDATE usuarios SET nombre = ?, correo = ? WHERE id = ?",
                    (fernet.decrypt(nombre.encode()).decode(), fernet.decrypt(correo.encode()).decode(), id_),
                )
            conexion.exec_driver_sql("DROP INDEX IF EXISTS ix_usuarios_correo_huella")
            conexion.exec_driver_sql("ALTER TABLE usuarios DROP COLUMN correo_huella")
            conexion.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS ix_usuarios_correo ON usuarios (correo)")
        for accion in ("UPDATE", "DELETE"):
            conexion.exec_driver_sql(
                f"CREATE TRIGGER IF NOT EXISTS auditoria_sin_{accion.lower()} BEFORE {accion} ON auditoria "
                "BEGIN SELECT RAISE(ABORT, 'El registro de auditoría no se puede modificar'); END"
            )
