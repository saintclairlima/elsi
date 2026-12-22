from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)

from app.core.configuracoes import configuracoes


motor_banco = create_async_engine(
    configuracoes.endereco_banco,
    echo=False,
    pool_pre_ping=True
)


fabricante_sessoes = async_sessionmaker(
    bind=motor_banco,
    class_=AsyncSession,
    expire_on_commit=False
)


async def obter_sessao():
    async with fabricante_sessoes() as sessao:
        yield sessao