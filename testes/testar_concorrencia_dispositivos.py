
import asyncio
import uuid

from sqlalchemy import select

from app.banco_dados.conexao import fabricante_sessoes, motor_banco
from app.modelos import Usuario, Dispositivo
from app.servicos.autenticacao import obter_ou_criar_dispositivo


async def registrar_dispositivo(
    usuario_id: uuid.UUID,
    identificador: uuid.UUID
) -> uuid.UUID:

    async with fabricante_sessoes() as sessao:
        async with sessao.begin():

            usuario = await sessao.get(Usuario, usuario_id)
            if usuario is None:
                raise ValueError("Usuário não encontrado.")

            dispositivo = await obter_ou_criar_dispositivo(
                sessao=sessao,
                usuario=usuario,
                identificador_instalacao=identificador,
                nome="Dispositivo concorrente",
                tipo="teste"
            )

            return dispositivo.id


async def executar_testes():

    async with fabricante_sessoes() as sessao:
        resultado = await sessao.execute(
            select(Usuario).where(Usuario.nome == "Rob")
        )
        usuario = resultado.scalar_one()

    identificador = uuid.uuid4()

    # Duas operações simultâneas para a mesma instalação.
    resultados = await asyncio.gather(
        registrar_dispositivo(usuario.id, identificador),
        registrar_dispositivo(usuario.id, identificador)
    )

    assert resultados[0] == resultados[1]

    async with fabricante_sessoes() as sessao:
        resultado = await sessao.execute(
            select(Dispositivo).where(
                Dispositivo.usuario_id == usuario.id,
                Dispositivo.identificador_instalacao == identificador
            )
        )

        dispositivos = resultado.scalars().all()

        assert len(dispositivos) == 1

    print("[OK] Duas requisições simultâneas concluídas.")
    print("[OK] Ambas recuperaram o mesmo dispositivo.")
    print("[OK] Apenas um registro foi criado.")

    await motor_banco.dispose()


if __name__ == "__main__":
    asyncio.run(executar_testes())
