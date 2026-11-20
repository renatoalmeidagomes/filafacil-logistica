from enum import Enum

class Prioridade(str, Enum):
   BAIXA = "baixa"
   MEDIA = "media"
   ALTA = "alta"

class Status(str, Enum):
   PENDENTE = "pendente"
   EM_ROTA = "em_rota"
   COLETADA = "coletada"
   CANCELADA = "cancelada"