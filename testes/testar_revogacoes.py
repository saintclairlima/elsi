
import asyncio
import uuid

from sqlalchemy import select

from app.banco_dados.conexao import fabricante_sessoes, motor_banco
from app.modelos import Usuario, Dispositivo, Sessao, EventoSeguranca

from app.servicos.autenticacao import (
    criar_sessao,
    obter_ou_criar_dispositivo,
    validar_sessao,
    revogar_sessao,
    revogar_dispositivo,
    revogar_todas_sessoes_usuario,
    revogar_todos_acessos_globalmente
)


async def executar_testes():

    async with fabricante_sessoes() as sessao:

        resultado = await sessao.execute(
            select(Usuario).order_by(Usuario.nome)
        )
        usuarios = resultado.scalars().all()

        assert len(usuarios) == 2, "Esperados exatamente dois usuários."

        rob = next(u for u in usuarios if u.nome == "Rob")
        voc = next(u for u in usuarios if u.nome == "Voc")

        # -------------------------------------------------
        # 1. Criar dispositivos e sessões de teste.
        # -------------------------------------------------

        dispositivo_rob = await obter_ou_criar_dispositivo(
            sessao, rob, uuid.uuid4(), "Teste Rob", "teste"
        )

        dispositivo_voc = await obter_ou_criar_dispositivo(
            sessao, voc, uuid.uuid4(), "Teste Voc", "teste"
        )

        token_rob_1, sessao_rob_1 = await criar_sessao(
            sessao, dispositivo_rob
        )

        token_rob_2, sessao_rob_2 = await criar_sessao(
            sessao, dispositivo_rob
        )

        token_voc, sessao_voc = await criar_sessao(
            sessao, dispositivo_voc
        )

        await sessao.commit()

        print("[OK] Dispositivos e sessões de teste criados.")

        # -------------------------------------------------
        # 2. Revogar uma sessão específica.
        # -------------------------------------------------

        resultado = await revogar_sessao(
            sessao, rob.id, sessao_rob_1.id
        )

        assert resultado is True

        await sessao.commit()

        assert await validar_sessao(sessao, token_rob_1) is None
        assert await validar_sessao(sessao, token_rob_2) is not None

        await sessao.commit()

        print("[OK] Revogação de sessão individual.")

        # -------------------------------------------------
        # 3. Impedir que Rob revogue sessão de Voc.
        # -------------------------------------------------

        resultado = await revogar_sessao(
            sessao, rob.id, sessao_voc.id
        )

        assert resultado is False

        assert await validar_sessao(sessao, token_voc) is not None

        await sessao.commit()

        print("[OK] Isolamento entre usuários.")

        # -------------------------------------------------
        # 4. Revogar um dispositivo inteiro.
        # -------------------------------------------------

        resultado = await revogar_dispositivo(
            sessao, rob.id, dispositivo_rob.id
        )

        assert resultado is True

        await sessao.commit()

        assert await validar_sessao(sessao, token_rob_2) is None
        assert await validar_sessao(sessao, token_voc) is not None

        await sessao.commit()

        print("[OK] Revogação de dispositivo e suas sessões.")

        # -------------------------------------------------
        # 5. Revogar todas as sessões de Voc.
        # -------------------------------------------------

        dispositivo_voc_2 = await obter_ou_criar_dispositivo(
            sessao, voc, uuid.uuid4(), "Segundo teste Voc", "teste"
        )

        token_voc_2, sessao_voc_2 = await criar_sessao(
            sessao, dispositivo_voc_2
        )

        await sessao.commit()

        quantidade = await revogar_todas_sessoes_usuario(
            sessao, voc.id
        )

        await sessao.commit()

        assert quantidade >= 2

        assert await validar_sessao(sessao, token_voc) is None
        assert await validar_sessao(sessao, token_voc_2) is None

        await sessao.commit()

        print("[OK] Revogação de todas as sessões do usuário.")

        # -------------------------------------------------
        # 6. Verificar registros de auditoria.
        # -------------------------------------------------

        resultado = await sessao.execute(
            select(EventoSeguranca).where(
                EventoSeguranca.usuario_id.in_([rob.id, voc.id])
            )
        )

        eventos = resultado.scalars().all()

        assert len(eventos) > 0

        print("[OK] Eventos de segurança registrados.")

    await motor_banco.dispose()


if __name__ == "__main__":
    asyncio.run(executar_testes())
