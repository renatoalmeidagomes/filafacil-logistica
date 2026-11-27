from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker 

from app.config import settings

# Uma engine por aplicação. pool_pre_ping testa a conexão antes de usá-la:
# se o container do Postgres reiniciou, a conexão "morta" é descartada e trocada.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# Fábrica de sessões. expire_on_commit=False: depois do commit, os objetos
# continuam legíveis fora da sessão (o repository devolve objetos ao service).
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

@contextmanager
def get_session() -> Iterator[Session]:
   """Abre uma sessão; commit se der certo, rollback se der erro, sempre fecha."""
   session = SessionLocal()
   try:
      yield session        # <- aqui roda o bloco "with" de quem chamou
      session.commit()     
   except Exception:
      session.rollback()  
      raise                # não engole o erro: quem chamou decide o que fazer
   finally:
      session.close()      # Devolve a conexão ao pool

def criar_tabelas() -> None:
   """Garante que as tabelas existam. Idempotente: pode rodar a cada partida."""
   from app.models import Base  # importa os modelos, registrando-os no catálogo
   Base.metadata.create_all(engine)      