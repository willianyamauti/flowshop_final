# =============================================================================
# _compat_gurobi.py
# Compatibilidade: permite importar heuristicas.py em máquinas SEM o Gurobi.
#
# heuristicas.py faz `import gurobipy` no topo do arquivo. Os módulos novos
# (Busca Tabu e experimentos estatísticos) não usam o Gurobi, mas precisam
# importar funções de heuristicas.py. Se o gurobipy estiver instalado, este
# arquivo não faz NADA. Se não estiver, registra um módulo "vazio" só para o
# import não falhar. Chamar resolver_flowshop_gurobi() sem Gurobi continua
# dando erro (de propósito).
#
# Nenhum arquivo original do projeto foi alterado.
# =============================================================================
import sys
import types

try:
    import gurobipy  # noqa: F401
    GUROBI_DISPONIVEL = True
except ImportError:
    GUROBI_DISPONIVEL = False
    _stub = types.ModuleType("gurobipy")

    def _sem_gurobi(*_args, **_kwargs):
        raise RuntimeError("gurobipy não está instalado nesta máquina.")

    _stub.Model = _sem_gurobi
    _stub.quicksum = _sem_gurobi
    _stub.GRB = types.SimpleNamespace(BINARY="B", CONTINUOUS="C", MINIMIZE=1, MAXIMIZE=-1)
    sys.modules["gurobipy"] = _stub
