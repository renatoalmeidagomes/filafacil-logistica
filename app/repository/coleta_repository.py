from sqlalchemy import select 

from app.database import get_session
from app.models import Coleta, Prioridade, Status

#Ordenações permitidas: whitelist (nunca montar ORDER BY com texto do usuario)
_ORDENACOES = {
   "id": (Coleta.id,),
   "data": (Coleta.criado_em, Coleta.id) # id para desempatar a ordenação.
}

def _escapar_like(texto: str) -> str:
   """Faz % e _ digitados pelo usuário serem tratados como texto, não curinga. """
   return texto.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")

class ColetaRepository:
   """Unico ponto de acesso a tabela de coletas."""

   def adicionar(
      self,
      *,
      nome_cliente: str,
      endereco: str,
      quantidade_pacotes: int,
      prioridade: Prioridade,
   ) -> Coleta :
      coleta = Coleta(
         nome_cliente=nome_cliente,
         endereco=endereco,
         quantidade_pacotes=quantidade_pacotes,
         prioridade=prioridade,
      )
      with get_session() as session:
         session.add(coleta)
         session.flush()         # envia o INSERT e recebe o id
         session.refresh(coleta) # recarrega o que o BANCO gerou (status, criado_em)
      return coleta

   def listar(self, ordenar_por: str = "id") -> list[Coleta]:
      colunas = _ORDENACOES.get(ordenar_por)
      if colunas is None:
         raise ValueError(f"Ordenação inválida: {ordenar_por!r}. Use: {list(_ORDENACOES)}")
      with get_session() as session:
         return list(session.scalars(select(Coleta).order_by(*colunas)))

   def buscar_por_id(self, coleta_id: int) -> Coleta | None:
      with get_session() as session:
         return session.get(Coleta, coleta_id)

   def filtrar(
         self,
         *,
         status: Status | None = None,
         prioridade: Prioridade | None = None,
         nome: str | None = None
   ) -> list[Coleta]:
      consulta = select(Coleta)
      if status is not None:
         consulta = consulta.where(Coleta.status == status)
      if prioridade is not None:
         consulta = consulta.where(Coleta.prioridade == prioridade)
      if nome:
         padrao = f"%{_escapar_like(nome.strip())}%"
         consulta = consulta.where(Coleta.nome_cliente.ilike(padrao, escape="\\"))
      consulta = consulta.order_by(Coleta.id)

      with get_session() as session:
         return list(session.scalars(consulta))

   def atualizar_status(self, coleta_id: int, novo_status: Status) -> Coleta | None:
      with get_session() as session:
         coleta = session.get(Coleta, coleta_id)
         if coleta is None: 
            return None
         coleta.status = novo_status   # só isso: a sessão detecta a mudança
      return coleta                    # o UPDATE saiu no commit, na saída do with

   def remover(Self, coleta_id: int) -> bool:
      with get_session() as session :
         coleta = session.get(Coleta, coleta_id)
         if coleta is None:
            return False
         session.delete(coleta)
         return True