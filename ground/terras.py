"""Lista de lados terra e diretorio de resolucao (feature 070, dono 21/12/2026).

O endereco do terra deixa de ser texto livre com vazio= VPS silencioso: terra e' ENTIDADE
(nome, tipo, endereco que pode nascer pendente, estado, credencial propria) e empresa/
embarcacao apontam para um item da lista. O token amarra bordo<->terra por IDENTIDADE;
o diretorio (na VPS atual) so' traduz identidade em endereco, nunca carrega video.

Este modulo e' o miolo testavel sem HTTP: schema/migracao, CRUD, anuncio autenticado,
resolucao autenticada e a declaracao do caminho em uso. Quem expoe rotas e audita e'
`ground/api.py`; quem resolve no bordo e' `ground/licenca.py`.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3

TIPOS = ("vps", "fisico")
ESTADOS = ("pendente", "anunciado", "ativo")
ID_VPS_PRINCIPAL = "vps-principal"
NOME_VPS_PRINCIPAL = "VPS principal"


def _slug(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(texto or "").strip().lower()).strip("-")
    return s[:48] or "terra"


def _hash_credencial(credencial: str) -> str:
    return hashlib.sha256(str(credencial or "").encode("utf-8")).hexdigest()


def endereco_valido(endereco: str) -> bool:
    e = str(endereco or "").strip()
    return not e or e.startswith(("http://", "https://"))


def garantir_schema(c: sqlite3.Connection) -> None:
    """Cria a entidade terra e as colunas de vinculo. Idempotente; instalacao que atualiza
    ganha tudo aqui, sem passo manual. NAO migra dados (isso e' `migrar`, com relatorio)."""
    c.execute("""CREATE TABLE IF NOT EXISTS terras (
        id TEXT PRIMARY KEY, nome TEXT NOT NULL, tipo TEXT NOT NULL DEFAULT 'fisico',
        endereco TEXT NOT NULL DEFAULT '', estado TEXT NOT NULL DEFAULT 'pendente',
        credencial_hash TEXT NOT NULL DEFAULT '', porta_liberada INTEGER NOT NULL DEFAULT 0,
        caminho TEXT NOT NULL DEFAULT 'pendente', criado_em TEXT NOT NULL DEFAULT '',
        anunciado_em TEXT NOT NULL DEFAULT '', maquina TEXT NOT NULL DEFAULT '')""")
    # D15/F12-b (dono, 30/12/2026): a PEGADA da maquina (RN-45, `DESKTOP-...`) que anunciou — e' ela que
    # identifica o terra fisico na troca de chave, sem depender do endereco (que muda) nem da chave antiga.
    colunas_terras = {r[1] for r in c.execute("PRAGMA table_info(terras)")}
    if colunas_terras and "maquina" not in colunas_terras:
        c.execute("ALTER TABLE terras ADD COLUMN maquina TEXT NOT NULL DEFAULT ''")
    c.execute("""CREATE TABLE IF NOT EXISTS terras_migracao (
        id INTEGER PRIMARY KEY AUTOINCREMENT, em TEXT NOT NULL DEFAULT '',
        relatorio TEXT NOT NULL DEFAULT '{}')""")
    c.execute("""CREATE TABLE IF NOT EXISTS diretorio_eventos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, em TEXT NOT NULL DEFAULT '',
        evento TEXT NOT NULL, terra_id TEXT NOT NULL DEFAULT '',
        embarcacao_id TEXT NOT NULL DEFAULT '', detalhe TEXT NOT NULL DEFAULT '')""")
    for tabela in ("clientes", "embarcacoes"):
        colunas = {r[1] for r in c.execute(f"PRAGMA table_info({tabela})")}
        if colunas and "terra_id" not in colunas:
            c.execute(f"ALTER TABLE {tabela} ADD COLUMN terra_id TEXT DEFAULT ''")
    # 070 correcao 21/12/2026: a chave digitada e' CURTA (16), busca por HASH.
    # Correcao 22/12/2026 (dono): a chave do terra e' a MESMA do bordo e nao se gera outra
    # para ver: ela fica tambem CIFRADA (chave_cifrada) e o admin a revela sempre igual.
    # Licenca antiga em claro vira hash + cifrada; a que ja era so' hash fica sem cifrada
    # (irrecuperavel uma unica vez: gerar uma nova uma vez, depois permanente).
    colunas = {r[1] for r in c.execute("PRAGMA table_info(licencas)")}
    if colunas:
        for nome in ("chave_hash", "chave_ultimos4", "chave_cifrada"):
            if nome not in colunas:
                c.execute(f"ALTER TABLE licencas ADD COLUMN {nome} TEXT DEFAULT ''")
        if "chave" in colunas:
            import licenca as _licenca
            for r in c.execute("SELECT id, chave FROM licencas WHERE chave<>''").fetchall():
                if len(str(r[1])) == 64:
                    continue
                claro = _licenca.normalizar(str(r[1] or "")) or str(r[1] or "")
                c.execute("UPDATE licencas SET chave_hash=?, chave_ultimos4=?, chave_cifrada=?, chave=? WHERE id=?",
                          (hashlib.sha256(claro.encode("utf-8")).hexdigest(),
                           claro.replace("-", "")[-4:],
                           _licenca.cifrar_chave(claro),
                           hashlib.sha256(claro.encode("utf-8")).hexdigest(), r[0]))


def _publico(linha) -> dict:
    d = dict(linha)
    d.pop("credencial_hash", None)
    d["porta_liberada"] = bool(d.get("porta_liberada"))
    d["endereco_pendente"] = not str(d.get("endereco") or "").strip()
    return d


def listar(c: sqlite3.Connection) -> list[dict]:
    garantir_schema(c)
    return [_publico(r) for r in c.execute("SELECT * FROM terras ORDER BY nome")]


def obter(c: sqlite3.Connection, terra_id: str) -> dict | None:
    garantir_schema(c)
    r = c.execute("SELECT * FROM terras WHERE id=?", (str(terra_id or "").strip(),)).fetchone()
    return _publico(r) if r else None


def criar(c: sqlite3.Connection, nome: str, tipo: str = "fisico", endereco: str = "",
          porta_liberada: bool = False, terra_id: str = "", em: str = "") -> dict:
    """Cria um terra na lista. Endereco pode nascer pendente ('' = pendente VISIVEL, nunca VPS).
    A credencial nasce aqui e e' devolvida UMA vez; no banco fica so' o hash."""
    garantir_schema(c)
    nome = str(nome or "").strip()
    if not nome:
        return {"ok": False, "erro": "nome do terra é obrigatório"}
    tipo = str(tipo or "fisico").strip().lower()
    if tipo not in TIPOS:
        return {"ok": False, "erro": f"tipo tem que ser um de {TIPOS}"}
    endereco = str(endereco or "").strip().rstrip("/")
    if not endereco_valido(endereco):
        return {"ok": False, "erro": "endereço tem que começar com http:// ou https://"}
    tid = _slug(terra_id or nome)
    if c.execute("SELECT 1 FROM terras WHERE id=?", (tid,)).fetchone():
        return {"ok": False, "erro": f"já existe um terra com id '{tid}'"}
    credencial = secrets.token_urlsafe(24)
    estado = "ativo" if endereco else "pendente"
    caminho = ("direto (porta liberada)" if porta_liberada and endereco
               else "direto" if endereco else "pendente")
    c.execute("""INSERT INTO terras (id,nome,tipo,endereco,estado,credencial_hash,porta_liberada,
                 caminho,criado_em) VALUES (?,?,?,?,?,?,?,?,?)""",
              (tid, nome, tipo, endereco, estado, _hash_credencial(credencial),
               1 if porta_liberada else 0, caminho, em))
    terra = obter(c, tid)
    terra["credencial"] = credencial
    return {"ok": True, "terra": terra}


def editar(c: sqlite3.Connection, terra_id: str, dados: dict) -> dict:
    garantir_schema(c)
    atual = obter(c, terra_id)
    if not atual:
        return {"ok": False, "erro": "terra não encontrado"}
    campos = {}
    if "nome" in dados and str(dados["nome"]).strip():
        campos["nome"] = str(dados["nome"]).strip()
    if "tipo" in dados:
        if str(dados["tipo"]).strip().lower() not in TIPOS:
            return {"ok": False, "erro": f"tipo tem que ser um de {TIPOS}"}
        campos["tipo"] = str(dados["tipo"]).strip().lower()
    if "endereco" in dados:
        endereco = str(dados["endereco"] or "").strip().rstrip("/")
        if not endereco_valido(endereco):
            return {"ok": False, "erro": "endereço tem que começar com http:// ou https://"}
        campos["endereco"] = endereco
        campos["estado"] = "ativo" if endereco else "pendente"
    if "porta_liberada" in dados:
        campos["porta_liberada"] = 1 if dados["porta_liberada"] else 0
    if campos:
        endereco = campos.get("endereco", atual["endereco"])
        porta = campos.get("porta_liberada", 1 if atual["porta_liberada"] else 0)
        campos["caminho"] = ("direto (porta liberada)" if porta and endereco
                             else "direto" if endereco else "pendente")
        sets = ",".join(f"{k}=?" for k in campos)
        c.execute(f"UPDATE terras SET {sets} WHERE id=?", (*campos.values(), atual["id"]))
    return {"ok": True, "terra": obter(c, atual["id"])}


def terra_da_embarcacao(c: sqlite3.Connection, embarcacao_id: str) -> dict | None:
    """O terra EFETIVO: o da embarcacao, senao o padrao da empresa, senao None (pendente)."""
    garantir_schema(c)
    linha = c.execute("""SELECT e.terra_id AS da_emb, cl.terra_id AS da_emp,
                                e.terra_url AS url_emb, cl.terra_url AS url_emp
                         FROM embarcacoes e LEFT JOIN clientes cl ON cl.id=e.cliente_id
                         WHERE e.id=?""", (str(embarcacao_id or "").strip(),)).fetchone()
    if not linha:
        return None
    if str(linha[0] or "").strip():
        return obter(c, str(linha[0]).strip())
    # legado nao migrado/vinculado: endereco proprio da embarcacao vence o da empresa (045)
    if str(linha[2] or "").strip():
        tid = terra_para_url_legada(c, linha[2], f"Terra de {embarcacao_id}")
        if tid:
            c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid, embarcacao_id))
            return obter(c, tid)
    tid = str(linha[1] or "").strip()
    if tid:
        return obter(c, tid)
    if str(linha[3] or "").strip():
        tid = terra_para_url_legada(c, linha[3], "Terra da empresa")
        return obter(c, tid) if tid else None
    return None


