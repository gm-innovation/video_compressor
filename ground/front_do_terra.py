#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O FRONT PROPRIO DO TERRA (073 D7, dono, 22/12/2026).

Pedido (verbatim): *"precisamos desse front próprio do terra, até mesmo porque não faz sentido abrir o
admin, dessa forma eu nem tenho como saber se está funcionando corretamente, se está se comunicando com a
embarcação correta, etc..."*

Este modulo tem DUAS partes, e nada mais:

  * `montar_dados(buscar)` — monta o contrato dos SEIS blocos a partir do que o servidor MEDE. `buscar` e'
    a funcao que le' uma rota (a mesma instalacao ou o lado terra, ver `api._do_lado_terra`). Campo que
    ninguem mediu sai `None`/vazio e a tela escreve "nao medido" — **nenhum campo inventado** (RN-14).

  * `PAGINA` — a tela. So' desenha o que veio no contrato; sem dado, escreve o motivo.

REGRA DO DONO (RN-18, 22/12/2026, correcao do mockup): gravacao e' acao DO BORDO. Com o bordo silencioso, a
tela **nao** diz "gravando" como se fosse agora: diz **"ultimo retrato <hora>: gravando"** e mostra a hora
do retrato. O que o terra MEDE (se o video chega aqui) continua sendo dito no presente.

REGRA DO DONO (RN-19): a barra de disco e' rotulada — usado de um lado, livre do outro, com a porcentagem
escrita por extenso ("75% usado · 128 GB livre").

REGUA DOS SEIS BLOCOS (medida em `tests/mede-t055b-payloads.py`, 22/12/2026 — nenhum campo adivinhado):
  1. identidade   -> `/api/licenca` (chave_ultimos4, embarcacao_id, endereco, terra_id, estado, painel)
                     + `/api/frota-resumo` (escopo.embarcacao_nome, escopo.empresa_nome)
  2. bordo        -> `/api/frota-resumo` item (`estado`,`em`,`maquina`,`versao_app`,`nao_medido`)
                     + `/api/saude-do-bordo` (`atual.sinais[]` com causa/o_que_fazer)
  3. equipamentos -> `/api/cameras` (`no_ar`,`motivo`,`tracks`,`leitores`,`tipo`) + a ULTIMA DECLARACAO do
                     bordo por camera (`gravando`,`gravando_medido`,`declarado_em` — 073 D7/T060)
  4. conexao      -> `/api/terras` (`endereco`,`estado`,`porta_liberada`,`caminho`,`anunciado_em`) +
                     `/api/saude.anuncio` (`de_pe`,`faltando`)
  5. saude do terra -> `/api/saude` (`versao`) + `/api/sistema` (`uptime_s`,`mediamtx`) +
                     `/api/bordo/serie` (o anel local: `disco`,`disco_livre_gb`,`disco_nome`) +
                     `/api/atualizacoes` (`corrente`,`trilha`)
  6. recusas      -> `/api/auditoria` (`acao`,`alvo`,`em`,`ip`)
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re

# As recusas que o dono quer ver na tela: identidade recusada, prova local ignorada, sessao local recusada,
# licenca de outra embarcacao. Sao ACOES medidas na auditoria — nao ha' lista de texto livre.
ACOES_DE_RECUSA = ("recusad", "ignorad", "outra_embarcacao", "sem_licenca", "bloquead", "revogad")


def _txt(v) -> str:
    return "" if v is None else str(v).strip()


def _q(v) -> str:
    """O nome da embarcacao vai em QUERY STRING — e o do Servidor 2 tem ESPACO ("Bancada testes 2").

    D15/RN-36 (medido na prova `test-089` em 29/12/2026): sem codificar, o pedido saia partido
    (`?embarcacao_id=Bancada testes 2` — o servidor lia so' `Bancada` ou recusava a linha) e o front
    ficava em **BORDO NUNCA VISTO** com a entrega ACEITA (200) e o retrato gravado. Nada adivinhado: a
    leitura do retrato e' medida depois da codificacao.
    """
    from urllib.parse import quote

    return quote(str(v or ""), safe="")


def _quando(iso: str) -> str:
    """'2026-12-22T14:26:00+00:00' -> '22/12 14:26' no FUSO DESTA MAQUINA. Nunca chuta: sem data, ''."""
    bruto = _txt(iso)
    if not bruto:
        return ""
    try:
        q = dt.datetime.fromisoformat(bruto.replace("Z", "+00:00"))
        # D13/RN-29(d) (dono, 23/12/2026 — "horário do anúncio três horas à frente"): o carimbo saía em
        # UTC. O diretório guarda `19:14:04+00:00` e a tela mostrava `19:14` com o relógio local em
        # `16:14`. `astimezone()` sem argumento converte para o fuso da máquina.
        if q.tzinfo is not None:
            q = q.astimezone()
        return q.strftime("%d/%m %H:%M")
    except Exception:  # noqa: BLE001
        return bruto[:16]


def _ha_quanto(iso: str) -> str:
    bruto = _txt(iso)
    if not bruto:
        return ""
    try:
        q = dt.datetime.fromisoformat(bruto.replace("Z", "+00:00"))
        if q.tzinfo is None:
            q = q.replace(tzinfo=dt.timezone.utc)
        s = (dt.datetime.now(dt.timezone.utc) - q).total_seconds()
    except Exception:  # noqa: BLE001
        return ""
    s = max(0, int(s))
    if s < 90:
        return f"há {s} s"
    if s < 5400:
        return f"há {s // 60} min"
    if s < 172800:
        return f"há {s // 3600} h"
    return f"há {s // 86400} dias"


