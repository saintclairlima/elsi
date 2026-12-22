
import uuid
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as inserir_postgresql
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modelos import Dispositivo, EventoSeguranca, Sessao, Usuario
from app.core.seguranca import (
    verificar_senha,
    gerar_token_sessao,
    gerar_hash_token
)


# Duração inicial de uma sessão: 30 dias.
DURACAO_SESSAO_DIAS = 30


async def autenticar_usuario(
    sessao: AsyncSession,
    nome: str,
    senha: str
) -> Usuario | None:
    """Valida as credenciais do usuário."""

    resultado = await sessao.execute(
        select(Usuario).where(
            Usuario.nome == nome,
            Usuario.ativo.is_(True)
        )
    )

    usuario = resultado.scalar_one_or_none()

    if usuario is None:
        return None

    if not verificar_senha(senha, usuario.senha_hash):
        return None

    return usuario



async def obter_ou_criar_dispositivo(
    sessao: AsyncSession,
    usuario: Usuario,
    identificador_instalacao: uuid.UUID,
    nome: str,
    tipo: str
) -> Dispositivo:
    """Recupera um dispositivo ou registra uma nova instalação."""

    comando = (
        inserir_postgresql(Dispositivo)
        .values(
            usuario_id=usuario.id,
            identificador_instalacao=identificador_instalacao,
            nome=nome,
            tipo=tipo
        )
        .on_conflict_do_nothing(
            constraint="uq_dispositivos_usuario_instalacao"
        )
        .returning(Dispositivo)
    )

    resultado = await sessao.execute(comando)
    dispositivo = resultado.scalar_one_or_none()

    if dispositivo is None:
        # Outro processo já cadastrou essa instalação.
        resultado = await sessao.execute(
            select(Dispositivo).where(
                Dispositivo.usuario_id == usuario.id,
                Dispositivo.identificador_instalacao
                == identificador_instalacao
            )
        )

        dispositivo = resultado.scalar_one_or_none()

    if dispositivo is None:
        raise RuntimeError(
            "Não foi possível recuperar o dispositivo após a inserção."
        )

    if dispositivo.revogado_em is not None:
        raise ValueError("Este dispositivo foi revogado.")

    dispositivo.nome = nome
    dispositivo.tipo = tipo

    await sessao.flush()

    return dispositivo



async def criar_sessao(
    sessao: AsyncSession,
    dispositivo: Dispositivo
) -> tuple[str, Sessao]:
    """Cria uma sessão e retorna o token original e o registro."""

    token = gerar_token_sessao()
    token_hash = gerar_hash_token(token)

    agora = datetime.now(timezone.utc)

    nova_sessao = Sessao(
        dispositivo_id=dispositivo.id,
        token_hash=token_hash,
        expira_em=agora + timedelta(days=DURACAO_SESSAO_DIAS)
    )

    sessao.add(nova_sessao)

    dispositivo.ultimo_acesso = agora

    await sessao.flush()

    return token, nova_sessao


async def validar_sessao(
    sessao: AsyncSession,
    token: str
) -> Sessao | None:
    """Localiza e valida uma sessão pelo token recebido."""

    token_hash = gerar_hash_token(token)
    agora = datetime.now(timezone.utc)

    resultado = await sessao.execute(
        select(Sessao)
        .join(Dispositivo)
        .join(Usuario)
        .options(
            selectinload(Sessao.dispositivo)
            .selectinload(Dispositivo.usuario)
        )
        .where(
            Sessao.token_hash == token_hash,
            Sessao.revogada_em.is_(None),
            Sessao.expira_em > agora,
            Dispositivo.revogado_em.is_(None),
            Usuario.ativo.is_(True)
        )
    )

    sessao_atual = resultado.scalar_one_or_none()

    if sessao_atual is None:
        return None

    sessao_atual.ultimo_uso = agora
    sessao_atual.dispositivo.ultimo_acesso = agora

    return sessao_atual


async def revogar_sessao(
    sessao: AsyncSession,
    usuario_id: uuid.UUID,
    sessao_id: uuid.UUID
) -> bool:
    """Revoga uma sessão pertencente ao usuário informado."""

    resultado = await sessao.execute(
        select(Sessao)
        .join(Dispositivo)
        .where(
            Sessao.id == sessao_id,
            Dispositivo.usuario_id == usuario_id,
            Sessao.revogada_em.is_(None)
        )
    )

    registro = resultado.scalar_one_or_none()

    if registro is None:
        return False

    agora = datetime.now(timezone.utc)
    registro.revogada_em = agora

    sessao.add(EventoSeguranca(
        usuario_id=usuario_id,
        dispositivo_id=registro.dispositivo_id,
        sessao_id=registro.id,
        tipo="sessao.revogada",
        dados={}
    ))

    await sessao.flush()
    return True


