
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.banco_dados.conexao import obter_sessao
from app.esquemas import (
    LoginEntrada,
    LoginSaida,
    UsuarioAutenticado,
    DispositivoAutenticado
)
from app.esquemas import MinhaContaSaida
from app.esquemas.autenticacao import SessaoAutenticada
from app.modelos.sessao import Sessao
from app.rotas.dependencias import obter_sessao_autenticada
from app.servicos.autenticacao import revogar_sessao

from app.servicos.autenticacao import (
    autenticar_usuario,
    obter_ou_criar_dispositivo,
    criar_sessao
)


roteador = APIRouter(
    prefix="/autenticacao",
    tags=["Autenticação"]
)


@roteador.post(
    "/login",
    response_model=LoginSaida,
    status_code=status.HTTP_200_OK
)
async def realizar_login(
    dados: LoginEntrada,
    sessao: AsyncSession = Depends(obter_sessao)
):
    """Autentica o usuário e cria uma sessão para o dispositivo."""

    try:
        async with sessao.begin():

            # 1. Validar as credenciais.
            usuario = await autenticar_usuario(
                sessao,
                dados.nome,
                dados.senha
            )

            if usuario is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Credenciais inválidas."
                )

            # 2. Recuperar ou cadastrar o dispositivo.
            dispositivo = await obter_ou_criar_dispositivo(
                sessao=sessao,
                usuario=usuario,
                identificador_instalacao=dados.identificador_instalacao,
                nome=dados.nome_dispositivo,
                tipo=dados.tipo_dispositivo
            )

            # 3. Criar uma nova sessão.
            token, registro_sessao = await criar_sessao(
                sessao,
                dispositivo
            )

            # 4. Preparar a resposta.
            resposta = LoginSaida(
                token=token,
                expira_em=registro_sessao.expira_em,
                usuario=UsuarioAutenticado(
                    id=usuario.id,
                    nome=usuario.nome
                ),
                dispositivo=DispositivoAutenticado(
                    id=dispositivo.id,
                    nome=dispositivo.nome,
                    tipo=dispositivo.tipo
                )
            )

        # A transação já foi confirmada neste ponto.
        return resposta

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Não foi possível utilizar este dispositivo."
        )



@roteador.get(
    "/eu",
    response_model=MinhaContaSaida
)
async def consultar_usuario_autenticado(
    registro: Sessao = Depends(obter_sessao_autenticada)
):
    """Retorna os dados do usuário, dispositivo e sessão atual."""

    usuario = registro.dispositivo.usuario
    dispositivo = registro.dispositivo

    return MinhaContaSaida(
        usuario=UsuarioAutenticado(
            id=usuario.id,
            nome=usuario.nome
        ),
        dispositivo=DispositivoAutenticado(
            id=dispositivo.id,
            nome=dispositivo.nome,
            tipo=dispositivo.tipo
        ),
        sessao=SessaoAutenticada(
            id=registro.id,
            criada_em=registro.criada_em,
            expira_em=registro.expira_em,
            ultimo_uso=registro.ultimo_uso
        )
    )



@roteador.post("/logout", status_code=204)
async def realizar_logout(
    registro: Sessao = Depends(obter_sessao_autenticada),
    sessao: AsyncSession = Depends(obter_sessao)
):
    """Encerra a sessão atual."""

    async with sessao.begin():
        await revogar_sessao(
            sessao=sessao,
            usuario_id=registro.dispositivo.usuario_id,
            sessao_id=registro.id
        )

    return None
