import os

import pytest
from dotenv import load_dotenv

# ---- 1. Trocar o banco ANTES de importar qualquer coisa de app.* ----
load_dotenv()
_url_teste = os.getenv("TEST_DATABASE_URL")
if not _url_teste:
   raise RuntimeError("Defina TEST_DATABASE_URL no .env (banco separado para testes).")
if "test" not in _url_teste.rsplit("/", 1)[-1]:
   raise RuntimeError("Por segurança, TEST_DATABASE_URL precisa ter 'test' no nome do banco.")
os.environ["DATABASE_URL"] = _url_teste

# ---- 2. Só agora importar o app (o config lê a variável na importação) ----
from sqlalchemy import text  # noqa: E402

from app.database import criar_tabelas, engine  # noqa: E402
from app.repository import ColetaRepository  # noqa: E402
from app.service import ColetaService  # noqa: E402
from tests.fakes import RepositorioFalso  # noqa: E402


@pytest.fixture(scope="session")
def _schema() -> None:
   """Cria as tabelas no banco de teste uma única vez por execução."""
   criar_tabelas()


@pytest.fixture
def repo_real(_schema) -> ColetaRepository:
   """Repository REAL com a tabela vazia e os ids reiniciados (integração)."""
   with engine.begin() as conn:
      conn.execute(text("TRUNCATE coletas RESTART IDENTITY"))
   return ColetaRepository()


@pytest.fixture
def repo_falso() -> RepositorioFalso:
   return RepositorioFalso()


@pytest.fixture
def service(repo_falso) -> ColetaService:
   """Service com o repository falso (unidade: sem banco)."""
   return ColetaService(repo_falso)