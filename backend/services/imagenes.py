from fastapi import HTTPException, UploadFile, status
from sqlmodel import Session, col, func, select
from models import Imagen, Reaccion, Reporte, TipoReaccion, Usuario
from schemas import ImagenActualizar, Reacciones, ReporteCrear
from services import archivos, auditoria, categorias
from services.seguridad import exigir_dueno_o_admin


def listar(
    session: Session,
    categoria_id: int | None = None,
    usuario_id: int | None = None,
) -> list[Imagen]:
    consulta = select(Imagen).order_by(col(Imagen.fecha_registro).desc(), col(Imagen.id).desc())
    if categoria_id is not None:
        consulta = consulta.where(Imagen.categoria_id == categoria_id)
    if usuario_id is not None:
        consulta = consulta.where(Imagen.usuario_id == usuario_id)
    return list(session.exec(consulta).all())


def obtener(session: Session, imagen_id: int) -> Imagen:
    imagen = session.get(Imagen, imagen_id)
    if imagen is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"La imagen {imagen_id} no existe")
    return imagen


def crear(
    session: Session,
    titulo: str,
    descripcion: str | None,
    categoria_id: int,
    usuario_id: int,
    archivo: UploadFile,
    permite_guardar: bool,
) -> Imagen:
    categorias.obtener(session, categoria_id)
    nombre_archivo = archivos.guardar_imagen(archivo)
    imagen = Imagen(
        titulo=titulo,
        nombre_archivo=nombre_archivo,
        descripcion=descripcion or None,
        permite_guardar=permite_guardar,
        categoria_id=categoria_id,
        usuario_id=usuario_id,
    )
    session.add(imagen)
    try:
        session.commit()
    except Exception:
        session.rollback()
        archivos.borrar_imagen(nombre_archivo)
        raise
    session.refresh(imagen)
    return imagen


def actualizar(session: Session, imagen_id: int, datos: ImagenActualizar, usuario: Usuario) -> Imagen:
    imagen = obtener(session, imagen_id)
    exigir_dueno_o_admin(usuario, imagen.usuario_id)
    cambios = datos.model_dump(exclude_unset=True)
    for campo in ("titulo", "categoria_id", "permite_guardar"):
        if cambios.get(campo) is None:
            cambios.pop(campo, None)
    if "categoria_id" in cambios:
        categorias.obtener(session, cambios["categoria_id"])
    if "descripcion" in cambios:
        cambios["descripcion"] = cambios["descripcion"] or None
    if cambios.get("permite_guardar") is False:
        guardadas_ajenas = select(Reaccion).where(
            Reaccion.imagen_id == imagen.id,
            Reaccion.tipo == TipoReaccion.guardada,
            Reaccion.usuario_id != imagen.usuario_id,
        )
        for reaccion in session.exec(guardadas_ajenas).all():
            session.delete(reaccion)

    imagen.sqlmodel_update(cambios)
    session.add(imagen)
    session.commit()
    session.refresh(imagen)
    return imagen


def eliminar(session: Session, imagen_id: int, usuario: Usuario) -> None:
    imagen = obtener(session, imagen_id)
    exigir_dueno_o_admin(usuario, imagen.usuario_id)
    archivos.borrar_imagen(imagen.nombre_archivo)
    for reaccion in session.exec(select(Reaccion).where(Reaccion.imagen_id == imagen.id)).all():
        session.delete(reaccion)
    _borrar_reportes(session, imagen.id)
    ajena, detalle = imagen.usuario_id != usuario.id, f"Eliminó «{imagen.titulo}» de {imagen.usuario.correo}"
    session.delete(imagen)
    session.commit()
    if ajena:
        auditoria.registrar(session, "imagen_eliminada", usuario.correo, detalle)


def _borrar_reportes(session: Session, imagen_id: int | None) -> None:
    for reporte in session.exec(select(Reporte).where(Reporte.imagen_id == imagen_id)).all():
        session.delete(reporte)


def reportar(session: Session, imagen_id: int, datos: ReporteCrear, usuario: Usuario) -> None:
    imagen = obtener(session, imagen_id)
    if imagen.usuario_id == usuario.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No puedes reportar tu propia imagen")
    if session.get(Reporte, {"usuario_id": usuario.id, "imagen_id": imagen_id}) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya reportaste esta imagen")
    assert usuario.id is not None
    session.add(Reporte(usuario_id=usuario.id, imagen_id=imagen_id, motivo=datos.motivo, detalle=datos.detalle or None))
    session.commit()


def reportes(session: Session) -> list[Reporte]:
    return list(session.exec(select(Reporte).order_by(col(Reporte.fecha).desc())).all())


def descartar_reportes(session: Session, imagen_id: int, admin: Usuario) -> None:
    imagen = obtener(session, imagen_id)
    _borrar_reportes(session, imagen.id)
    session.commit()
    auditoria.registrar(session, "reportes_descartados", admin.correo, f"Dejó pasar «{imagen.titulo}»")


def guardadas(session: Session, usuario: Usuario) -> list[Imagen]:
    consulta = (
        select(Imagen)
        .join(Reaccion, col(Reaccion.imagen_id) == col(Imagen.id))
        .where(Reaccion.usuario_id == usuario.id, Reaccion.tipo == TipoReaccion.guardada)
        .order_by(col(Imagen.fecha_registro).desc())
    )
    return list(session.exec(consulta).all())


def reacciones(session: Session, imagen_id: int, usuario: Usuario) -> Reacciones:
    obtener(session, imagen_id)
    mias = session.exec(
        select(Reaccion.tipo).where(Reaccion.imagen_id == imagen_id, Reaccion.usuario_id == usuario.id)
    ).all()
    total = session.exec(
        select(func.count()).select_from(Reaccion)
        .where(Reaccion.imagen_id == imagen_id, Reaccion.tipo == TipoReaccion.me_gusta)
    ).one()
    return Reacciones(me_gusta=total, mi_me_gusta=TipoReaccion.me_gusta in mias, guardada=TipoReaccion.guardada in mias)


def reaccionar(session: Session, imagen_id: int, tipo: TipoReaccion, usuario: Usuario, activa: bool) -> Reacciones:
    imagen = obtener(session, imagen_id)
    assert usuario.id is not None
    if activa and tipo == TipoReaccion.guardada and not imagen.permite_guardar and imagen.usuario_id != usuario.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "El autor no permite guardar esta imagen")
    clave = {"usuario_id": usuario.id, "imagen_id": imagen_id, "tipo": tipo}
    existente = session.get(Reaccion, clave)
    if activa and existente is None:
        session.add(Reaccion(**clave))
    elif not activa and existente is not None:
        session.delete(existente)
    session.commit()
    return reacciones(session, imagen_id, usuario)
