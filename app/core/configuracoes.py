from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracoes(BaseSettings):
    nome_aplicacao: str = "Elsi API"
    versao: str = "0.1.0"
    ambiente: str = "desenvolvimento"

    endereco_banco: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )


def obter_configuracoes() -> Configuracoes:
    return Configuracoes()


configuracoes = obter_configuracoes()