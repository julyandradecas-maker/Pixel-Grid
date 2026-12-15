from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlmodel import Session, col, func, select
from models import Estado, Imagen, Reaccion, Reporte, Rol, Sesion, Usuario, ahora
from schemas import Credenciales, UsuarioActualizar, UsuarioCrear
from services import auditoria
from services.seguridad import abrir_sesion, exigir_dueno_o_admin, hashear_contrasena, verificar_contrasena

MAX_FALLOS = 5
BLOQUEO = timedelta(minutes=15)
_fallos: dict[str, tuple[int, datetime]] = {}
_HASH_FALSO = hashear_contrasena("usuario-inexistente")


def listar(session: Session) -> list[Usuario]:
    return list(session.exec(select(Usuario).order_by(col(Usuario.id).desc())).all())


def obtener(session: Session, usuario_id: int) -> Usuario:
    usuario = session.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"El usuario {usuario_id} no existe")
    return usuario


def _comprobar_correo_libre(session: Session, correo: str, excepto_id: int | None = None):
    existente = session.exec(select(Usuario).where(Usuario.correo == correo)).first()
    if existente is not None and existente.id != excepto_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un usuario con ese correo")


def crear(session: Session, datos: UsuarioCrear) -> Usuario:
    correo = datos.correo.lower()
    _comprobar_correo_libre(session, correo)

    usuario = Usuario(
        nombre=datos.nombre,
        correo=correo,
        contrasena=hashear_contrasena(datos.contrasena),
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    auditoria.registrar(session, "registro", usuario.correo)
    return usuario


def actualizar(session: Session, usuario_id: int, datos: UsuarioActualizar, quien: Usuario) -> Usuario:
    exigir_dueno_o_admin(quien, usuario_id)
    usuario = obtener(session, usuario_id)
    cambios = datos.model_dump(exclude_unset=True, exclude_none=True)
    actual = cambios.pop("contrasena_actual", None)

    if {"rol", "estado"} & cambios.keys() and quien.rol != Rol.administrador:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo un administrador puede cambiar el rol o el estado")
    if quien.id == usuario.id and any(cambios.get(c, getattr(usuario, c)) != getattr(usuario, c) for c in ("rol", "estado")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No puedes cambiar tu propio rol o estado")
    if "correo" in cambios:
        cambios["correo"] = cambios["correo"].lower()
        _comprobar_correo_libre(session, cambios["correo"], excepto_id=usuario.id)
    if "contrasena" in cambios:
        if quien.id != usuario.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo el dueño de la cuenta puede cambiar su contraseña")
        if actual is None or not verificar_contrasena(actual, usuario.contrasena):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "La contraseña actual no es correcta")
        cambios["contrasena"] = hashear_contrasena(cambios["contrasena"])

    antes = usuario.model_dump()
    usuario.sqlmodel_update(cambios)
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    for campo in ("rol", "estado"):
        if antes[campo] != getattr(usuario, campo):
            auditoria.registrar(session, "cambio_" + campo, quien.correo,
                                f"{usuario.correo}: {antes[campo].value} → {getattr(usuario, campo).value}",
                                alerta=campo == "rol" and usuario.rol == Rol.administrador)
    if quien.id != usuario.id and {"nombre", "correo"} & cambios.keys():
        auditoria.registrar(session, "edicion_usuario", quien.correo, f"Editó nombre o correo de {antes['correo']}")
    return usuario


def eliminar(session: Session, usuario_id: int, quien: Usuario) -> None:
    exigir_dueno_o_admin(quien, usuario_id)
    usuario = obtener(session, usuario_id)

    total = session.exec(
        select(func.count()).select_from(Imagen).where(Imagen.usuario_id == usuario.id)
    ).one()
    if total > 0:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"No se puede eliminar: el usuario tiene {total} imagen(es) registradas. "
            "Elimínalas primero o suspende al usuario.",
        )

    for sesion in session.exec(select(Sesion).where(Sesion.usuario_id == usuario.id)).all():
        session.delete(sesion)
    for reaccion in session.exec(select(Reaccion).where(Reaccion.usuario_id == usuario.id)).all():
        session.delete(reaccion)
    for reporte in session.exec(select(Reporte).where(Reporte.usuario_id == usuario.id)).all():
        session.delete(reporte)
    correo = usuario.correo
    session.delete(usuario)
    session.commit()
    auditoria.registrar(session, "usuario_eliminado", quien.correo, f"Eliminó la cuenta de {correo}")


def iniciar_sesion(session: Session, datos: Credenciales) -> tuple[Usuario, str]:
    correo = datos.correo.strip().lower()
    fallos, ultimo = _fallos.get(correo, (0, ahora()))
    if ahora() - ultimo >= BLOQUEO:
        fallos = 0
    if fallos >= MAX_FALLOS:
        auditoria.registrar(session, "login_fallido", correo, "Intento con la cuenta bloqueada")
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Demasiados intentos fallidos. Espera 15 minutos.")

    usuario = session.exec(select(Usuario).where(Usuario.correo == correo)).first()
    valida = verificar_contrasena(datos.contrasena, usuario.contrasena if usuario else _HASH_FALSO)
    if usuario is None or not valida:
        _fallos[correo] = (fallos + 1, ahora())
        auditoria.registrar(session, "login_fallido", correo,
                            "Correo no registrado" if usuario is None else "Contraseña incorrecta")
        if fallos + 1 == MAX_FALLOS:
            auditoria.registrar(session, "cuenta_bloqueada", correo,
                                f"{MAX_FALLOS} intentos fallidos: bloqueada 15 minutos", alerta=True)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos")
    _fallos.pop(correo, None)
    if usuario.estado == Estado.suspendido:
        auditoria.registrar(session, "login_fallido", correo, "Cuenta suspendida")
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tu cuenta está suspendida")
    token = abrir_sesion(session, usuario)
    auditoria.registrar(session, "login", correo)
    return usuario, token
