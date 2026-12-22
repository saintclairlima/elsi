from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.core.configuracoes import configuracoes
from app.banco_dados.conexao import motor_banco
from app.rotas.autenticacao import roteador as roteador_autenticacao


@asynccontextmanager
async def ciclo_vida(aplicacao: FastAPI):
    # Inicialização da aplicação
    yield

    # Encerramento da aplicação
    await motor_banco.dispose()


aplicacao = FastAPI(
    title=configuracoes.nome_aplicacao,
    version=configuracoes.versao,
    lifespan=ciclo_vida
)

aplicacao.include_router(roteador_autenticacao)


@aplicacao.get("/health")
async def verificar_saude():
    resultado = {
        "aplicacao": "operacional",
        "banco_dados": "indisponivel"
    }

    try:
        async with motor_banco.connect() as conexao:
            await conexao.execute(text("SELECT 1"))

        resultado["banco_dados"] = "operacional"

        return resultado

    except Exception:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=503,
            detail=resultado
        )