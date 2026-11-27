from app.controller import ColetaController
from app.database import criar_tabelas
from app.repository import ColetaRepository
from app.service import ColetaService


def main() -> None:
   criar_tabelas()

   # Composition root: montagem explícita das camadas
   repositorio = ColetaRepository()
   service = ColetaService(repositorio)
   controller = ColetaController(service)

   try:
      controller.executar()
   except (KeyboardInterrupt, EOFError):   # Ctrl+C ou Ctrl+Z no menu principal
      print("\nAté logo!")


if __name__ == "__main__":
   main()