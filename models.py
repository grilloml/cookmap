from enum import Enum
from pydantic import BaseModel


class TipoItem(str, Enum):
    INGREDIENTE = "ingrediente"
    TECNICA = "tecnica"
    PREPARO_BASE = "preparo_base"
    RECEITA = "receita"
    COZINHA = "cozinha"
    CATEGORIA = "categoria"


class Item(BaseModel):
    id: str
    nome: str
    tipo: TipoItem
    descricao: str = ""


class TipoRelacao(str, Enum):
    FEITO_COM = "feito_com"
    DERIVADO_DE = "derivado_de"
    ORIGEM = "origem"
    E_UM = "e_um"


class Ligacao(BaseModel):
    de: str
    para: str
    relacao: TipoRelacao