async def revogar_dispositivo(
    sessao: AsyncSession,
    usuario_id: uuid.UUID,
    dispositivo_id: uuid.UUID
) -> bool:
    """Revoga um dispositivo e todas as suas sessões."""

    resultado = await sessao.execute(
        select(Dispositivo).where(
            Dispositivo.id == dispositivo_id,
            Dispositivo.usuario_id == usuario_id,
            Dispositivo.revogado_em.is_(None)
        )
    )

    dispositivo = resultado.scalar_one_or_none()

    if dispositivo is None:
        return False

    agora = datetime.now(timezone.utc)
    dispositivo.revogado_em = agora

    resultado = await sessao.execute(
        select(Sessao).where(
            Sessao.dispositivo_id == dispositivo.id,
            Sessao.revogada_em.is_(None)
        )
    )

    sessoes = resultado.scalars().all()

    for registro in sessoes:
        registro.revogada_em = agora

        sessao.add(EventoSeguranca(
            usuario_id=usuario_id,
            dispositivo_id=dispositivo.id,
            sessao_id=registro.id,
            tipo="sessao.revogada",
            dados={"motivo": "dispositivo.revogado"}
        ))

    sessao.add(EventoSeguranca(
        usuario_id=usuario_id,
        dispositivo_id=dispositivo.id,
        tipo="dispositivo.revogado",
        dados={"sessoes_revogadas": len(sessoes)}
    ))

    await sessao.flush()
    return True


async def revogar_todas_sessoes_usuario(
    sessao: AsyncSession,
    usuario_id: uuid.UUID
) -> int:
    """Revoga todas as sessões ativas de um usuário."""

    resultado = await sessao.execute(
        select(Sessao)
        .join(Dispositivo)
        .where(
            Dispositivo.usuario_id == usuario_id,
            Sessao.revogada_em.is_(None)
        )
    )

    sessoes = resultado.scalars().all()
    agora = datetime.now(timezone.utc)

    for registro in sessoes:
        registro.revogada_em = agora

        sessao.add(EventoSeguranca(
            usuario_id=usuario_id,
            dispositivo_id=registro.dispositivo_id,
            sessao_id=registro.id,
            tipo="sessao.revogada",
            dados={"motivo": "todas_sessoes_usuario"}
        ))

    sessao.add(EventoSeguranca(
        usuario_id=usuario_id,
        tipo="usuario.todas_sessoes_revogadas",
        dados={"quantidade": len(sessoes)}
    ))

    await sessao.flush()
    return len(sessoes)


async def revogar_todos_acessos_globalmente(
    sessao: AsyncSession,
    usuario_id: uuid.UUID,
    senha: str,
    confirmacao: str
) -> dict[str, int]:
    """
    Revoga todas as sessões e dispositivos dos dois usuários.

    Exige senha atual e confirmação textual explícita.
    """

    confirmacao_exigida = "REVOGAR TODOS OS ACESSOS"

    if not secrets.compare_digest(
        confirmacao,
        confirmacao_exigida
    ):
        raise ValueError("Confirmação inválida.")

    resultado = await sessao.execute(
        select(Usuario).where(
            Usuario.id == usuario_id,
            Usuario.ativo.is_(True)
        )
    )

    usuario = resultado.scalar_one_or_none()

    if usuario is None or not verificar_senha(
        senha,
        usuario.senha_hash
    ):
        raise ValueError("Autenticação não autorizada.")

    agora = datetime.now(timezone.utc)

    # Recupera todas as sessões ainda ativas.
    resultado = await sessao.execute(
        select(Sessao).where(
            Sessao.revogada_em.is_(None)
        )
    )

    sessoes = resultado.scalars().all()

    for registro in sessoes:
        registro.revogada_em = agora

    # Recupera todos os dispositivos ainda ativos.
    resultado = await sessao.execute(
        select(Dispositivo).where(
            Dispositivo.revogado_em.is_(None)
        )
    )

    dispositivos = resultado.scalars().all()

    for dispositivo in dispositivos:
        dispositivo.revogado_em = agora

    # Um evento registra a operação global e sua autoria.
    sessao.add(EventoSeguranca(
        usuario_id=usuario.id,
        tipo="seguranca.revogacao_global",
        dados={
            "sessoes_revogadas": len(sessoes),
            "dispositivos_revogados": len(dispositivos)
        }
    ))

    await sessao.flush()

    return {
        "sessoes_revogadas": len(sessoes),
        "dispositivos_revogados": len(dispositivos)
    }
