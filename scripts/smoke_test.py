from sqlalchemy import create_engine, text
from app.config import settings

def main() -> None:
   engine = create_engine(settings.database_url, echo=True)
   with engine.connect() as conn:
      versao = conn.execute(text("SELECT version()")).scalar_one()
   print(f"\n✅ Conectado ao banco: {versao}")

if __name__ == "__main__":
   main()