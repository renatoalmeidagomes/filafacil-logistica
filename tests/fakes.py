from datetime import datetime, timezone

from app.models import Coleta, Prioridade, Status


class RepositorioFalso:
   """Fake: mesma interface do ColetaRepository, guardando em memória."""

   def __init__(self) -> None:
      self._dados: dict[int, Coleta] = {}
      self._proximo_id = 1

   def adicionar(self, **campos) -> Coleta:
      coleta = Coleta(
         **campos,
         id=self._proximo_id,
         status=Status.PENDENTE,
         criado_em=datetime.now(timezone.utc),
      )
      self._dados[coleta.id] = coleta
      self._proximo_id += 1
      return coleta

   def listar(self, ordenar_por: str = "id") -> list[Coleta]:
      chaves = {"id": lambda c: c.id, "data": lambda c: (c.criado_em, c.id)}
      if ordenar_por not in chaves:
         raise ValueError(f"Ordenação inválida: {ordenar_por!r}")
      return sorted(self._dados.values(), key=chaves[ordenar_por])

   def buscar_por_id(self, coleta_id: int) -> Coleta | None:
      return self._dados.get(coleta_id)

   def filtrar(self, *, status: Status | None = None,
               prioridade: Prioridade | None = None, nome: str | None = None) -> list[Coleta]:
      return [
         c for c in self.listar()
         if (status is None or c.status == status)
         and (prioridade is None or c.prioridade == prioridade)
         and (not nome or nome.lower() in c.nome_cliente.lower())
      ]

   def atualizar_status(self, coleta_id: int, novo_status: Status) -> Coleta | None:
      coleta = self._dados.get(coleta_id)
      if coleta is None:
         return None
      coleta.status = novo_status
      return coleta

   def remover(self, coleta_id: int) -> bool:
      return self._dados.pop(coleta_id, None) is not None