def registrar_evento(c: sqlite3.Connection, evento: str, terra_id: str = "",
                     embarcacao_id: str = "", detalhe: str = "", em: str = "") -> None:
    garantir_schema(c)
    c.execute("""INSERT INTO diretorio_eventos (em,evento,terra_id,embarcacao_id,detalhe)
                 VALUES (?,?,?,?,?)""", (em, evento, terra_id, embarcacao_id, detalhe[:300]))


def migrar(c: sqlite3.Connection, endereco_instalacao: str = "", em: str = "") -> dict:
    """T002/Q3: terra_url existente vira item da lista; sem endereco aponta EXPLICITAMENTE
    para "VPS principal" (comportamento preservado, omissao silenciosa acaba). Idempotente:
    quem ja' tem terra_id nao e' tocado. Devolve e guarda o relatorio do migrado."""
    garantir_schema(c)
    instalacao = str(endereco_instalacao or "").strip().rstrip("/")
    relatorio = {"empresas": [], "embarcacoes": [], "terras_criados": []}

    def terra_para_url(url: str, nome_sugerido: str) -> str:
        url = str(url or "").strip().rstrip("/")
        if not url:
            if not obter(c, ID_VPS_PRINCIPAL):
                r = criar(c, NOME_VPS_PRINCIPAL, "vps", instalacao, terra_id=ID_VPS_PRINCIPAL, em=em)
                if r["ok"]:
                    relatorio["terras_criados"].append(ID_VPS_PRINCIPAL)
            return ID_VPS_PRINCIPAL
        for t in listar(c):
            if t["endereco"] == url:
                return t["id"]
        r = criar(c, nome_sugerido or url, "vps" if url == instalacao else "fisico", url, em=em)
        if r["ok"]:
            relatorio["terras_criados"].append(r["terra"]["id"])
            return r["terra"]["id"]
        return ID_VPS_PRINCIPAL

    for cl in c.execute("SELECT id,nome,terra_url,terra_id FROM clientes").fetchall():
        if str(cl[3] or "").strip():
            continue
        tid = terra_para_url(cl[2], f"Terra de {cl[1]}" if cl[2] else "")
        c.execute("UPDATE clientes SET terra_id=? WHERE id=?", (tid, cl[0]))
        relatorio["empresas"].append({"id": cl[0], "terra_url_antes": cl[2] or "", "terra_id": tid})
    for emb in c.execute("SELECT id,nome,terra_url,terra_id,cliente_id FROM embarcacoes").fetchall():
        if str(emb[3] or "").strip():
            continue
        if str(emb[2] or "").strip():
            tid = terra_para_url(emb[2], f"Terra de {emb[1]}")
        else:
            # sem endereco proprio: herda o da empresa (regra 045) em vez de duplicar vinculo
            emp = c.execute("SELECT terra_id FROM clientes WHERE id=?", (emb[4],)).fetchone()
            tid = str(emp[0]).strip() if emp and str(emp[0] or "").strip() else terra_para_url("", "")
            if emp and str(emp[0] or "").strip():
                c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid, emb[0]))
                relatorio["embarcacoes"].append({"id": emb[0], "terra_url_antes": "",
                                                "terra_id": tid, "via": "empresa"})
                continue
        c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid, emb[0]))
        relatorio["embarcacoes"].append({"id": emb[0], "terra_url_antes": emb[2] or "",
                                        "terra_id": tid})
    if relatorio["empresas"] or relatorio["embarcacoes"] or relatorio["terras_criados"]:
        c.execute("INSERT INTO terras_migracao (em,relatorio) VALUES (?,?)",
                  (em, json.dumps(relatorio, ensure_ascii=False)))
    return relatorio


