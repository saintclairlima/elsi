import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    Boolean,
    DateTime,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.banco_dados.base import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    nome: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    senha_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    ativo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    dispositivos: Mapped[list["Dispositivo"]] = relationship(
        back_populates="usuario",
        passive_deletes=True
    )

    eventos_seguranca: Mapped[list["EventoSeguranca"]] = relationship(
        back_populates="usuario",
        passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"Usuario(id={self.id}, nome={self.nome!r})"