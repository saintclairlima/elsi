import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.banco_dados.base import Base


class Dispositivo(Base):
    __tablename__ = "dispositivos"

    __table_args__ = (
        UniqueConstraint(
            "usuario_id",
            "identificador_instalacao",
            name="uq_dispositivos_usuario_instalacao"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False
    )

    identificador_instalacao: Mapped[uuid.UUID] = mapped_column(
        nullable=False
    )

    nome: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    tipo: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    ultimo_acesso: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    revogado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    usuario: Mapped["Usuario"] = relationship(
        back_populates="dispositivos"
    )

    sessoes: Mapped[list["Sessao"]] = relationship(
        back_populates="dispositivo",
        passive_deletes=True
    )

    eventos_seguranca: Mapped[list["EventoSeguranca"]] = relationship(
        back_populates="dispositivo",
        passive_deletes=True
    )

    def __repr__(self) -> str:
        return (
            f"Dispositivo(id={self.id}, "
            f"nome={self.nome!r}, tipo={self.tipo!r})"
        )