def ultimo_relatorio_migracao(c: sqlite3.Connection) -> dict:
    garantir_schema(c)
    r = c.execute("SELECT relatorio FROM terras_migracao ORDER BY id DESC LIMIT 1").fetchone()
    try:
        return json.loads(r[0]) if r else {}
    except Exception:  # noqa: BLE001
        return {}


def terra_para_url_legada(c: sqlite3.Connection, url: str, nome_sugerido: str = "",
                          em: str = "") -> str:
    """Ponte de compatibilidade: quem ainda escreve terra_url (API legada/testes) ganha o
    item correspondente na lista e o vinculo — a lista continua sendo a fonte da verdade."""
    url = str(url or "").strip().rstrip("/")
    if not url:
        return ""
    for t in listar(c):
        if t["endereco"] == url:
            return t["id"]
    r = criar(c, nome_sugerido or url, "fisico", url, em=em)
    return r["terra"]["id"] if r["ok"] else ""


def _contar_uso(c: sqlite3.Connection, chave: str, maquina: str) -> None:
    """Registra que ESTA maquina usa ESTA chave (o que o admin ve em `licenca_usos`). Nao e' teto
    (073/D3): e' registro. Chamada so' no anuncio autenticado — recusa nunca conta uso (D15/F12)."""
    nome = re.sub(r"[^a-zA-Z0-9_.\-]", "-", str(maquina or "").strip())[:80]
    bruto = str(chave or "").strip()
    if not nome or not bruto:
        return
    import licenca as _licenca
    bruto = _licenca.normalizar(bruto) or bruto
    lic = c.execute("SELECT id FROM licencas WHERE chave_hash=? OR (chave<>'' AND chave=?)",
                    (hashlib.sha256(bruto.encode("utf-8")).hexdigest(), bruto)).fetchone()
    if not lic:
        return
    try:
        c.execute("""INSERT INTO licenca_usos (licenca_id,maquina) VALUES (?,?)
                     ON CONFLICT(licenca_id,maquina) DO UPDATE SET ultimo_em=datetime('now')""",
                  (str(lic["id"]), nome))
    except sqlite3.Error:
        pass


