import uuid

from datetime import datetime
from typing import Any

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.banco_dados.base import Base


class EventoSeguranca(Base):
    __tablename__ = "eventos_seguranca"

    __table_args__ = (
        Index(
            "ix_eventos_seguranca_usuario_id",
            "usuario_id"
        ),
        Index(
            "ix_eventos_seguranca_criado_em",
            "criado_em"
        ),
        Index(
            "ix_eventos_seguranca_dispositivo_id",
            "dispositivo_id"
        ),
        Index(
            "ix_eventos_seguranca_sessao_id",
            "sessao_id"
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True
    )

    dispositivo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("dispositivos.id", ondelete="SET NULL"),
        nullable=True
    )

    sessao_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("sessoes.id", ondelete="SET NULL"),
        nullable=True
    )

    tipo: Mapped[str] = mapped_column(
        String(60),
        nullable=False
    )

    dados: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}"
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    usuario: Mapped["Usuario | None"] = relationship(
        back_populates="eventos_seguranca"
    )

    dispositivo: Mapped["Dispositivo | None"] = relationship(
        back_populates="eventos_seguranca"
    )

    sessao: Mapped["Sessao | None"] = relationship(
        back_populates="eventos_seguranca"
    )

    def __repr__(self) -> str:
        return f"EventoSeguranca(id={self.id}, tipo={self.tipo!r})"