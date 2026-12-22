from pwdlib import PasswordHash
import hashlib
import secrets

from pwdlib import PasswordHash


# O pwdlib utiliza Argon2id como algoritmo recomendado.
gerenciador_senhas = PasswordHash.recommended()


def gerar_hash_senha(senha: str) -> str:
    """Gera o hash Argon2id de uma senha."""
    return gerenciador_senhas.hash(senha)

def verificar_senha(senha: str, senha_hash: str) -> bool:
    """Verifica se uma senha corresponde ao hash armazenado."""
    return gerenciador_senhas.verify(senha, senha_hash)

def gerar_token_sessao() -> str:
    """Gera um token aleatório e criptograficamente seguro."""
    return secrets.token_urlsafe(48)


def gerar_hash_token(token: str) -> str:
    """Gera o SHA-256 de um token de sessão."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
