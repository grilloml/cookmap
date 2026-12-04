from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class TipoItem(str, Enum):
    ingrediente = "ingrediente"
    tecnica = "tecnica"
    preparo_base = "preparo_base"
    receita = "receita"
    categoria = "categoria"
    cozinha = "cozinha"


class IngredienteLinha(BaseModel):
    nome: str
    quantidade: str = ""


class Item(BaseModel):
    id: str
    nome: str
    tipo: TipoItem
    descricao: str = ""
    capitulo: str = "Geral"
    rendimento: str = ""
    tempo: str = ""
    ingredientes_tabela: List[IngredienteLinha] = []
    preparo: List[str] = []


class Ligacao(BaseModel):
    de: str
    para: str
    relacao: str