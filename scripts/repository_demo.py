from app.database import engine
from app.models import Prioridade, Status
from app.repository import ColetaRepository

def titulo(text:str) -> None:
   print(f"\n{'=' * 10} {text} {'=' * 10}")

def main() -> None:
   repo = ColetaRepository()

   titulo("CADASTRO")
   for nome, prioridade in [
      ("Mercado Silva", Prioridade.MEDIA),
      ("Farmacia 100%", Prioridade.BAIXA),
      ("Mercado Silva", Prioridade.ALTA),
   ]:
      coleta = repo.adicionar(nome_cliente=nome,endereco="Rua A, 1",quantidade_pacotes=2,prioridade=prioridade)
      print(f"cadastrada: {coleta} criado_em = {coleta.criado_em:%H:%M:%S}")

   engine.echo = True ## Mostrar sql que esta sendo gerado

   titulo("Filtro de registros com prioridade Alta")
   print(repo.filtrar(prioridade=Prioridade.ALTA))
   
   titulo("Filtro de registros sem distinguir maiusculo ou minusculo texto   'silva' ")
   print(repo.filtrar(nome="silva"))
   
   titulo("Fltro de registros com prioridade Alta e texto   'silva' ")
   print(repo.filtrar(prioridade=Prioridade.MEDIA, nome="silva"))

   titulo("ESCAPE: buscar caractere '%' literal")
   print(repo.filtrar(nome="%"))

   titulo("ATUALIZAR STATUS da primeira coleta")
   primeira = repo.listar()[0]
   print(repo.atualizar_status(primeira.id,Status.EM_ROTA))

   titulo("ATUALIZAR / REMOVER id inexistente")
   print("atualizar 999:", repo.atualizar_status(999,Status.COLETADA))
   print("remover 999:", repo.remover(999))

   engine.echo = True
   titulo("LISTAGEM POR DATA ")
   for coleta in repo.listar(ordenar_por="data"):
      print(coleta)

if __name__ == "__main__":
   main()