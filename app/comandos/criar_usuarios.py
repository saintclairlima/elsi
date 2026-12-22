
import asyncio
import hmac
from getpass import getpass

from sqlalchemy import func, select, text

from app.banco_dados.conexao import fabricante_sessoes, motor_banco
from app.core.seguranca import gerar_hash_senha
from app.modelos import Usuario


def solicitar_nome(numero: int) -> str:
    while True:
        nome = input(f"Nome do usuário {numero}: ").strip()

        if not nome:
            print("O nome não pode ficar vazio.")
            continue

        if len(nome) > 100:
            print("O nome deve ter no máximo 100 caracteres.")
            continue

        return nome


def solicitar_senha(numero: int) -> str:
    while True:
        senha = getpass(f"Senha do usuário {numero} (mínimo 12 caracteres): ")

        if len(senha) < 12:
            print("A senha precisa ter pelo menos 12 caracteres.")
            continue

        if len(senha.encode("utf-8")) > 1024:
            print("A senha é muito longa.")
            continue

        confirmacao = getpass("Confirme a senha: ")

        if not hmac.compare_digest(senha, confirmacao):
            print("As senhas não correspondem.")
            continue

        return senha


async def cadastrar_usuarios(
    nomes: list[str],
    senhas: list[str]
) -> None:

    usuarios = [
        Usuario(
            nome=nomes[i],
            senha_hash=gerar_hash_senha(senhas[i])
        )
        for i in range(2)
    ]

    async with fabricante_sessoes() as sessao:
        async with sessao.begin():

            # Impede que duas execuções simultâneas provisionem
            # as contas ao mesmo tempo.
            await sessao.execute(
                text("SELECT pg_advisory_xact_lock(1162625865)")
            )

            quantidade = await sessao.scalar(
                select(func.count()).select_from(Usuario)
            )

            if quantidade != 0:
                raise RuntimeError(
                    "Já existem usuários cadastrados. "
                    "O provisionamento inicial foi interrompido."
                )

            sessao.add_all(usuarios)


async def executar() -> None:
    try:
        print("Provisionamento inicial do Elsi")
        print("--------------------------------")

        nomes = [
            solicitar_nome(1),
            solicitar_nome(2)
        ]

        senhas = [
            solicitar_senha(1),
            solicitar_senha(2)
        ]

        if nomes[0] == nomes[1]:
            print(
                "\nAviso: os dois usuários possuem o mesmo nome. "
                "Isso é permitido, pois o nome não é um identificador único."
            )

        confirmacao = input(
            "\nConfirma o cadastro dos dois usuários? (s/N): "
        ).strip().lower()

        if confirmacao != "s":
            print("Operação cancelada.")
            return

        await cadastrar_usuarios(nomes, senhas)

        print("\nOs dois usuários foram cadastrados com sucesso.")

    except RuntimeError as erro:
        print(f"\nNão foi possível realizar o cadastro: {erro}")

    except Exception as erro:
        # Não exibe dados potencialmente sensíveis da conexão.
        print(
            "\nOcorreu um erro durante o provisionamento: "
            f"{type(erro).__name__}."
        )
        print("Verifique a conexão com o banco e os registros do terminal.")

    finally:
        await motor_banco.dispose()


def main() -> None:
    asyncio.run(executar())


if __name__ == "__main__":
    main()
