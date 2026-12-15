from contextvars import ContextVar
from datetime import timedelta

from sqlmodel import Session, col, func, select

from models import Evento, Nivel, ahora

IP_ACTUAL: ContextVar[str | None] = ContextVar("ip_actual", default=None)
VENTANA = timedelta(minutes=15)
MAX_FALLOS_IP = 10


def _guardar(session: Session, tipo: str, actor: str | None, ip: str | None, detalle: str, alerta: bool) -> None:
    evento = Evento(tipo=tipo, actor=actor[:120] if actor else None, ip=ip, detalle=detalle[:300],
                    nivel=Nivel.alerta if alerta else Nivel.info)
    session.add(evento)
    # Copia fuera de la base: en el EC2 va al journal del sistema, que el administrador de la app no puede tocar.
    print("AUDITORIA", evento.nivel.value, tipo, evento.actor or "-", ip or "-", evento.detalle, flush=True)


def registrar(session: Session, tipo: str, actor: str | None, detalle: str = "", alerta: bool = False) -> None:
    ip = IP_ACTUAL.get()
    _guardar(session, tipo, actor, ip, detalle, alerta)
    if tipo == "login_fallido" and ip:
        fallos = session.exec(select(func.count()).select_from(Evento).where(
            Evento.tipo == "login_fallido", Evento.ip == ip, Evento.fecha >= ahora() - VENTANA)).one()
        if fallos == MAX_FALLOS_IP:
            _guardar(session, "ataque_desde_ip", None, ip,
                     f"{fallos} inicios de sesión fallidos desde la misma IP en 15 minutos", True)
    session.commit()


def listar(session: Session, solo_alertas: bool) -> list[Evento]:
    consulta = select(Evento).order_by(col(Evento.id).desc()).limit(500)
    if solo_alertas:
        consulta = consulta.where(Evento.nivel == Nivel.alerta)
    return list(session.exec(consulta).all())