# 60 s de silencio ja' e' atencao na regua do proprio produto (`LIMIARES_DE_SAUDE['mudo_s']`,
# `ground/api.py`): a partir dai' o que esta' na tela NAO e' "agora", e' o ultimo retrato.
SEGUNDOS_ATE_CONSIDERAR_MUDO = 180


def _bordo(buscar, emb: str = "", entrega: dict | None = None) -> dict:
    resumo = buscar("/api/frota-resumo" + (("?embarcacao=" + _q(emb)) if emb else "")) or {}
    escopo = resumo.get("escopo") or {}
    itens = resumo.get("embarcacoes") or []
    item = itens[0] if itens else {}
    # A LEITURA do retrato do bordo e' POR EMBARCACAO (a rota devolve `atual` com a embarcacao pedida;
    # sem o parametro ela devolve a lista da frota e a tela nao acha o bordo DESTA embarcacao — medido em
    # 22/12/2026 na prova `test-081`: o bordo entregava e a tela continuava em "BORDO NUNCA VISTO").
    # D10/RN-26 (dono, 23/12/2026): quando esta instalacao nao sabe a embarcacao (a licenca do Servidor 2
    # nao carrega `embarcacao_id`), o sinal vem de QUEM ENTREGOU — a LISTAGEM ja' carrega o `atual` do
    # retrato mais recente e de quem ele e' (`entrega`, lida uma vez em `montar_dados`).
    saude = (buscar("/api/saude-do-bordo?embarcacao_id=" + _q(emb)) if emb
             else (entrega if entrega is not None else buscar("/api/saude-do-bordo"))) or {}
    atual = saude.get("atual") or {}
    # 075 F10/RN-52 (dono, 29/12/2026 — *"declara o caminho usado na tela dos dois lados"*): o BORDO declara o
    # caminho que USOU dentro do próprio retrato (`retrato.entrega`), que é o payload que ele já entrega. A
    # tela do terra só lê o que o bordo declarou — sem medida ela diz "sem entrega medida", nunca adivinha.
    _ret = atual.get("retrato") if isinstance(atual.get("retrato"), dict) else {}
    _ent_bordo = (_ret or {}).get("entrega") if isinstance((_ret or {}).get("entrega"), dict) else {}
    # D12/RN-28 (dono, 23/12/2026): uma embarcacao pode ter MAIS DE UM equipamento (e mais de um app do
    # bordo). A tela lista cada um com estado, ultimo sinal e versao proprios, e resume a embarcacao —
    # casado pelo uid IMUTAVEL, entao renomear o identificador nao perde sinal.
    eqs_bordo = saude.get("equipamentos") or []
    resumo_bordo = saude.get("resumo") or {}
    em = _txt(item.get("em")) or _txt(atual.get("recebido_em"))
    idade = None
    if em:
        try:
            q = dt.datetime.fromisoformat(em.replace("Z", "+00:00"))
            if q.tzinfo is None:
                q = q.replace(tzinfo=dt.timezone.utc)
            idade = max(0.0, (dt.datetime.now(dt.timezone.utc) - q).total_seconds())
        except Exception:  # noqa: BLE001
            idade = None
    mudo = idade is None or idade >= SEGUNDOS_ATE_CONSIDERAR_MUDO
    problemas = [s for s in (atual.get("sinais") or []) if _txt(s.get("estado")) in ("atencao", "alerta", "problema")]
    if em and not atual:
        # 075 F8/RN-41 (dono, 29/12/2026 — "«nenhum equipamento reportou» ao lado de BORDO CONECTADO"): com
        # o último sinal conhecido pela LISTAGEM da frota (`item.em`), "nunca reportou" é FALSO — o defeito
        # era o retrato por embarcação vir vazio e o sinal de silêncio ser julgado como se não houvesse
        # retrato nenhum. Com retrato, quem fala é a idade medida (o `mudo_s` de `classificar_saude`).
        problemas = [p for p in problemas
                     if not (p.get("sinal") == "mudo_s" and "nunca reportou" in str(p.get("o_que_fazer") or ""))]
    if not itens and not atual:
        estado = "nunca_visto"
    elif mudo:
        estado = "sem_sinal"
    else:
        estado = "conectado"
    # D13/RN-29(e) (dono, 23/12/2026): "nunca visto" era o MESMO texto para "nenhuma entrega chegou" e
    # "chegou e o casamento falhou". A causa é MEDIDA com o que esta instalação sabe — e nada é adivinhado.
    # D15/RN-39 (dono, 29/12/2026 — *"as telas nomeiam o descasamento"*): uma entrega que CHEGOU e levou
    # 401 (token de outra embarcação) entra aqui — a tela diz que chegou e foi RECUSADA, com os dois nomes,
    # em vez do genérico "nenhuma entrega chegou".
    recusa = saude.get("recusas") or {}
    descasa = bool(recusa.get("descasa"))
    # F15/RN-66 (dono, 30/12/2026 11:43 — *"terra e central declaram descasamento com causa e caminho de
    # cura na tela, sem laço silencioso de recusa a cada 10 segundos"*): a tela do terra diz o que FAZER,
    # não só o que houve. O caminho de cura é o mesmo do lado bordo: a entrega retoma o token pela chave.
    acao_descasa = ("o app do bordo retoma o token pela chave sozinho e repete a mesma entrega; se a recusa "
                    "repetir, o app dessa máquina é anterior à retomada — instale o instalador novo (0.104.0 "
                    "ou mais) nela")
    if estado == "nunca_visto":
        if descasa:
            causa = (f"a entrega CHEGOU e foi recusada: o bordo apresentou a embarcação "
                     f"{recusa.get('apresentada')!r} e esta instalação é {recusa.get('da_licenca')!r} — "
                     f"o token de ingestão desta entrega não vale aqui (D15: o token segue a embarcação; "
                     f"o certo entra pela chave no próximo envio)")
        elif not emb:
            causa = "esta instalação não sabe a qual embarcação pertence (licença sem embarcação)"
        else:
            causa = (f"nenhuma entrega chegou para a embarcação {emb!r}: o retrato do bordo desta "
                     f"instalação está vazio")
    elif estado == "sem_sinal":
        causa = ("a última entrega é antiga: o bordo parou de reportar (confira o app do bordo e a rede)")
    else:
        causa = ""
    return {
        "estado": estado,
        "causa": causa,
        "equipamento": _txt(item.get("maquina")) or _txt(atual.get("maquina")),
        "versao_app": _txt(item.get("versao_app")),
        "ultimo_sinal": em,
        "ultimo_sinal_texto": _quando(em),
        "ha_quanto": _ha_quanto(em),
        "retrato": bool(mudo and em),
        "estado_classificado": _txt(item.get("estado")) or _txt(atual.get("estado")),
        # D15/RN-39: o descasamento (entrega recusada por token de outra embarcação) vai nomeado para a tela.
        "descasa": descasa,
        "acao": acao_descasa if descasa else "",
        "entrega_recusada": ({k: recusa.get(k) for k in ("apresentada", "da_licenca", "motivo", "quando", "total")}
                             if descasa else {}),
        "problemas": [{"sinal": _txt(s.get("sinal")), "estado": _txt(s.get("estado")),
                       "o_que_fazer": _txt(s.get("o_que_fazer")), "causa": _txt(s.get("causa"))}
                      for s in problemas],
        "equipamentos": [{"uid": _txt(e.get("uid")), "maquina": _txt(e.get("maquina")),
                          "app": _txt(e.get("app")), "estado": _txt(e.get("estado")),
                          "estado_classificado": _txt(e.get("estado_classificado")),
                          "ultimo_sinal": _txt(e.get("ultimo_sinal")),
                          "ultimo_sinal_texto": _quando(_txt(e.get("ultimo_sinal"))),
                          "versao_app": _txt(e.get("versao_app"))}
                         for e in eqs_bordo],
        "resumo": {"equipamentos": resumo_bordo.get("equipamentos") or len(eqs_bordo),
                   "conectados": resumo_bordo.get("conectados"),
                   "mudos": resumo_bordo.get("mudos"),
                   "pior": _txt(resumo_bordo.get("pior")),
                   "ultimo_sinal": _txt(resumo_bordo.get("ultimo_sinal"))},
        # 075 F10/RN-52: o caminho que o bordo DECLAROU ter usado e o NOME da instalação de destino.
        # Vazio quando o bordo não declarou (bordo antigo) — a tela diz "sem entrega medida".
        "entrega_caminho": _txt(_ent_bordo.get("caminho")),
        "entrega_destino": _txt(_ent_bordo.get("nome_do_destino")) or _txt(_ent_bordo.get("terra_id_do_destino")),
        "entrega_base": _txt(_ent_bordo.get("endereco")),
        "entrega_em": _txt(_ent_bordo.get("em")),
    }


