# Spec Impact Matrix

| Componente | Impacta | Direção |
|---|---|---|
| licenca (`ground/licenca.py`, `api.py:292`) | transmissao, ordens, varredura | bloqueia/libera captura |
| desejo_camera / config_bordo | agente_de_ordens, ingestao.ligar_camera | terra → bordo |
| estado_bordo / config_aplicada_bordo | telas do admin (desejada × aplicada) | bordo → terra |
| repasse (`ground/repasse.py`) | cadastro no terra, producao, telas do cliente | bordo → terra |
| ingestao (`ground/ingestao.py`) | producao, trecho, envios | produz medicao |
| hd/gravacao_continua | hd_catalogo, hd_pedidos, trechos | bordo → cliente |
| gravacao (terra) | gravacoes, auditoria | terra |
| saude_do_bordo | resumo_da_frota, painel do admin | bordo → terra |
| supabase (RLS) | telas de cliente/observador | nuvem |
Fonte: leitura cruzada dos módulos citados em `code-analysis.md`. 🟡 (matriz derivada)
