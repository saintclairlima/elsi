
import asyncio
import uuid
from getpass import getpass

from sqlalchemy import select

from app.banco_dados.conexao import fabricante_sessoes, motor_banco
from app.modelos import Usuario, Dispositivo, Sessao
from app.servicos.autenticacao import (
    autenticar_usuario,
    obter_ou_criar_dispositivo,
    criar_sessao,
    validar_sessao
)


async def executar_testes():

    async with fabricante_sessoes() as sessao:

        # 1. Testar autenticação correta.
        usuario = await autenticar_usuario(
            sessao,
            "Rob",
            getpass("Digite a senha de Rob: ")
        )

        assert usuario is not None, "Falha na autenticação correta."
        print("[OK] Autenticação correta.")

        # 2. Testar senha incorreta.
        usuario_invalido = await autenticar_usuario(
            sessao,
            "Rob",
            "SenhaCompletamenteErrada"
        )

        assert usuario_invalido is None
        print("[OK] Senha incorreta rejeitada.")

        # 3. Criar um dispositivo de teste.
        identificador = uuid.uuid4()

        dispositivo = await obter_ou_criar_dispositivo(
            sessao=sessao,
            usuario=usuario,
            identificador_instalacao=identificador,
            nome="Dispositivo de teste",
            tipo="teste"
        )

        await sessao.flush()

        print("[OK] Dispositivo criado.")

        # 4. Criar uma sessão.
        token, registro_sessao = await criar_sessao(
            sessao,
            dispositivo
        )

        await sessao.commit()

        assert token
        assert registro_sessao.token_hash != token

        print("[OK] Sessão criada.")
        print("[OK] Token original diferente do hash armazenado.")

        # 5. Validar a sessão.
        sessao_validada = await validar_sessao(
            sessao,
            token
        )

        assert sessao_validada is not None

        await sessao.commit()

        print("[OK] Sessão válida reconhecida.")

        # 6. Testar token inválido.
        sessao_invalida = await validar_sessao(
            sessao,
            "token_inexistente"
        )

        assert sessao_invalida is None

        print("[OK] Token inválido rejeitado.")

        # 7. Verificar que o token armazenado não é o original.
        resultado = await sessao.execute(
            select(Sessao).where(
                Sessao.id == registro_sessao.id
            )
        )

        registro = resultado.scalar_one()

        assert registro.token_hash != token

        print("[OK] Banco armazena somente o hash do token.")

    await motor_banco.dispose()


if __name__ == "__main__":
    asyncio.run(executar_testes())