def _equipamentos(buscar, emb: str = "") -> list:
    cams = (buscar("/api/cameras" + (("?embarcacao=" + _q(emb)) if emb else "")) or {}).get("cameras") or []
    # 075 F8/RN-41 (dono, 29/12/2026 — "um segundo Radar genérico"): a leitura do radar vai COM a
    # embarcação desta licença. Sem o parâmetro, a rota devolve o radar da PRIMEIRA embarcação da tabela
    # (`ground/api.py:6074-6084`) — medido no aceite da 0.97.0: a tela mostrava o radar de outra embarcação.
    radar = (buscar("/api/embarcacoes/radar" + (("?embarcacao_id=" + _q(emb)) if emb else "")) or {}).get("radar") or {}
    saida = []
    for c in cams:
        no_ar = bool(c.get("no_ar"))
        gravando = c.get("gravando")
        declarado_em = _txt(c.get("declarado_em"))
        # O BORDO MEDIU a gravacao? `gravando_medido` falso = ele so' declarou um DESEJO, nao a medida:
        # nesse caso a tela nao afirma "gravando" (foi assim que a tela mentiu na rodada 029/032).
        medido = c.get("gravando_medido")
        sem_medida = (medido is False) or (medido is None and gravando is None)
        if medido is False:
            gravando = None
            texto_grav = "o bordo não mediu a gravação nesta câmera"
        elif gravando is None:
            texto_grav = "sem declaração do bordo"
        else:
            texto_grav = "gravando" if gravando else "sem gravação"
        saida.append({
            "nome": _txt(c.get("rotulo")),
            "id": _txt(c.get("id")),
            "tipo": _txt(c.get("tipo")) or "camera",
            # O QUE O TERRA MEDE, no presente:
            "transmitindo": no_ar,
            "transmitindo_texto": "chegando ao terra" if no_ar else (_txt(c.get("motivo")) or "não chega vídeo"),
            "leitores": c.get("leitores"),
            # O QUE O BORDO DISSE (RN-18): com o bordo silencioso isto e' o ULTIMO RETRATO, com a hora.
            "gravando": gravando,
            "gravando_retrato": _quando(declarado_em),
            "gravando_texto": texto_grav,
            "congelado": bool(declarado_em) and not sem_medida,
        })
    # 075 F8/RN-41: a linha genérica "Radar" só entra quando esta embarcação NÃO tem a câmera de radar
    # cadastrada. Antes ela era somada sempre — "dois radares onde o bordo tem um" (medido no aceite).
    tem_radar = any(str(x.get("tipo") or "") == "radar" for x in saida)
    if radar and not tem_radar:
        saida.append({"nome": "Radar", "id": "radar", "tipo": "radar", "transmitindo": None,
                      "transmitindo_texto": "sem medida de fluxo do radar", "leitores": None,
                      "gravando": None, "gravando_retrato": "", "gravando_texto": "o bordo é quem grava o radar",
                      "congelado": False})
    return saida