def autoriza(c: sqlite3.Connection, terra_id: str = "", credencial: str = "", chave: str = "") -> bool:
    """Quem pode falar pelo terra: a credencial dele (anúncio) ou a CHAVE da licença cuja embarcação aponta
    para esse mesmo terra (073 Bloco B — o app do terra recebe só a chave). Sem `terra_id`, vale a chave
    válida: a rota de identidades (RN-58) só responde o que a máquina já sabe de si (id/nome/endereço)."""
    garantir_schema(c)
    tid = str(terra_id or "").strip()
    linha = c.execute("SELECT * FROM terras WHERE id=?", (tid,)).fetchone() if tid else None
    if linha and credencial and secrets.compare_digest(str(linha["credencial_hash"] or ""),
                                                       _hash_credencial(credencial)):
        return True
    bruto = str(chave or "").strip()
    if not bruto:
        return False
    import licenca as _licenca
    bruto = _licenca.normalizar(bruto) or bruto
    lic = c.execute("SELECT embarcacao_id FROM licencas WHERE chave_hash=? OR (chave<>'' AND chave=?)",
                    (hashlib.sha256(bruto.encode("utf-8")).hexdigest(), bruto)).fetchone()
    if not lic:
        return False
    if not linha:
        return True
    terra_da_emb = terra_da_embarcacao(c, lic[0])
    return bool(terra_da_emb and str(terra_da_emb.get("id") or "") == str(linha["id"]))


