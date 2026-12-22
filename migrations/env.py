import asyncio

from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from app.core.configuracoes import configuracoes
from app.banco_dados.base import Base
import app.modelos


# Configuração do Alembic
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Metadados dos modelos
metadados = Base.metadata


# Carrega a conexão do arquivo .env
config.set_main_option(
    "sqlalchemy.url",
    configuracoes.endereco_banco.replace("%", "%%")
)


def executar_migracoes_offline() -> None:
    """Executa migrações sem estabelecer conexão com o banco."""

    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=metadados,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


def executar_migracoes_online_com_conexao(
    conexao: Connection
) -> None:
    """Executa migrações utilizando uma conexão existente."""

    context.configure(
        connection=conexao,
        target_metadata=metadados,
        compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


async def executar_migracoes_online() -> None:
    """Cria conexão assíncrona e executa as migrações."""

    motor = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool
    )

    async with motor.connect() as conexao:
        await conexao.run_sync(
            executar_migracoes_online_com_conexao
        )

    await motor.dispose()


if context.is_offline_mode():
    executar_migracoes_offline()
else:
    asyncio.run(executar_migracoes_online())