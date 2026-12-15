import hashlib
import secrets
from datetime import timedelta
from typing import Annotated
from urllib.parse import urlparse

import bcrypt
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import APIKeyCookie
from sqlmodel import Session

from config import ORIGEN_PUBLICO
from db import SessionDep
from models import Estado, Rol, Sesion, Usuario, ahora
from services import auditoria

DURACION_SESION = timedelta(hours=8)
COOKIE_SESION = "pixelgrid_sesion"
TokenSesion = Annotated[str | None, Depends(APIKeyCookie(name=COOKIE_SESION, auto_error=False))]


def hashear_contrasena(contrasena: str) -> str:
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    try:
        return bcrypt.checkpw(contrasena.encode(), hash_guardado.encode())
    except ValueError:
        return False


def _huella(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def abrir_sesion(session: Session, usuario: Usuario) -> str:
    assert usuario.id is not None
    token = secrets.token_urlsafe(32)
    session.add(Sesion(token=_huella(token), usuario_id=usuario.id, expira=ahora() + DURACION_SESION))
    session.commit()
    return token


def cerrar_sesion(session: Session, token: str | None) -> None:
    sesion = session.get(Sesion, _huella(token)) if token else None
    if sesion is not None:
        usuario = session.get(Usuario, sesion.usuario_id)
        session.delete(sesion)
        session.commit()
        auditoria.registrar(session, "logout", usuario.correo if usuario else None)


def poner_cookie(request: Request, response: Response, token: str, max_age: int | None) -> None:
    texto = request.headers.get("origin", "")
    origen = urlparse(texto)
    mismo_sitio = (not origen.hostname or texto == ORIGEN_PUBLICO
                   or (origen.scheme, origen.hostname) == (request.url.scheme, request.url.hostname))
    response.set_cookie(
        COOKIE_SESION, token, max_age=max_age, httponly=True, secure=True,
        samesite="strict" if mismo_sitio else "none",
    )


def usuario_actual(session: SessionDep, token: TokenSesion) -> Usuario:
    sesion = session.get(Sesion, _huella(token)) if token else None
    usuario = session.get(Usuario, sesion.usuario_id) if sesion and sesion.expira > ahora() else None
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Inicia sesión para continuar")
    if usuario.estado == Estado.suspendido:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tu cuenta está suspendida")
    return usuario


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]


def admin_actual(usuario: UsuarioActual, session: SessionDep, request: Request) -> Usuario:
    if usuario.rol != Rol.administrador:
        auditoria.registrar(session, "acceso_denegado", usuario.correo,
                            f"Intentó usar una función de administrador: {request.method} {request.url.path}", alerta=True)
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo un administrador puede hacer esto")
    return usuario


AdminActual = Annotated[Usuario, Depends(admin_actual)]


def exigir_dueno_o_admin(usuario: Usuario, dueno_id: int) -> None:
    if usuario.id != dueno_id and usuario.rol != Rol.administrador:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso sobre este recurso")
