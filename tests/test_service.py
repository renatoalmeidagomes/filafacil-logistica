import pytest
import logging

from app.models.enums import Prioridade, Status
from app.service import TRANSICOES, ColetaNaoEncontrada, DadosInvalidos, TransicaoInvalida

VALIDO = {
   "nome_cliente": "Loja Central",
   "endereco": "Rua das Flores, 100",
   "quantidade_pacotes": 3,
   "prioridade": "alta",
}

# Escrita À MÃO, de propósito: o teste não pode copiar a regra do código que ele testa
PERMITIDAS = {
   (Status.PENDENTE, Status.EM_ROTA),
   (Status.PENDENTE, Status.CANCELADA),
   (Status.EM_ROTA, Status.COLETADA),
   (Status.EM_ROTA, Status.CANCELADA),
}


def _coleta_com_status(service, repo_falso, status: Status) -> int:
   coleta = service.cadastrar(VALIDO)
   repo_falso.atualizar_status(coleta.id, status)  # monta o cenário direto no repositório
   return coleta.id


# ---------------- cadastro ----------------

def test_cadastrar_valido_normaliza_os_dados(service):
   coleta = service.cadastrar({**VALIDO, "nome_cliente": "  Loja Central  ", "quantidade_pacotes": "3"})
   assert coleta.nome_cliente == "Loja Central"
   assert coleta.quantidade_pacotes == 3
   assert coleta.status == Status.PENDENTE


@pytest.mark.parametrize(
   ("alteracao", "campo"),
   [
      ({"nome_cliente": ""}, "nome_cliente"),
      ({"nome_cliente": "   "}, "nome_cliente"),
      ({"endereco": ""}, "endereco"),
      ({"quantidade_pacotes": 0}, "quantidade_pacotes"),
      ({"quantidade_pacotes": -5}, "quantidade_pacotes"),
      ({"quantidade_pacotes": "abc"}, "quantidade_pacotes"),
      ({"quantidade_pacotes": 10_001}, "quantidade_pacotes"),
      ({"prioridade": "urgente"}, "prioridade"),
      ({"desconto": 10}, "desconto"),
   ],
   ids=["nome-vazio", "nome-espacos", "endereco-vazio", "pacotes-zero", "pacotes-negativo",
      "pacotes-texto", "pacotes-acima-limite", "prioridade-invalida", "campo-extra"],
)
def test_cadastrar_recusa_dados_invalidos(service, alteracao, campo):
   with pytest.raises(DadosInvalidos) as erro:
      service.cadastrar({**VALIDO, **alteracao})
   assert any(msg.startswith(campo) for msg in erro.value.erros)


def test_cadastrar_vazio_lista_os_quatro_campos(service):
   with pytest.raises(DadosInvalidos) as erro:
      service.cadastrar({})
   assert len(erro.value.erros) == 4


# ---------------- máquina de estados ----------------

CASOS_TRANSICAO = [
   pytest.param(origem, destino, id=f"{origem.value}->{destino.value}")
   for origem in Status for destino in Status if origem != destino
]


@pytest.mark.parametrize(("origem", "destino"), CASOS_TRANSICAO)
def test_transicoes_respeitam_a_maquina_de_estados(service, repo_falso, origem, destino):
   coleta_id = _coleta_com_status(service, repo_falso, origem)
   if (origem, destino) in PERMITIDAS:
      assert service.atualizar_status(coleta_id, destino).status == destino
   else:
      with pytest.raises(TransicaoInvalida):
         service.atualizar_status(coleta_id, destino)


@pytest.mark.parametrize("status", list(Status), ids=lambda s: s.value)
def test_mudar_para_o_mesmo_status_e_idempotente(service, repo_falso, status):
   coleta_id = _coleta_com_status(service, repo_falso, status)
   assert service.atualizar_status(coleta_id, status).status == status


def test_todo_status_tem_regra_de_transicao():
   assert set(TRANSICOES) == set(Status)


# ---------------- não encontrado / remoção / filtros ----------------

def test_atualizar_inexistente_lanca_nao_encontrada(service):
   with pytest.raises(ColetaNaoEncontrada):
      service.atualizar_status(999, Status.EM_ROTA)


def test_remover_inexistente_lanca_nao_encontrada(service):
   with pytest.raises(ColetaNaoEncontrada):
      service.remover(999)


def test_remover_existente_apaga_sem_erro(service):
   coleta = service.cadastrar(VALIDO)
   service.remover(coleta.id)
   with pytest.raises(ColetaNaoEncontrada):
      service.buscar(coleta.id)


def test_filtrar_sem_nenhum_filtro_e_recusado(service):
   with pytest.raises(DadosInvalidos):
      service.filtrar()


def test_filtrar_combinado_aplica_todos_os_criterios(service):
   service.cadastrar({**VALIDO, "nome_cliente": "Mercado Silva", "prioridade": "media"})
   alvo = service.cadastrar({**VALIDO, "nome_cliente": "Silva & Filhos", "prioridade": "alta"})
   resultado = service.filtrar(nome="silva", prioridade=Prioridade.ALTA)
   assert [c.id for c in resultado] == [alvo.id]

def test_cadastro_recusado_registra_campos_e_nao_dados_pessoais(service, caplog):
   with caplog.at_level(logging.WARNING, logger="app"):
      with pytest.raises(DadosInvalidos):
         service.cadastrar({**VALIDO, "nome_cliente": "", "quantidade_pacotes": 0})

   registro = next(r for r in caplog.records if r.getMessage() == "cadastro_recusado")
   assert registro.campos == ["nome_cliente", "quantidade_pacotes"]
   assert "Rua das Flores" not in str(vars(registro))      # o endereço NÃO pode estar no log


def test_transicao_recusada_registra_de_e_para(service, repo_falso, caplog):
   coleta = service.cadastrar(VALIDO)
   repo_falso.atualizar_status(coleta.id, Status.COLETADA)
   with caplog.at_level(logging.WARNING, logger="app"):
      with pytest.raises(TransicaoInvalida):
         service.atualizar_status(coleta.id, Status.PENDENTE)

   registro = next(r for r in caplog.records if r.getMessage() == "transicao_recusada")
   assert (registro.de, registro.para) == ("coletada", "pendente")   