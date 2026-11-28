import logging

from enum import Enum
from typing import TypeVar

from app.models.enums import Prioridade, Status
from app.service import TRANSICOES, ColetaOut, ColetaService, ErroDominio

E = TypeVar("E", bound=Enum)

logger = logging.getLogger(__name__)

class EntradaInvalida(Exception):
   """Erro de digitação na interface (opção fora da lista, id não numérico)."""


# ---------- funções auxiliares de entrada ----------

def _escolher(opcoes: list[E], rotulo: str, opcional: bool = False) -> E | None:
   for i, item in enumerate(opcoes, start=1):
      print(f"  {i}. {item.value}")
   dica = " (Enter para pular)" if opcional else ""
   resposta = input(f"{rotulo}{dica}: ").strip()
   if not resposta and opcional:
      return None
   if resposta.isdigit() and 1 <= int(resposta) <= len(opcoes):
      return opcoes[int(resposta) - 1]
   raise EntradaInvalida(f"opção de {rotulo.lower()} inválida: {resposta!r}")


def _ler_id() -> int:
   texto = input("ID da coleta: ").strip()
   if not texto.isdigit():
      raise EntradaInvalida("o ID deve ser um número inteiro positivo")
   return int(texto)


# ---------- funções auxiliares de saída ----------

def _formatar_tabela(coletas: list[ColetaOut]) -> str:
   if not coletas:
      return "  (nenhuma coleta encontrada)"
   cabecalho = (f"{'ID':>4}  {'CLIENTE':<22} {'ENDEREÇO':<24} {'PCT':>4}  "
               f"{'PRIORIDADE':<10} {'STATUS':<10} {'CRIADO EM':<16}")
   linhas = [cabecalho, "-" * len(cabecalho)]
   for c in coletas:
      criado = c.criado_em.astimezone().strftime("%d/%m/%Y %H:%M")  # UTC → horário local
      linhas.append(
         f"{c.id:>4}  {c.nome_cliente[:22]:<22} {c.endereco[:24]:<24} {c.quantidade_pacotes:>4}  "
         f"{c.prioridade.value:<10} {c.status.value:<10} {criado:<16}"
      )
   linhas.append(f"\n  {len(coletas)} coleta(s)")
   return "\n".join(linhas)


# ---------- o controller ----------

class ColetaController:
   def __init__(self, service: ColetaService) -> None:
      self._service = service
      # Tabela de despacho: opção → (rótulo, função)
      self._acoes = {
         "1": ("Cadastrar coleta", self.cadastrar),
         "2": ("Listar coletas", self.listar),
         "3": ("Filtrar coletas", self.filtrar),
         "4": ("Atualizar status", self.atualizar_status),
         "5": ("Remover coleta", self.remover),
      }

   def executar(self) -> None:
      print("\n=== FilaFácil Logística · Gestão de Coletas ===")
      while True:
         print()
         for chave, (rotulo, _) in self._acoes.items():
               print(f"  {chave}. {rotulo}")
         print("  0. Sair")

         opcao = input("\nEscolha uma opção: ").strip()
         if opcao == "0":
               print("Até logo!")
               break

         acao = self._acoes.get(opcao)
         if acao is None:
               print("❌ Opção inválida.")
               continue

         try:
            acao[1]()
         except (ErroDominio, EntradaInvalida) as erro:      # erros esperados
            print(f"❌ {erro}")
         except KeyboardInterrupt:                           # Ctrl+C no meio da ação
            print("\n↩️  Operação cancelada.")
         except Exception as erro:                           # inesperados: o menu sobrevive
            logger.exception("erro_inesperado", extra={"opcao": opcao})   # ← traceback no log
            print(f"⚠️  Erro inesperado ({type(erro).__name__}). Detalhes registrados em logs/filafacil.log")

   # ---------- ações ----------

   def cadastrar(self) -> None:
      print("\n--- Nova coleta ---")
      dados = {
         "nome_cliente": input("Nome do cliente: "),
         "endereco": input("Endereço: "),
         "quantidade_pacotes": input("Quantidade de pacotes: "),  # texto: o Pydantic converte
         "prioridade": _escolher(list(Prioridade), "Prioridade").value,
      }
      coleta = self._service.cadastrar(dados)
      print(f"✅ Coleta {coleta.id} cadastrada para '{coleta.nome_cliente}' "
            f"com status '{coleta.status.value}'.")

   def listar(self) -> None:
      print("\nOrdenar por:  1. ID   2. Data de criação")
      ordem = {"1": "id", "2": "data"}.get(input("Escolha [1]: ").strip() or "1")
      if ordem is None:
         raise EntradaInvalida("ordenação inválida")
      print()
      print(_formatar_tabela(self._service.listar(ordem)))

   def filtrar(self) -> None:
      print("\n--- Filtrar (combine quantos quiser) ---")
      status = _escolher(list(Status), "Status", opcional=True)
      prioridade = _escolher(list(Prioridade), "Prioridade", opcional=True)
      nome = input("Nome do cliente contém (Enter para pular): ").strip() or None
      print()
      print(_formatar_tabela(self._service.filtrar(status=status, prioridade=prioridade, nome=nome)))

   def atualizar_status(self) -> None:
      print("\n--- Atualizar status ---")
      coleta_id = _ler_id()
      atual = self._service.buscar(coleta_id)
      permitidos = sorted(TRANSICOES[atual.status], key=lambda s: s.value)
      print(f"Coleta {atual.id} · {atual.nome_cliente} · status atual: '{atual.status.value}'")
      if not permitidos:
         print("ℹ️  Esta coleta está em um estado final e não pode mais mudar.")
         return
      novo = _escolher(permitidos, "Novo status")   # a UI orienta; o service garante
      coleta = self._service.atualizar_status(coleta_id, novo)
      print(f"✅ Coleta {coleta.id} agora está '{coleta.status.value}'.")

   def remover(self) -> None:
      print("\n--- Remover coleta ---")
      coleta_id = _ler_id()
      coleta = self._service.buscar(coleta_id)      # confirma a existência ANTES de perguntar
      resposta = input(f"Remover a coleta {coleta.id} ({coleta.nome_cliente}, "
                        f"{coleta.status.value})? [s/N]: ").strip().lower()
      if resposta != "s":
         print("↩️  Remoção cancelada.")
         return
      self._service.remover(coleta_id)
      print(f"✅ Coleta {coleta_id} removida.")