def _conexao(buscar) -> dict:
    terras = (buscar("/api/terras") or {}).get("terras") or []
    t = terras[0] if terras else {}
    anuncio = ((buscar("/api/saude") or {}).get("anuncio") or {})
    caminho = _txt(t.get("caminho"))
    if caminho == "direto" or t.get("porta_liberada"):
        texto = "conexão direta (porta liberada no seu roteador)"
    elif caminho == "encontro" or caminho == "vps":
        texto = "encontro pelo servidor central (não precisa abrir porta)"
    elif caminho == "tunel":
        texto = "túnel"
    elif caminho in ("", "pendente"):
        texto = "ainda não anunciado — o bordo não sabe como chegar até este terra"
    else:
        texto = caminho
    return {"endereco_anunciado": _txt(t.get("endereco")), "anunciado": not bool(t.get("endereco_pendente")),
            "estado_do_anuncio": _txt(t.get("estado")) or "pendente", "anunciado_em": _quando(t.get("anunciado_em")),
            "porta_liberada": bool(t.get("porta_liberada")), "caminho": caminho, "em_linguagem_simples": texto,
            "anuncio_de_pe": bool(anuncio.get("de_pe")), "anuncio_faltando": anuncio.get("faltando") or []}


def _saude_do_terra(buscar) -> dict:
    saude = buscar("/api/saude") or {}
    sistema = (buscar("/api/sistema") or {}).get("sistema") or {}
    serie = buscar("/api/bordo/serie?pontos=1") or {}
    pontos = serie.get("pontos") or []
    p = pontos[-1] if pontos else {}
    atual = (buscar("/api/atualizacoes") or {})
    corrente = atual.get("corrente") or {}
    return {
        "servico": "de pé" if saude.get("ok") else "não respondeu",
        "versao": _txt(saude.get("versao")) or "versão não informada",
        "uptime_s": sistema.get("uptime_s"),
        "mediamtx": bool(sistema.get("mediamtx")),
        "disco": {"nome": _txt(p.get("disco_nome")) or "disco do terra",
                  "usado_pct": p.get("disco"), "livre_gb": p.get("disco_livre_gb"),
                  "medido_em": _txt(p.get("t")), "de_onde": _txt(serie.get("origem"))},
        "atualizacao": {"trilha_integra": bool(corrente.get("ok")), "eventos": corrente.get("eventos"),
                        "pendentes": len(atual.get("trilha") or [])},
    }


def _recusas(buscar) -> list:
    linhas = (buscar("/api/auditoria") or {}).get("auditoria") or []
    saida = []
    for x in linhas:
        acao = _txt(x.get("acao")).lower()
        if any(t in acao for t in ACOES_DE_RECUSA):
            # 075 F8/RN-44 (dono, 29/12/2026 — "sem dizer de quem, quando e se já resolvidas"): a hora vai
            # FORMATADA (o cru ISO não diz nada a quem está na tela) e o alvo já carrega os dois nomes
            # ("apresentada -> licenca X"); a recusa resolvida sai da lista pela entrega aceita (api.py).
            saida.append({"quando": _quando(_txt(x.get("em"))), "titulo": _txt(x.get("acao")),
                          "detalhe": _txt(x.get("alvo")), "ip": _txt(x.get("ip"))})
    return saida[:10]


