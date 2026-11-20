from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Identity, Integer, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import Prioridade, Status

def _coluna_enum(tipo: type, nome: str) -> SAEnum:
   """Enum guardado como VARCHAR + CHECK, gravando o VALOR ('alta'), não o nome ('ALTA')."""
   return SAEnum(
      tipo,
      name=nome,
      native_enum=False,                                 # VARCHAR + CHECK em vez de CREATE TYPE do Postgres
      create_constraint=True,                            # gera o CHECK (status IN ('pendente', ...))
      length=20,
      values_callable=lambda e: [m.value for m in e],    # grava .value
      validate_strings=True,                             # recusa string fora do Enum já no Python
   )

class Coleta(Base):
   __tablename__ = "coletas"
   __table_args__ = (
      CheckConstraint("quantidade_pacotes > 0", name="ck_coletas_pacotes_positivo"),
      CheckConstraint("length(trim(nome_cliente)) > 0", name="ck_coletas_nome_nao_vazio"),
      CheckConstraint("length(trim(endereco)) > 0", name="ck_coletas_endereco_nao_vazio"),
   )

   id: Mapped[int] = mapped_column(Identity(), primary_key=True)
   nome_cliente: Mapped[str] = mapped_column(String(120), index=True) 
   endereco: Mapped[str] = mapped_column(String(255))
   quantidade_pacotes: Mapped[int] = mapped_column(Integer)
   prioridade: Mapped[Prioridade] = mapped_column(
      _coluna_enum(Prioridade, "prioridade_coleta"), index=True
   )
   status: Mapped[Status] = mapped_column(
      _coluna_enum(Status,"status_coleta"),
      default=Status.PENDENTE,
      server_default=Status.PENDENTE.value,
      index=True,
   )
   criado_em: Mapped[datetime] = mapped_column(
      DateTime(timezone=True), server_default=func.now(), index=True
   )

   def __repr__(self) -> str:
      return (
         f"<Coleta id={self.id} cliente={self.nome_cliente} "
         f"prioridade={self.prioridade} status={self.status}"
      )
