from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Prioridade, Status

class ColetaCreate(BaseModel):
   """Entrada do cadastro. Também serve de schema de ferramenta para um LLM."""

   model_config = ConfigDict(
      str_strip_whitespace=True,  # "  Loja  " → "Loja"; "   " → "" (e aí o min_length recusa)
      extra="forbid",             # campo desconhecido = erro (o LLM não pode inventar campos)
   )

   nome_cliente: str = Field(min_length=1, max_length=120, description="Nome do cliente da coleta")
   endereco: str = Field(min_length=1, max_length=255, description="Endereço completo de retirada")
   quantidade_pacotes: int = Field(gt=0, le=10_000, description="Quantidade de pacotes a coletar")
   prioridade: Prioridade = Field(description="Prioridade da coleta")


class ColetaOut(BaseModel):
   """DTO de saída: o que as camadas de cima enxergam de uma coleta."""

   model_config = ConfigDict(from_attributes=True)  # permite criar a partir do objeto do ORM

   id: int
   nome_cliente: str
   endereco: str
   quantidade_pacotes: int
   prioridade: Prioridade
   status: Status
   criado_em: datetime