def montar_dados(buscar) -> dict:
    """O contrato dos seis blocos. `buscar(rota) -> dict` le' uma rota (a mesma instalacao ou o lado terra)."""
    # O escopo do resumo tem de ser ESTA embarcacao: a licenca e' quem diz qual e'.
    lic = buscar("/api/licenca") or {}
    emb = _txt(lic.get("embarcacao_id"))
    # D10/RN-26: sem a embarcacao na licenca, ela vem da ENTREGA (a fonte do sinal). UMA leitura so'.
    entrega = None
    if not emb:
        entrega = buscar("/api/saude-do-bordo") or {}
        emb = _txt(entrega.get("embarcacao_id"))
    bordo = _bordo(buscar, emb, entrega)
    _fr = buscar("/api/frota-resumo" + (("?embarcacao=" + _q(emb)) if emb else "")) or {}
    escopo = (_fr.get("escopo") or {})
    # D13/RN-29(b) (dono, 23/12/2026 — "Empresa não medida"): a empresa sai do escopo, do CADASTRO desta
    # instalação ou da LICENÇA, e a tela diz DE ONDE veio; sem nenhuma das três, diz o MOTIVO da leitura
    # que falhou — nunca "não medida" por efeito de 401.
    _empresa = _txt(escopo.get("empresa_nome")) or _txt(lic.get("cliente_nome"))
    _empresa_onde = ("cadastro" if _txt(escopo.get("empresa_nome"))
                     else ("licença" if _txt(lic.get("cliente_nome")) else ""))
    _empresa_falta = "" if _empresa else (_txt(_fr.get("_erro"))
                                          or "nem no cadastro desta instalação nem na licença")
    identidade = {
        "papel": "terra",
        "empresa": _empresa,
        "empresa_onde": _empresa_onde,
        "empresa_falta": _empresa_falta,
        "embarcacao": _txt(escopo.get("embarcacao_nome")) or _txt(lic.get("embarcacao_nome")),
        "embarcacao_id": emb,
        "chave_ultimos4": _txt(lic.get("chave_ultimos4")) or (_txt(lic.get("chave"))[-4:]),
        "endereco_do_lado_terra": _txt(lic.get("endereco")),
        # D8/RN-22: "Servidor central" e' o DIRETORIO (a VPS/lado terra que registra esta instalacao),
        # nunca o proprio endereco desta maquina. `endereco` (o de cima) e' o "endereco anunciado".
        "servidor_central": _txt(lic.get("diretorio")),
        "terra_id": _txt(lic.get("terra_id")),
        "maquina": _txt(lic.get("maquina")),
        "ativada": bool(lic.get("ativada")), "estado_da_licenca": _txt(lic.get("estado")) or "sem licença",
        "texto_da_licenca": _txt(lic.get("texto")),
    }
    return {"identidade": identidade, "bordo": bordo, "equipamentos": _equipamentos(buscar, emb),
            "conexao": _conexao(buscar), "saude": _saude_do_terra(buscar), "recusas": _recusas(buscar),
            "agora": dt.datetime.now().astimezone().strftime("%d/%m %H:%M")}


