from fastapi import APIRouter

from db import SessionDep
from models import Evento
from services import auditoria
from services.seguridad import AdminActual

router = APIRouter(prefix="/auditoria", tags=["Auditoría"])


@router.get("", response_model=list[Evento])
def consultar_auditoria(session: SessionDep, _: AdminActual, solo_alertas: bool = False):
    return auditoria.listar(session, solo_alertas)
