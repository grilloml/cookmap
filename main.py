import copy
import json
import re
import unicodedata
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from models import Item, TipoItem, Ligacao, IngredienteLinha

app = FastAPI()
ARQUIVO_DADOS = Path("dados.json")
ultimo_backup = None


class NovoItemEntrada(BaseModel):
    nome: str
    tipo: TipoItem
    descricao: str = ""
    capitulo: str = "Geral"
    rendimento: str = ""
    tempo: str = ""
    ingredientes_tabela: List[IngredienteLinha] = []
    preparo: List[str] = []
    conectar_com_id: Optional[str] = None
    relacao: Optional[str] = None


def gerar_id(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-")
    return slug


def carregar_dados():
    conteudo = json.loads(ARQUIVO_DADOS.read_text(encoding="utf-8"))
    itens = [Item(**i) for i in conteudo.get("itens", [])]
    ligacoes = [Ligacao(**l) for l in conteudo.get("ligacoes", [])]
    return itens, ligacoes


def salvar_dados(itens: list[Item], ligacoes: list[Ligacao]):
    conteudo = {
        "itens": [i.model_dump() for i in itens],
        "ligacoes": [l.model_dump() for l in ligacoes],
    }
    ARQUIVO_DADOS.write_text(
        json.dumps(conteudo, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def registrar_backup(itens: list[Item], ligacoes: list[Ligacao], descricao_acao: str):
    global ultimo_backup
    ultimo_backup = {
        "descricao": descricao_acao,
        "itens": copy.deepcopy(itens),
        "ligacoes": copy.deepcopy(ligacoes),
    }


@app.get("/")
def inicio():
    return FileResponse("index.html")


@app.get("/itens")
def listar_itens():
    itens, _ = carregar_dados()
    return itens


@app.post("/itens")
def criar_item(entrada: NovoItemEntrada):
    itens, ligacoes = carregar_dados()
    novo_id = gerar_id(entrada.nome)

    if any(i.id == novo_id for i in itens):
        raise HTTPException(status_code=400, detail="Já existe um item com esse nome.")

    novo_item = Item(
        id=novo_id,
        nome=entrada.nome.strip(),
        tipo=entrada.tipo,
        descricao=entrada.descricao.strip(),
        capitulo=(entrada.capitulo or "Geral").strip(),
        rendimento=entrada.rendimento.strip(),
        tempo=entrada.tempo.strip(),
        ingredientes_tabela=entrada.ingredientes_tabela,
        preparo=[p.strip() for p in entrada.preparo if p.strip()],
    )
    itens.append(novo_item)

    if entrada.conectar_com_id and entrada.relacao:
        if any(i.id == entrada.conectar_com_id for i in itens):
            ligacoes.append(
                Ligacao(
                    de=novo_id,
                    para=entrada.conectar_com_id,
                    relacao=entrada.relacao,
                )
            )

    salvar_dados(itens, ligacoes)
    return novo_item


@app.put("/itens/{item_id}")
def atualizar_item(item_id: str, item_atualizado: Item):
    itens, ligacoes = carregar_dados()
    for i, item in enumerate(itens):
        if item.id == item_id:
            itens[i] = Item(
                id=item_id,
                nome=item_atualizado.nome.strip(),
                tipo=item_atualizado.tipo,
                descricao=item_atualizado.descricao.strip(),
                capitulo=(item_atualizado.capitulo or "Geral").strip(),
                rendimento=item_atualizado.rendimento.strip(),
                tempo=item_atualizado.tempo.strip(),
                ingredientes_tabela=item_atualizado.ingredientes_tabela,
                preparo=[p.strip() for p in item_atualizado.preparo if p.strip()],
            )
            salvar_dados(itens, ligacoes)
            return itens[i]
    raise HTTPException(status_code=404, detail="Item não encontrado.")


@app.delete("/itens/{item_id}")
def excluir_item(item_id: str):
    itens, ligacoes = carregar_dados()
    item_alvo = next((i for i in itens if i.id == item_id), None)

    if not item_alvo:
        raise HTTPException(status_code=404, detail="Item não encontrado.")

    registrar_backup(itens, ligacoes, f'Exclusão de "{item_alvo.nome}"')

    novos_itens = [i for i in itens if i.id != item_id]
    novas_ligacoes = [l for l in ligacoes if l.de != item_id and l.para != item_id]

    salvar_dados(novos_itens, novas_ligacoes)
    return {"mensagem": f'"{item_alvo.nome}" removido.'}


@app.get("/ligacoes")
def listar_ligacoes():
    _, ligacoes = carregar_dados()
    return ligacoes


@app.post("/ligacoes")
def criar_ligacao(nova: Ligacao):
    itens, ligacoes = carregar_dados()
    ids_existentes = {i.id for i in itens}

    if nova.de not in ids_existentes or nova.para not in ids_existentes:
        raise HTTPException(status_code=404, detail="Um dos itens da ligação não existe.")

    ja_existe = any(
        (l.de == nova.de and l.para == nova.para and l.relacao == nova.relacao)
        or (l.de == nova.para and l.para == nova.de and l.relacao == nova.relacao)
        for l in ligacoes
    )
    if ja_existe:
        raise HTTPException(status_code=400, detail="Essa ligação (ou a inversa dela) já existe.")

    ligacoes.append(nova)
    salvar_dados(itens, ligacoes)
    return nova


@app.delete("/ligacoes")
def excluir_ligacao(de: str, para: str, relacao: str):
    itens, ligacoes = carregar_dados()
    novas_ligacoes = [
        l for l in ligacoes
        if not (l.de == de and l.para == para and l.relacao == relacao)
    ]

    if len(novas_ligacoes) == len(ligacoes):
        raise HTTPException(status_code=404, detail="Ligação não encontrada.")

    registrar_backup(itens, ligacoes, "Exclusão de ligação")
    salvar_dados(itens, novas_ligacoes)
    return {"mensagem": "Ligação removida."}


@app.post("/desfazer")
def desfazer_exclusao():
    global ultimo_backup
    if not ultimo_backup:
        raise HTTPException(status_code=400, detail="Nada para desfazer.")

    salvar_dados(ultimo_backup["itens"], ultimo_backup["ligacoes"])
    descricao = ultimo_backup["descricao"]
    ultimo_backup = None
    return {"mensagem": f"Desfeito: {descricao}"}