# ---------------------------------------------------------------------------------------------------
# A TELA
# ---------------------------------------------------------------------------------------------------
PAGINA = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LECSOR · Terra</title>
<style>
:root{--fundo:#0a0f1a;--painel:#111826;--painel2:#0d1420;--borda:#1e293b;--borda2:#243044;
 --texto:#e6edf7;--texto2:#94a3b8;--marca:#E2604A;--ok:#22c55e;--atencao:#f59e0b;--ruim:#ef4444}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--texto);
 font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.topo{display:flex;align-items:center;gap:14px;padding:14px 22px;background:var(--painel);
 border-bottom:1px solid var(--borda)}
.topo b{font-size:16px;letter-spacing:.02em}.topo .pli{margin-left:auto;display:flex;align-items:center;gap:8px;
 padding:6px 12px;border-radius:999px;border:1px solid var(--borda2);background:var(--painel2);font-size:13px}
.dot{width:9px;height:9px;border-radius:50%;background:var(--atencao);display:inline-block}
.ok .dot{background:var(--ok)}.ruim .dot{background:var(--ruim)}.atencao .dot{background:var(--atencao)}
.faixa{margin:0;padding:12px 22px;font-weight:600}.faixa.ruim{background:#3b1214;color:#fecaca;border-bottom:1px solid #7f1d1d}
.faixa.ok{background:#0f2a1a;color:#bbf7d0;border-bottom:1px solid #166534}
.moldura{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:16px 22px 30px}
.plt{background:var(--painel);border:1px solid var(--borda);border-radius:12px;padding:14px 16px}
.plt.largo{grid-column:1/-1}
.plt h2{margin:0 0 10px;font-size:14px;text-transform:uppercase;letter-spacing:.06em;color:var(--texto2)}
.plt h2 em{text-transform:none;letter-spacing:0;color:var(--texto2);font-weight:400}
dl{display:grid;grid-template-columns:180px 1fr;gap:6px 14px;margin:0}
dt{color:var(--texto2)}dd{margin:0}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--borda)}
th{color:var(--texto2);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.04em}
.selo{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;border:1px solid transparent}
.s-ok{background:#0f2a1a;color:#86efac;border-color:#166534}
.s-atencao{background:#3a2a08;color:#fde68a;border-color:#a16207}
.s-ruim{background:#3b1214;color:#fecaca;border-color:#7f1d1d}
.barra{display:flex;align-items:center;gap:10px}
.barra .trilha{flex:1;height:10px;background:#1b2435;border-radius:999px;overflow:hidden}
.barra .trilha i{display:block;height:100%;background:var(--ok)}
.barra .trilha.quase i{background:var(--atencao)}.barra .trilha.cheio i{background:var(--ruim)}
.rotulo{color:var(--texto2);font-size:11.5px;text-transform:uppercase;letter-spacing:.05em}
.mono{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
.nota{margin:0 0 9px;color:#fde68a;font-size:12.5px}
.recusa{border-left:3px solid var(--ruim);padding:6px 0 6px 10px;margin-bottom:8px}
.recusa b{display:block}.recusa span{color:var(--texto2);font-size:12.5px}
.pe{padding:0 22px 26px;color:var(--texto2);font-size:12px}
</style></head><body>
<header class="topo">
  <b>LECSOR <span style="color:var(--marca)">·</span> TERRA</b>
  <span id="versao" class="mono" style="color:var(--texto2)"></span>
  <span id="pilula" class="pli atencao"><i class="dot"></i><span id="pilula_txt">medindo…</span></span>
</header>
<div id="faixa" class="faixa ok">medindo o estado desta instalação…</div>
<main class="moldura">
  <section class="plt" id="bl-identidade"><h2>1 · Este terra <em>— de quem ele é</em></h2><dl id="identidade"></dl></section>
  <section class="plt" id="bl-bordo"><h2>2 · Bordo desta embarcação</h2><dl id="bordo"></dl><div id="bordo_equipamentos"></div><div id="bordo_problemas"></div></section>
  <section class="plt largo" id="bl-equipamentos"><h2>3 · Câmeras e radar <em>sem abrir vídeo</em></h2><div id="nota_equip"></div><table><thead><tr>
    <th>Equipamento</th><th>Gravando (bordo)</th><th>Transmitindo (medido aqui)</th><th>O que o terra vê</th></tr></thead>
    <tbody id="equipamentos"></tbody></table></section>
  <section class="plt" id="bl-conexao"><h2>4 · Como o bordo chega até este terra</h2><dl id="conexao"></dl></section>
  <section class="plt" id="bl-saude"><h2>5 · Saúde deste terra</h2><dl id="saude"></dl></section>
  <section class="plt largo" id="bl-recusas"><h2>6 · Erros e recusas</h2><div id="recusas"></div></section>
</main>
<p class="pe" id="pe">leitura de <span class="mono" id="agora"></span> — esta tela só desenha o que o servidor mede.</p>
<script>
const S = (id) => document.getElementById(id);
const esc = (t) => String(t==null?'':t).replace(/[<>&]/g, c=>({'<':'&lt;','>':'&gt;','&':'&amp;'}[c]));
const linha = (dt,dd) => '<dt>'+esc(dt)+'</dt><dd>'+dd+'</dd>';
const selo = (txt,cls) => '<span class="selo '+cls+'">'+esc(txt)+'</span>';
const CLASSES = {ok:'s-ok', atencao:'s-atencao', alerta:'s-atencao', problema:'s-ruim'};
const CLASSES_BORDO = {conectado:'s-ok', sem_sinal:'s-ruim', nunca_visto:'s-ruim'};
const TEXTO_BORDO = {conectado:'BORDO CONECTADO', sem_sinal:'SEM SINAL DO BORDO', nunca_visto:'BORDO NUNCA VISTO'};

function desenha(d){
  const b = d.bordo||{}, id = d.identidade||{}, eq = d.equipamentos||[], cx = d.conexao||{};
  const sa = d.saude||{}, rc = d.recusas||[], disco = sa.disco||{};
  S('versao').textContent = sa.versao ? ('v' + sa.versao) : 'versão não informada';
  S('agora').textContent = d.agora || '';
  // ---- pilula do bordo
  const cls = CLASSES_BORDO[b.estado] || 's-atencao';
  const quando = b.ha_quanto ? (' · ' + b.ha_quanto) : '';
  S('pilula').className = 'pli ' + (b.estado==='conectado' ? 'ok' : 'ruim');
  S('pilula_txt').textContent = (TEXTO_BORDO[b.estado] || 'BORDO INDEFINIDO') + quando;
  // ---- 1 identidade
  S('identidade').innerHTML =
    linha('Empresa', (id.empresa
      ? esc(id.empresa) + (id.empresa_onde ? ' <span style="color:var(--texto2)">('+esc(id.empresa_onde)+')</span>' : '')
      : 'não medida' + (id.empresa_falta ? ' <span style="color:var(--texto2)">('+esc(id.empresa_falta)+')</span>' : ''))) +
    linha('Embarcação', '<b>'+esc(id.embarcacao || 'não medida')+'</b>') +
    linha('Chave da embarcação', '<span class="mono">···· '+esc(id.chave_ultimos4||'????')+'</span> '+
      '<a href="/licenca" style="color:var(--marca)">trocar chave</a>') +
    linha('Licença', (id.ativada ? selo(id.estado_da_licenca,'s-ok') : selo(id.estado_da_licenca,'s-ruim')) +
      ' <span style="color:var(--texto2)">'+esc(id.texto_da_licenca||'')+'</span>') +
    linha('Este terra (esta máquina)', '<span class="mono">'+esc(id.terra_id||'sem identificação')+'</span>'+
      (id.divergencia_da_chave ? ' <span class="selo s-atencao">a chave diz '+esc(id.terra_id_da_chave||'?')+'</span>' : '')) +
    linha('Máquina', '<span class="mono">'+esc(id.maquina||'não medida')+'</span>') +
    linha('Servidor central', '<span class="mono">'+esc(id.servidor_central||'não configurado')+'</span>') +
    linha('Endereço anunciado (onde o bordo entrega)', '<span class="mono">'+esc(id.endereco_do_lado_terra||'não anunciado')+'</span>'+
      (id.terra_id ? ' <span style="color:var(--texto2)">· instalação de destino: '+esc(id.terra_id)+'</span>' : ''));
  // ---- 2 bordo
  S('bordo').innerHTML =
    linha('Estado', b.estado==='conectado' ? selo('reportando agora','s-ok')
        : (b.estado==='sem_sinal' ? selo('sem sinal desde '+esc(b.ultimo_sinal_texto||'—'),'s-ruim') : selo('nunca reportou','s-ruim'))) +
    linha('Equipamento', esc(b.equipamento||'não identificado')) +
    linha('Último sinal de vida', (b.ultimo_sinal_texto ? esc(b.ultimo_sinal_texto)+' <span style="color:var(--texto2)">('+esc(b.ha_quanto)+')</span>' : 'nenhum sinal recebido'+(b.causa ? ' <span style="color:var(--texto2)">— '+esc(b.causa)+'</span>' : ''))) +
    linha('Versão do app do bordo', esc(b.versao_app||'não medida')) +
    linha('Entrega do bordo (caminho usado)', (b.entrega_caminho
      ? selo(b.entrega_caminho==='anunciado' ? 'terra anunciado desta embarcação'
           : (b.entrega_caminho==='diretorio' ? 'diretório (queda)' : b.entrega_caminho),
           b.entrega_caminho==='anunciado' ? 's-ok' : 's-atencao') +
        ' <span style="color:var(--texto2)">'+esc((b.entrega_destino ? b.entrega_destino+' · ' : '')
          + (b.entrega_base||'') + (b.entrega_em ? (' · '+b.entrega_em) : ''))+'</span>'
      : '<span style="color:var(--texto2)">sem entrega medida</span>'));
  // ---- 2b EQUIPAMENTOS DO BORDO (D12/RN-28): uma embarcacao pode ter mais de um
  const eb = b.equipamentos||[], rb = b.resumo||{};
  S('bordo_equipamentos').innerHTML = eb.length
    ? '<table style="margin:8px 0 4px"><thead><tr><th>Equipamento do bordo</th><th>App</th><th>Estado</th>' +
      '<th>Último sinal</th><th>Versão</th></tr></thead><tbody>' +
      eb.map(e=>'<tr><td><b>'+esc(e.maquina||'não identificado')+'</b>'+
        '<div class="mono" style="color:var(--texto2);font-size:11.5px">'+esc(String(e.uid||'').slice(0,12))+'…</div></td>'+
        '<td>'+esc(e.app||'—')+'</td>'+
        '<td>'+(e.estado==='conectado' ? selo('reportando','s-ok')
              : (e.estado==='sem_sinal' ? selo('mudo'+(e.ultimo_sinal_texto?(' desde '+e.ultimo_sinal_texto):''),'s-ruim')
                 : selo('nunca reportou','s-ruim')))+'</td>'+
        '<td>'+(e.ultimo_sinal_texto?esc(e.ultimo_sinal_texto):'nenhum')+'</td>'+
        '<td>'+esc(e.versao_app||'—')+'</td></tr>').join('')+'</tbody></table>'+
      '<div style="color:var(--texto2);font-size:12px">resumo da embarcação: '+
      esc(rb.conectados==null?'—':String(rb.conectados))+' conectado(s) de '+
      esc(rb.equipamentos==null?'—':String(rb.equipamentos))+' equipamento(s)'+
      (rb.mudos?(' · '+esc(String(rb.mudos))+' mudo(s)'):'')+
      (rb.pior?(' · pior estado: '+esc(rb.pior)):'')+'</div>'
    : '<div style="color:var(--texto2);font-size:12.5px;margin-top:6px">' + (b.ultimo_sinal_texto
        ? 'o último retrato do bordo é de '+esc(b.ultimo_sinal_texto)+' ('+esc(b.ha_quanto||'')+'); ele não mandou a lista de equipamentos neste retrato'
        : 'nenhum equipamento do bordo reportou ainda') + '</div>';
  const pr = b.problemas||[];
  S('bordo_problemas').innerHTML = pr.length
    ? pr.map(p=>'<div class="recusa" style="border-color:var(--atencao)"><b>'+esc(p.sinal)+' — '+esc(p.estado)+'</b><span>'+esc(p.o_que_fazer)+'</span></div>').join('')
    : (b.estado==='conectado' ? '<div style="color:var(--texto2);font-size:12.5px">nenhum sinal fora da régua</div>'
                              : '<div style="color:var(--texto2);font-size:12.5px">sem retrato do bordo para julgar</div>');
  // ---- 3 equipamentos (RN-18: o do bordo e' ultimo retrato; o medido aqui e' agora)
  const mudo = (b.estado !== 'conectado');
  S('nota_equip').innerHTML = mudo
    ? '<p class="nota">O bordo não responde' + (b.ultimo_sinal_texto?(' desde '+esc(b.ultimo_sinal_texto)):'') +
      ': a coluna <b>Gravando</b> é o <b>último retrato recebido</b> (sem o bordo, o terra não sabe o que acontece agora) e ' +
      '<b>Transmitindo</b> é o que o terra MEDE — não chega vídeo aqui.</p>' : '';
  S('equipamentos').innerHTML = eq.map(e=>{
    const g = (e.gravando===null) ? selo(e.gravando_texto,'s-atencao')
      : selo((mudo && e.gravando_retrato ? 'último retrato '+e.gravando_retrato+': ' : '')+e.gravando_texto, mudo?'s-atencao':(e.gravando?'s-ok':'s-ruim'));
    const t = (e.transmitindo===null) ? selo(e.transmitindo_texto,'s-atencao')
      : selo(e.transmitindo ? 'chegando ao terra' : 'não chega vídeo', e.transmitindo?'s-ok':'s-ruim');
    const visto = e.transmitindo ? 'no ar agora' : (e.transmitindo_texto||'sem medida');
    return '<tr><td><b>'+esc(e.nome)+'</b><div style="color:var(--texto2);font-size:12px">'+esc(e.tipo)+'</div></td>'+
      '<td>'+g+'</td><td>'+t+'</td><td>'+esc(visto)+'</td></tr>';
  }).join('') || '<tr><td colspan="4" style="color:var(--texto2)">nenhum equipamento cadastrado para esta embarcação</td></tr>';
  // ---- 4 conexao
  S('conexao').innerHTML =
    linha('Endereço anunciado', cx.anunciado ? '<span class="mono">'+esc(cx.endereco_anunciado)+'</span>'
        : selo('não anunciado','s-ruim')) +
    linha('Estado do anúncio', selo(cx.estado_do_anuncio,'') + (cx.anunciado_em ? ' <span style="color:var(--texto2)">em '+esc(cx.anunciado_em)+'</span>' : '')) +
    linha('Caminho de conexão', esc(cx.em_linguagem_simples||'não medido')) +
    linha('Anúncio de pé', cx.anuncio_de_pe ? selo('sim','s-ok') : selo('não — falta: '+esc((cx.anuncio_faltando||[]).join(', ')||'motivo não informado'),'s-ruim'));
  // ---- 5 saude do terra (RN-19: barra rotulada, usado E livre)
  const pct = (typeof disco.usado_pct === 'number') ? disco.usado_pct : null;
  const clsD = pct===null ? '' : (pct>=95?'cheio':(pct>=88?'quase':''));
  const barra = (pct===null)
    ? '<span class="rotulo">usado</span> <span style="color:var(--texto2)">disco não medido</span>'
    : '<span class="rotulo">usado</span><div class="barra"><div class="trilha '+clsD+'"><i style="width:'+pct+'%"></i></div>'+
      '<span class="mono"><b>'+pct+'% usado</b>'+(disco.livre_gb!=null?(' · '+disco.livre_gb+' GB livre'):'')+'</span></div>'+
      '<div style="color:var(--texto2);font-size:12px">'+esc(disco.nome||'disco')+(disco.de_onde?(' · medido no '+esc(disco.de_onde)):'')+'</div>';
  S('saude').innerHTML =
    linha('Serviço', sa.servico==='de pé' ? selo('de pé','s-ok') : selo(sa.servico||'não respondeu','s-ruim')) +
    linha('Versão instalada', '<span class="mono">'+esc(sa.versao||'não informada')+'</span>') +
    linha('Vídeo (mediamtx)', sa.mediamtx ? selo('de pé','s-ok') : selo('não respondeu','s-atencao')) +
    linha('Disco', barra) +
    linha('Atualização', sa.atualizacao && sa.atualizacao.pendentes
        ? selo(sa.atualizacao.pendentes+' pedido(s) na trilha','s-atencao')
        : (sa.atualizacao && sa.atualizacao.trilha_integra ? selo('em dia','s-ok') : selo('trilha a conferir','s-atencao')));
  // ---- 6 recusas
  S('recusas').innerHTML = rc.length
    ? rc.map(r=>'<div class="recusa"><b>'+esc(r.titulo)+'</b><span>'+esc(r.detalhe)+(r.quando?(' · '+esc(r.quando)):'')+(r.ip?(' · de '+esc(r.ip)):'')+'</span></div>').join('')
    : '<div style="color:var(--texto2);font-size:12.5px">nenhuma recusa registrada</div>';
  // ---- faixa do topo: estado errado OBVIO (nada de verde generico)
  const erros = [];
  if (b.estado === 'sem_sinal') erros.push('o bordo não dá sinal — dados do bordo são o último retrato'+ (b.ultimo_sinal_texto?(' de '+b.ultimo_sinal_texto):''));
  if (b.estado === 'nunca_visto') erros.push('este terra nunca viu o bordo desta embarcação');
  if (!cx.anunciado) erros.push('este terra ainda não está anunciado no diretório (o bordo não sabe chegar aqui)');
  if (!id.ativada) erros.push('licença não ativa');
  if (rc.length) erros.push(rc.length+' recusa(s) de entrega nesta instalação'+
    (rc[0].detalhe ? (': '+rc[0].detalhe+(rc[0].quando?(' · '+rc[0].quando):'')) : ''));
  const f = S('faixa');
  if (erros.length){ f.className='faixa ruim'; f.textContent='O QUE ESTÁ ERRADO: ' + erros.join(' · '); }
  else { f.className='faixa ok'; f.textContent='Nada pendente: bordo reportando, terra anunciado, licença ativa.'; }
}
async function carrega(){
  try{
    const r = await fetch('/terra/dados', {cache:'no-store'});
    if(!r.ok) throw new Error('HTTP '+r.status);
    desenha(await r.json());
  }catch(e){
    const f=S('faixa'); f.className='faixa ruim'; f.textContent='não consegui ler o estado desta instalação ('+e.message+')';
  }
}
carrega(); setInterval(carrega, 15000);
</script></body></html>
"""
