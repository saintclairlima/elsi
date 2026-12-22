
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LoginEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    senha: str = Field(min_length=1, max_length=1024)

    identificador_instalacao: uuid.UUID
    nome_dispositivo: str = Field(min_length=1, max_length=100)
    tipo_dispositivo: str = Field(min_length=1, max_length=30)


class UsuarioAutenticado(BaseModel):
    id: uuid.UUID
    nome: str


class DispositivoAutenticado(BaseModel):
    id: uuid.UUID
    nome: str
    tipo: str


class LoginSaida(BaseModel):
    token: str
    tipo_token: str = "Bearer"
    expira_em: datetime

    usuario: UsuarioAutenticado
    dispositivo: DispositivoAutenticado



class SessaoAutenticada(BaseModel):
    id: uuid.UUID
    criada_em: datetime
    expira_em: datetime
    ultimo_uso: datetime | None


class MinhaContaSaida(BaseModel):
    usuario: UsuarioAutenticado
    dispositivo: DispositivoAutenticado
    sessao: SessaoAutenticada

