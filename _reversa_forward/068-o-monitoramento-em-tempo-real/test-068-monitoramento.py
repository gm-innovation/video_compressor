"""068 — Prova do monitoramento em tempo real (a prova vem ANTES do código).

Roda contra o PRODUTO de verdade (`ground/` no `sys.path`), não contra cópia:
o que esta prova mede é exatamente o que o bordo e o terra fazem.

Casos (T004–T005 / as correções do `roadmap.md` §6):
  1. A cadência do retrato no bordo é **10 s** por padrão (era 60 s).
  2. A env `LECSOR_ESPERA_DA_SAUDE` continua mandando (override).
  3. O piso de 10 s continua valendo (env baixa não desce mais que isso).
  4. O limiar de "sem reportar" (`mudo_s`) acompanha a cadência nova: 60 s / 180 s.
  5. Coerência medida: o limiar NÃO pode tolerar mais do que ~30 ciclos de silêncio.
  6. Com a régua nova, um bordo calado há 61 s JÁ não é "ok" (era ok até 180 s).
  7. Retrato fresco (5 s) continua "ok" — a régua nova não inventa alarme.
  8. A janela anti-pisca de 300 s continua de pé (a correção de 11/12/2026 não se perde).
  9. Guarda de regressão: CPU 95 % / memória 95 % continuam "problema".

Uso (do diretório do repo):
    uv run --with pytest --python 3.14 pytest -q _reversa_forward/068-o-monitoramento-em-tempo-real/test-068-monitoramento.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]          # raiz do repo (…/_reversa_forward/068-…/arquivo)
sys.path.insert(0, str(RAIZ / "ground"))

import agente_de_ordens as AG      # noqa: E402  (bordo: quem manda o retrato)
import api as API                  # noqa: E402  (terra: quem classifica e mostra)

CADENCIA_ALVO = 10.0               # roadmap.md §6
LIMIAR_ATENCAO_ALVO = 60.0         # 6 ciclos de silêncio
LIMIAR_PROBLEMA_ALVO = 180.0       # 18 ciclos

RETRATO_OK = {
    "cpu_pct": 12.0,
    "memoria_pct": 30.0,
    "discos": [{"nome": "hd do radar", "usado_pct": 40.0, "livre_gb": 100.0, "total_gb": 200.0}],
    "ffmpeg": {"presente": True, "versao": "6.1"},
    "agente": {"laco_vivo": True, "idade_s": 3},
    "mediamtx": {"ativo": True, "caminhos": 3},
    "banco": {"erros_24h": 0},
}


@pytest.fixture(autouse=True)
def _sem_env(monkeypatch):
    """Nenhum caso pode depender de variável de ambiente do host."""
    monkeypatch.delenv("LECSOR_ESPERA_DA_SAUDE", raising=False)


# --------------------------------------------------------------------------- cadência do bordo

def test_cadencia_padrao_e_dez_segundos():
    """T004 — o produto tem de reportar de 10 em 10 s SEM ninguém configurar nada."""
    assert AG.intervalo_da_saude() == CADENCIA_ALVO


def test_cadencia_respeita_a_env(monkeypatch):
    """T004 — quem opera ainda pode mandar por variável (45 s)."""
    monkeypatch.setenv("LECSOR_ESPERA_DA_SAUDE", "45")
    assert AG.intervalo_da_saude() == 45.0


def test_cadencia_nao_desce_do_piso(monkeypatch):
    """T004 — o piso continua 10 s (env menor não vira enxurrada de retrato)."""
    monkeypatch.setenv("LECSOR_ESPERA_DA_SAUDE", "1")
    assert AG.intervalo_da_saude() == CADENCIA_ALVO


# --------------------------------------------------------------------------- régua do "sem reportar"

def test_limiar_de_mudo_acompanha_a_cadencia():
    """T005 — trocar a cadência sem mexer no limiar deixaria o painel verde com o bordo calado 3 min."""
    lim = API.LIMIARES_DE_SAUDE["mudo_s"]
    assert lim["atencao"] == LIMIAR_ATENCAO_ALVO
    assert lim["problema"] == LIMIAR_PROBLEMA_ALVO


def test_limiar_de_mudo_e_coerente_com_o_ciclo():
    """Invariante: 'atenção' com poucos ciclos perdidos, 'problema' com no máximo ~30 ciclos (5 min)."""
    cad = AG.intervalo_da_saude()
    lim = API.LIMIARES_DE_SAUDE["mudo_s"]
    assert lim["atencao"] >= 3 * cad, "atenção cedo demais: alarme falso a cada perda de ciclo"
    assert lim["problema"] <= 30 * cad, "problema tarde demais: o painel tolera o bordo calado por muito tempo"


def test_bordo_calado_ha_61s_ja_nao_e_ok():
    """A régua nova: 61 s de silêncio (6 retratos perdidos a 10 s) JÁ é atenção."""
    estado = API.classificar_saude(RETRATO_OK, 61.0)["estado"]
    assert estado != "ok", "o painel diria 'ok' de um bordo que parou de reportar há 6 ciclos"


def test_retrato_fresco_continua_ok():
    """Nada de alarme falso: retrato de 5 s, máquina sã = ok."""
    assert API.classificar_saude(RETRATO_OK, 5.0)["estado"] == "ok"


def test_janela_anti_pisca_continua_de_pe():
    """A correção de 11/12/2026 (o alerta não pisca) NÃO pode ser perdida nesta rodada."""
    assert API.JANELA_ALERTA_S >= 300.0


# --------------------------------------------------------------------------- guarda de regressão

def test_cpu_e_memoria_no_teto_continuam_problema():
    """A régua de CPU/memória não muda nesta rodada."""
    r = dict(RETRATO_OK, cpu_pct=95.0, memoria_pct=95.0)
    assert API.classificar_saude(r, 3.0)["estado"] == "problema"
