import logging

from pydantic import ValidationError

from app.models.enums import Prioridade, Status
from app.repository import ColetaRepository
from app.service.exceptions import ColetaNaoEncontrada, DadosInvalidos, TransicaoInvalida
from app.service.schemas import ColetaCreate, ColetaOut

logger = logging.getLogger(__name__)

# Máquina de estados: estado atual → destinos permitidos
TRANSICOES: dict[Status, set[Status]] = {
   Status.PENDENTE: {Status.EM_ROTA, Status.CANCELADA},
   Status.EM_ROTA: {Status.COLETADA, Status.CANCELADA},
   Status.COLETADA: set(),    # estado final
   Status.CANCELADA: set(),   # estado final
}

# Tradução dos códigos de erro do Pydantic (o campo "type" é estável entre versões)
_MENSAGENS = {
   "missing": "é obrigatório",
   "string_too_short": "é obrigatório e não pode ficar vazio",
   "string_too_long": "excede o tamanho máximo",
   "int_parsing": "deve ser um número inteiro",
   "int_from_float": "deve ser um número inteiro",
   "greater_than": "deve ser maior que zero",
   "less_than_equal": "excede o valor máximo permitido",
   "enum": "valor inválido",
   "extra_forbidden": "campo não permitido",
}


def _traduzir(erro: ValidationError) -> list[str]:
   mensagens = []
   for e in erro.errors():
      campo = ".".join(str(parte) for parte in e["loc"])
      mensagens.append(f"{campo}: {_MENSAGENS.get(e['type'], e['msg'])}")
   return mensagens


class ColetaService:
   def __init__(self, repositorio: ColetaRepository | None = None) -> None:
      # Injeção de dependência: na T6, os testes passam um repositório falso
      self._repo = repositorio or ColetaRepository()

   def cadastrar(self, dados: dict) -> ColetaOut:
      try:
         entrada = ColetaCreate.model_validate(dados)
      except ValidationError as erro:
         campos = sorted({str(e["loc"][0]) for e in erro.errors()})
         logger.warning("cadastro_recusado", extra={"campos": campos}) 
         raise DadosInvalidos(_traduzir(erro)) from erro
      coleta = self._repo.adicionar(**entrada.model_dump())
      return ColetaOut.model_validate(coleta)

   def listar(self, ordenar_por: str = "id") -> list[ColetaOut]:
      try:
         coletas = self._repo.listar(ordenar_por)
      except ValueError as erro:
         raise DadosInvalidos([str(erro)]) from erro
      return [ColetaOut.model_validate(c) for c in coletas]

   def filtrar(
      self,
      *,
      status: Status | None = None,
      prioridade: Prioridade | None = None,
      nome: str | None = None,
   ) -> list[ColetaOut]:
      nome = nome.strip() if nome else None
      if status is None and prioridade is None and not nome:
         raise DadosInvalidos(["informe ao menos um filtro (status, prioridade ou nome)"])
      coletas = self._repo.filtrar(status=status, prioridade=prioridade, nome=nome)
      return [ColetaOut.model_validate(c) for c in coletas]

   def atualizar_status(self, coleta_id: int, novo_status: Status) -> ColetaOut:
      coleta = self._repo.buscar_por_id(coleta_id)
      if coleta is None:
         logger.warning("coleta_nao_encontrada", extra={"coleta_id": coleta_id, "acao": "atualizar_status"})
         raise ColetaNaoEncontrada(coleta_id)

      if coleta.status == novo_status:               # idempotente: nada a fazer
         return ColetaOut.model_validate(coleta)

      permitidos = TRANSICOES[coleta.status]
      if novo_status not in permitidos:
         logger.warning("transicao_recusada", extra={ "coleta_id": coleta_id, "de": coleta.status.value, "para": novo_status.value})
         raise TransicaoInvalida(
               coleta.status.value, novo_status.value, sorted(s.value for s in permitidos)
         )
      
      de = coleta.status.value
      atualizada = self._repo.atualizar_status(coleta_id, novo_status)
      if atualizada is None:                         # removida entre a busca e a atualização
         raise ColetaNaoEncontrada(coleta_id)
      logger.info("status_atualizado", extra={"coleta_id": coleta_id, "de": de, "para": novo_status.value})
      return ColetaOut.model_validate(atualizada)

   def remover(self, coleta_id: int) -> None:
      if not self._repo.remover(coleta_id):
         logger.warning("coleta_nao_encontrada", extra={"coleta_id": coleta_id, "acao": "remover"})
         raise ColetaNaoEncontrada(coleta_id)
      logger.info("coleta_removida", extra={"coleta_id": coleta_id}) 

   def buscar(self, coleta_id: int) -> ColetaOut:
      coleta = self._repo.buscar_por_id(coleta_id)
      if coleta is None:
         raise ColetaNaoEncontrada(coleta_id)
      return ColetaOut.model_validate(coleta)