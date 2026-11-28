import json
import logging
import os
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Atributos que TODO LogRecord já tem; o que sobrar veio do extra={...}
_CAMPOS_PADRAO = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


class FormatadorJson(logging.Formatter):
   """Transforma cada registro de log em uma linha JSON."""

   def format(self, record: logging.LogRecord) -> str:
      evento = {
         "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(timespec="milliseconds"),
         "nivel": record.levelname,
         "logger": record.name,
         "evento": record.getMessage(),
      }
      for chave, valor in vars(record).items():      # campos de contexto (extra=...)
         if chave not in _CAMPOS_PADRAO:
            evento[chave] = valor
      if record.exc_info:                            # traceback completo, se houver
         evento["excecao"] = self.formatException(record.exc_info)
      return json.dumps(evento, ensure_ascii=False, default=str)


def configurar_logging() -> None:
   raiz = logging.getLogger("app")
   if raiz.handlers:                  # idempotente: configurar 2x não duplica as linhas
      return

   pasta = Path("logs")
   pasta.mkdir(exist_ok=True)
   handler = RotatingFileHandler(
      pasta / "filafacil.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
   )
   handler.setFormatter(FormatadorJson())

   raiz.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
   raiz.addHandler(handler)
   raiz.propagate = False             # não repassa para o logger raiz (não "suja" o terminal)