def anunciar(c: sqlite3.Connection, terra_id: str, credencial: str, endereco: str,
             porta_liberada: bool = False, em: str = "", chave: str = "",
             maquina: str = "") -> dict:
    """T010: o terra fisico se anuncia ao ligar. Autenticado pela credencial dele;
    credencial errada nao revela nem altera nada.

    073 (Bloco B): o app do lado terra recebe SO' a chave da licenca — nao ha credencial digitada.
    Por isso a CHAVE da licenca vale como prova do PROPRIO terra que ela resolve: a chave so' consegue
    anunciar o terra amarrado a embarcacao dela (`terra_da_embarcacao`), nunca outro.
    """
    garantir_schema(c)
    linha = c.execute("SELECT * FROM terras WHERE id=?", (str(terra_id or "").strip(),)).fetchone()
    if not autoriza(c, terra_id, credencial, chave):
        registrar_evento(c, "anuncio_recusado", str(terra_id or ""), "", "credencial/chave invalida", em)
        return {"ok": False, "erro": "credencial do terra inválida"}
    endereco = str(endereco or "").strip().rstrip("/")
    if not endereco or not endereco_valido(endereco):
        return {"ok": False, "erro": "endereço anunciado tem que começar com http:// ou https://"}
    # D15/F12-b (RN-60, dono 30/12/2026): o endereco que OUTRO terra ja' anuncia nao e' sobrescrito em
    # silencio — era assim que o Servidor 2 (carregando a chave da bancada) roubava o endereco do VPS a
    # cada boot (`vps-principal` ficava com `10.10.100.25:8765`). O conflito e' DECLARADO (dono, 29/12,
    # duvida 8: "declarar o conflito, nunca ignorar") e o anuncio e' recusado.
    dono_do_endereco = c.execute(
        "SELECT id FROM terras WHERE endereco=? AND id<>? LIMIT 1", (endereco, linha["id"])).fetchone()
    if dono_do_endereco:
        registrar_evento(c, "anuncio_recusado", linha["id"], "",
                         f"endereco {endereco} ja' anunciado por {dono_do_endereco['id']}", em)
        return {"ok": False, "recusado": True,
                "erro": f"o endereço {endereco} já é anunciado por {dono_do_endereco['id']}: um endereço "
                        f"não pode ser de dois terras (conflito declarado)"}
    porta = 1 if porta_liberada else int(linha["porta_liberada"] or 0)
    caminho = "direto (porta liberada)" if porta else "direto"
    c.execute("""UPDATE terras SET endereco=?, estado='anunciado', porta_liberada=?, caminho=?,
                 anunciado_em=? WHERE id=?""", (endereco, porta, caminho, em, linha["id"]))
    if str(maquina or "").strip():
        # a pegada de quem anunciou: e' o que identifica o terra FISICO na troca de chave (RN-45/RN-58).
        c.execute("UPDATE terras SET maquina=? WHERE id=?", (str(maquina).strip(), linha["id"]))
    # D15/F12-b (RN-59): a ATIVACAO ACEITA e' quem conta o uso, e o ANUNCIO e' a confirmacao dela no
    # diretorio (a chave e' a credencial). Uma recusa de identidade nunca chega aqui — nao deixa uso.
    _contar_uso(c, chave, maquina)
    registrar_evento(c, "anuncio", linha["id"], "", endereco, em)
    return {"ok": True, "terra": obter(c, linha["id"])}


