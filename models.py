from pydantic import BaseModel
from typing import Optional
from enum import Enum

class TipoItem(str, Enum):
    ingrediente = "ingrediente"
    tecnica = "tecnica"
    preparo_base = "preparo_base"
    receita = "receita"
    categoria = "categoria"
    cozinha = "cozinha"

class Item(BaseModel):
    id: Optional[str] = None
    nome: str
    tipo: TipoItem
    descricao: str = ""
    capitulo: str = "Geral"

class Ligacao(BaseModel):
    de: str
    para: str
    relacao: str

class NovoItemComConexao(BaseModel):
    nome: str
    tipo: TipoItem
    descricao: str = ""
    capitulo: str = "Geral"
    conectar_com_id: Optional[str] = None
    relacao: Optional[str] = None