import json

from app.models.enums import Prioridade, Status
from app.service import ColetaCreate, ColetaService, ErroDominio


def titulo(texto: str) -> None:
   print(f"\n{'=' * 10} {texto} {'=' * 10}")


def tentar(descricao: str, acao) -> None:
   try:
      resultado = acao()
      print(f"✅ {descricao}\n   {resultado}")
   except ErroDominio as erro:
      print(f"❌ {descricao}\n   {type(erro).__name__}: {erro}")


def main() -> None:
   service = ColetaService()

   titulo("VALIDAÇÃO DO CADASTRO")
   tentar("tudo vazio", lambda: service.cadastrar({}))
   tentar("nome só com espaços e 0 pacotes", lambda: service.cadastrar(
      {"nome_cliente": "   ", "endereco": "Rua 1", "quantidade_pacotes": 0, "prioridade": "alta"}))
   tentar("pacotes = 'abc' e prioridade 'urgente'", lambda: service.cadastrar(
      {"nome_cliente": "Loja", "endereco": "Rua 1", "quantidade_pacotes": "abc", "prioridade": "urgente"}))
   tentar("campo extra inventado", lambda: service.cadastrar(
      {"nome_cliente": "Loja", "endereco": "Rua 1", "quantidade_pacotes": 1,
      "prioridade": "alta", "desconto": 10}))
   tentar("válido, com '3' em texto e espaços nas pontas", lambda: service.cadastrar(
      {"nome_cliente": "  Loja Central  ", "endereco": "Rua das Flores, 100",
      "quantidade_pacotes": "3", "prioridade": "alta"}))

   coleta_id = service.listar()[-1].id

   titulo("MÁQUINA DE ESTADOS")
   tentar("pendente → coletada (pulou etapa)", lambda: service.atualizar_status(coleta_id, Status.COLETADA))
   tentar("pendente → em_rota", lambda: service.atualizar_status(coleta_id, Status.EM_ROTA))
   tentar("em_rota → em_rota (idempotente)", lambda: service.atualizar_status(coleta_id, Status.EM_ROTA))
   tentar("em_rota → coletada", lambda: service.atualizar_status(coleta_id, Status.COLETADA))
   tentar("coletada → pendente (estado final)", lambda: service.atualizar_status(coleta_id, Status.PENDENTE))

   titulo("NÃO ENCONTRADO E FILTRO VAZIO")
   tentar("atualizar 999", lambda: service.atualizar_status(999, Status.EM_ROTA))
   tentar("remover 999", lambda: service.remover(999))
   tentar("filtrar sem nenhum filtro", lambda: service.filtrar())
   tentar("filtrar prioridade alta", lambda: service.filtrar(prioridade=Prioridade.ALTA))

   titulo("JSON SCHEMA (o que um LLM receberia como definição de ferramenta)")
   print(json.dumps(ColetaCreate.model_json_schema(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
   main()