def identidades_da_maquina(c: sqlite3.Connection, endereco: str = "", maquina: str = "") -> list:
    """D15/F12-b (RN-58): os terras que SÃO esta maquina física — pelo endereço que ela mede de si **ou**
    pela pegada dela (`DESKTOP-...`, RN-45). É esta a referência da troca de chave; a identidade herdada da
    chave antiga não entra (vira só declaração). Devolve a lista de linhas (dicts)."""
    garantir_schema(c)
    end = str(endereco or "").strip().rstrip("/")
    maq = str(maquina or "").strip()
    if not end and not maq:
        return []
    achados: list = []
    if maq:
        for r in c.execute("SELECT * FROM terras WHERE maquina<>'' AND maquina=?", (maq,)).fetchall():
            achados.append(dict(r))
    if end:
        for r in c.execute("SELECT * FROM terras WHERE endereco<>'' AND endereco=?", (end,)).fetchall():
            if str(r["id"]) not in {str(x["id"]) for x in achados}:
                achados.append(dict(r))
    return achados


def resolver(c: sqlite3.Connection, chave: str, em: str = "") -> dict:
    """T011: o bordo apresenta a chave e pergunta onde esta' o terra DELE. Responde so' o
    terra amarrado a'quela embarcacao, ou pendente — nunca o de outra."""
    garantir_schema(c)
    import licenca as _licenca
    bruto = _licenca.normalizar(chave) or str(chave or "").strip()
    lic = c.execute(
        "SELECT embarcacao_id FROM licencas WHERE chave_hash=? OR (chave<>'' AND chave=?)",
        (hashlib.sha256(bruto.encode("utf-8")).hexdigest(), bruto)).fetchone()
    if not lic:
        registrar_evento(c, "resolucao_recusada", "", "", "chave desconhecida", em)
        return {"ok": False, "erro": "chave não encontrada"}
    emb = str(lic[0])
    terra = terra_da_embarcacao(c, emb)
    if terra is None or not str(terra.get("endereco") or "").strip():
        registrar_evento(c, "resolucao_pendente", (terra or {}).get("id", ""), emb, "", em)
        return {"ok": True, "estado": "pendente", "embarcacao_id": emb,
                "terra_id": (terra or {}).get("id", ""), "endereco": "",
                "caminho": "pendente"}
    registrar_evento(c, "resolucao", terra["id"], emb, terra["endereco"], em)
    # 075 F10/RN-52 (dono, 29/12/2026): *"nomeia a instalação de destino também"* — a resolucao passa a
    # devolver o NOME do terra amarrado a esta embarcacao, para a tela declarar o alvo (nao so' o endereco).
    return {"ok": True, "estado": terra["estado"], "embarcacao_id": emb,
            "terra_id": terra["id"], "nome": str(terra.get("nome") or ""),
            "endereco": terra["endereco"], "caminho": terra.get("caminho") or "direto"}
