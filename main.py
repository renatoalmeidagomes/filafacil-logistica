import logging 

from app.controller import ColetaController
from app.database import criar_tabelas
from app.repository import ColetaRepository
from app.service import ColetaService
from app.logging_config import configurar_logging

logger = logging.getLogger("app.main")

def main() -> None:
   configurar_logging()
   logger.info("aplicacao_iniciada")
   criar_tabelas()
   
   # Composition root: montagem explícita das camadas
   repositorio = ColetaRepository()
   service = ColetaService(repositorio)
   controller = ColetaController(service)

   try:
      controller.executar()
   except (KeyboardInterrupt, EOFError):   # Ctrl+C ou Ctrl+Z no menu principal
      print("\nAté logo!")
   finally:
      logger.info("aplicacao_encerrada")


if __name__ == "__main__":
   main()