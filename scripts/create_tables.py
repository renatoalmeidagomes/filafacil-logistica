from app.database import engine
from app.models import Base

def main() -> None:
   engine.echo = True      # Mostrar o SQL gerado; ótimo para aprender
   Base.metadata.create_all(engine)
   print(f"\n✅ Tabelas no catálogo: {', '.join(Base.metadata.tables)}")

if __name__ == "__main__":
   main()
