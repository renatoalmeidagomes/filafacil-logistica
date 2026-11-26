class ErroDominio(Exception):
   """Base de todos os erros de regra de negócio."""

class ColetaNaoEncontrada(ErroDominio):
   def __init__(self, coleta_id: int) -> None:
      self.coleta_id = coleta_id
      super().__init__(f"Coleta {coleta_id} não encontrada.")

class TransicaoInvalida(ErroDominio):
   def __init__(self, atual: str, novo: str, permitidos: list[str]) -> None:
      self.atual, self.novo = atual, novo
      destino = ", ".join(permitidos) if permitidos else "nenhum (estado final)"
      super().__init__(
         f"Não é possível mudar de '{atual}' para '{novo}'. Permitido a partir de '{atual}': {destino}."
      )

class DadosInvalidos(ErroDominio):
   def __init__(self, erros: list[str]) -> None:
      self.erros = erros
      super().__init__("Dados inválidos:\n  - " + "\n  - ".join(erros))