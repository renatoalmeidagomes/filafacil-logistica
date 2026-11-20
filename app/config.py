import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv() # Faz a leitura do arquivo .env, se o mesmo existir, para as variaveis de ambiente do processo

@dataclass(frozen=True) # Com o parametro frozen igual a true o sistema congela o valor das variaveis de ambiente sem muar durante a execução.
class Settings:
   database_url: str

def _carregar_settings() -> Settings:
   url = os.getenv("DATABASE_URL")
   if not url:
      raise RuntimeError(
         "DATABASE_URL não definida. Copie .env.exemple para .env e preencha."
      )
   return Settings(database_url=url)

settings = _carregar_settings()