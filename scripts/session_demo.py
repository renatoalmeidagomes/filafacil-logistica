from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.database import get_session
from app.models import Coleta, Prioridade


def contar() -> int:
   with get_session() as session:
      return session.scalar(select(func.count()).select_from(Coleta))


def estado(obj: Coleta) -> str:
   info = inspect(obj)
   for nome in ("transient", "pending", "persistent", "detached"):
      if getattr(info, nome):
         return nome.upper()
   return "?"


def demo_ciclo_de_vida() -> None:
   print("\n=== 1. Ciclo de vida de um objeto ===")
   coleta = Coleta(
      nome_cliente="Loja Central",
      endereco="Rua das Flores, 100",
      quantidade_pacotes=3,
      prioridade=Prioridade.ALTA,
   )
   print(f"após criar:      {estado(coleta):<10} id={coleta.id}")

   with get_session() as session:
      session.add(coleta)
      print(f"após add:        {estado(coleta):<10} id={coleta.id}")
      session.flush()
      print(f"após flush:      {estado(coleta):<10} id={coleta.id}")

   print(f"após sair do with: {estado(coleta):<8} status={coleta.status.value}")
   print(f"total no banco: {contar()}")


def demo_atomicidade() -> None:
   print("\n=== 2. Atomicidade: tudo ou nada ===")
   antes = contar()
   try:
      with get_session() as session:
         boa = Coleta(nome_cliente="Loja Boa", endereco="Rua 1",
                        quantidade_pacotes=2, prioridade=Prioridade.BAIXA)
         session.add(boa)
         session.flush()   # o INSERT da "Loja Boa" já foi enviado ao banco...
         print(f"Loja Boa recebeu id={boa.id} (está no banco, mas sem commit)")

         ruim = Coleta(nome_cliente="Loja Ruim", endereco="Rua 2",
                        quantidade_pacotes=0, prioridade=Prioridade.BAIXA)
         session.add(ruim)
         # ...e o commit vai falhar no CHECK de pacotes > 0
   except IntegrityError as erro:
      print(f"erro capturado: {erro.orig.diag.constraint_name}")

   print(f"antes: {antes} | depois: {contar()}  → a Loja Boa também foi desfeita")


if __name__ == "__main__":
   demo_ciclo_de_vida()
   demo_atomicidade()