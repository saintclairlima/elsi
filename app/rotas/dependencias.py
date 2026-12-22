
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.banco_dados.conexao import obter_sessao
from app.modelos import Sessao
from app.servicos.autenticacao import validar_sessao


esquema_bearer = HTTPBearer(auto_error=False)


async def obter_sessao_autenticada(
    credenciais: HTTPAuthorizationCredentials | None = Depends(
        esquema_bearer
    ),
    sessao: AsyncSession = Depends(obter_sessao)
) -> Sessao:

    if credenciais is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação necessária.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    registro = await validar_sessao(
        sessao,
        credenciais.credentials
    )

    if registro is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida ou expirada.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Persiste a atualização do último uso.
    await sessao.commit()

    return registro
