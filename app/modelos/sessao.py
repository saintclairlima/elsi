import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Index,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.banco_dados.base import Base


class Sessao(Base):
    __tablename__ = "sessoes"

    __table_args__ = (
        Index(
            "ix_sessoes_dispositivo_id",
            "dispositivo_id"
        ),
        Index(
            "ix_sessoes_expira_em",
            "expira_em"
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    dispositivo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dispositivos.id", ondelete="RESTRICT"),
        nullable=False
    )

    token_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True
    )

    criada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    expira_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    ultimo_uso: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    revogada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    dispositivo: Mapped["Dispositivo"] = relationship(
        back_populates="sessoes"
    )

    eventos_seguranca: Mapped[list["EventoSeguranca"]] = relationship(
        back_populates="sessao",
        passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"Sessao(id={self.id}, dispositivo_id={self.dispositivo_id})"