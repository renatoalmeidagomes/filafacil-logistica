import pytest
from sqlalchemy.exc import IntegrityError

from app.models.enums import Prioridade, Status


def _nova(repo, nome="Loja Central", prioridade=Prioridade.ALTA, pacotes=3):
   return repo.adicionar(nome_cliente=nome, endereco="Rua A, 1",
                        quantidade_pacotes=pacotes, prioridade=prioridade)


def test_adicionar_gera_id_e_valores_padrao_do_banco(repo_real):
   coleta = _nova(repo_real)
   assert coleta.id == 1
   assert coleta.status == Status.PENDENTE           # server_default
   assert coleta.criado_em.tzinfo is not None        # TIMESTAMPTZ: datetime "aware"


def test_dado_persiste_entre_sessoes(repo_real):
   criada = _nova(repo_real)
   lida = repo_real.buscar_por_id(criada.id)         # outra sessão, outra transação
   assert lida is not None
   assert lida.nome_cliente == "Loja Central"


def test_remover_existente_retorna_true_e_apaga(repo_real):   # ← o bug da T5
   coleta = _nova(repo_real)
   assert repo_real.remover(coleta.id) is True
   assert repo_real.buscar_por_id(coleta.id) is None


def test_remover_inexistente_retorna_false(repo_real):
   assert repo_real.remover(999) is False


def test_atualizar_status_persiste(repo_real):
   coleta = _nova(repo_real)
   repo_real.atualizar_status(coleta.id, Status.EM_ROTA)
   assert repo_real.buscar_por_id(coleta.id).status == Status.EM_ROTA


def test_atualizar_inexistente_retorna_none(repo_real):
   assert repo_real.atualizar_status(999, Status.EM_ROTA) is None


def test_listar_por_data_mantem_ordem_de_criacao(repo_real):
   for nome in ("A", "B", "C"):
      _nova(repo_real, nome)
   assert [c.nome_cliente for c in repo_real.listar("data")] == ["A", "B", "C"]


def test_listar_com_ordenacao_invalida_lanca_erro(repo_real):
   with pytest.raises(ValueError):
      repo_real.listar("nome")


def test_banco_recusa_pacotes_zero_mesmo_sem_o_service(repo_real):
   with pytest.raises(IntegrityError):                # defesa em profundidade: o CHECK da T1
      _nova(repo_real, pacotes=0)


@pytest.fixture
def tres_coletas(repo_real):
   _nova(repo_real, "Mercado Silva", Prioridade.MEDIA)
   _nova(repo_real, "Farmácia 100%", Prioridade.BAIXA)
   silva = _nova(repo_real, "Silva & Filhos", Prioridade.ALTA)
   repo_real.atualizar_status(silva.id, Status.EM_ROTA)
   return repo_real


@pytest.mark.parametrize(
   ("filtros", "esperados"),
   [
      ({"prioridade": Prioridade.ALTA}, ["Silva & Filhos"]),
      ({"status": Status.PENDENTE}, ["Mercado Silva", "Farmácia 100%"]),
      ({"nome": "SILVA"}, ["Mercado Silva", "Silva & Filhos"]),
      ({"nome": "silva", "status": Status.EM_ROTA}, ["Silva & Filhos"]),
      ({"nome": "%"}, ["Farmácia 100%"]),
      ({"nome": "inexistente"}, []),
   ],
   ids=["prioridade", "status", "nome-ilike", "combinado", "escape-percent", "sem-resultado"],
)
def test_filtrar(tres_coletas, filtros, esperados):
   assert [c.nome_cliente for c in tres_coletas.filtrar(**filtros)] == esperados