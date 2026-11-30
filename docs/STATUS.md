# Status

## Current Phase

Phase 22 — BL-064 preservado; BL-068..070 executados: sanity checks concluídos e live gate bloqueado apenas por rede externa.

## Completed

- Backend: `src/server.py`, FastAPI, `/api/status`, `/api/snapshot`.
- Frontend: `MONITOR_HTML` em `src/charts.py`, um SVG principal, filtros básicos e auto-refresh.
- Schema: `src/normalization.py`; adapters em `src/exchange_clients.py`.
- Cache: `src/cache.py`, com estado e histórico isolados por asset e falha isolada da fonte.
- Testes existentes: 19 passam antes desta evolução.
- Cards dinâmicos, units/coverage, Material/Near Spot, overlays, history/change, Gamma Flip, expiry breakdown, exchange compare e quality detail implementados.
- `/api/history` expõe os snapshots retidos pelo cache e o backend persiste novos snapshots em `data/snapshots/`.
- Fixtures locais históricas preservadas; a coleta operacional usa Deribit para crypto e Alpaca para NASDAQ/SPX.
- vNext: viewport material AUTO/NEAR/ALL, cards estruturais permanentes, Vanna/Charm native/estimated, exposure/coverage, analytics compactas e agrupamento de níveis.
- Polish visual institucional concluído: cards em dois níveis, filtros agrupados, métricas contextuais no gráfico, labels agrupadas e status bar compacta.
- Alpaca restaurado como segundo source isolado: SPX direto e NASDAQ via proxy QQQ explicitamente identificado; filtro de ativo e source routing retornam pelo backend.
- Testes totais antes desta iteração: 77; os contratos atuais elevam a suíte para 83 testes.
- Deribit continua como source de crypto; Alpaca é usado somente para NASDAQ/SPX; OKX, Binance e Bybit continuam removidas.
- Entrypoint raiz `server.py` adicionado para que `python -m uvicorn server:app` funcione diretamente no checkout.
- Launcher `run_monitor.py` adicionado; escolhe automaticamente uma porta livre quando 8000 já está ocupada.
- BUG-005 corrigido: a simplificação Deribit-only havia fixado o collector em BTC, removido o asset selector e deixado o cache/status global; o template também possuía contratos DOM antigos que interrompiam o render após os cards.
- Deribit agora descobre BTC, ETH e USDC com opções ativas, coleta por currency com requests concorrentes limitados, e expõe `/api/assets`.
- Cache, histórico, filtros, cards, níveis e título do monitor são indexados pelo `asset`; a primeira coleta de um ativo novo não herda `STALE` de outro ativo.
- Smoke real: catálogo Deribit retornou BTC/ETH/USDC; coleta BTC retornou 830 instrumentos, spot 64841.09, OI 325182.9, GEX 83.3M e DEX 190.7M; endpoint ETH retornou LIVE, spot 1913.82 e 23 pontos no filtro near-spot.

## Audit findings

- Cards atuais são fixos e exibem métricas GEX mesmo com DEX/OI selecionado.
- `build_view` agrega pontos, mas não calcula métricas específicas por modelo, Gamma Flip, coverage ou mudanças temporais.
- `profile_levels` possui POCs/VA, mas overlays não são configuráveis e walls precisam permanecer semanticamente explícitos.
- Snapshots persistem JSON, porém o cache não mantém histórico estruturado nem referências 15m/1h.
- Schema não declara unidade/multiplicador/settlement, impedindo aggregate seguro quando incompatível.
- `monitor.html` é template inline; a alteração visual deve ser localizada em `src/charts.py`.

## Decisions

- DEC-001: `None`/`null` permanece ausência; nunca converter Greek ausente em zero.
- DEC-002: Gamma Flip será rotulado estimado e interpolado somente dentro do range observado.
- DEC-003: material strikes será apenas filtro de apresentação; o backend conserva dados brutos filtrados.
- DEC-004: Aggregate/comparação multi-exchange foi superseded; não há agregação operacional entre fontes.
- DEC-005: manter um único gráfico principal e modos alternáveis.
- DEC-006: GEX/DEX/OI são calculados dentro do asset selecionado; não somar ativos diferentes.
- DEC-007: Vanna estimada usa Black-Scholes spot, pois o schema público não garante forward; Charm é `-dDelta/dT` por dia.
- DEC-008: AUTO usa exposição material não nula e padding de um strike vizinho, mantendo spot no viewport.
- DEC-009: Alpaca usa feed `indicative` por padrão; a defasagem de 15 minutos é metadado explícito e não é apresentada como dado em tempo real.
- DEC-010 [SUPERSEDED]: a fonte operacional de opções era exclusivamente Deribit; histórico legado de outras fontes não é reutilizado no snapshot corrente.
- DEC-011: `asset` é a dimensão selecionável; a fonte é resolvida automaticamente pelo registry e não há exchange selector.
- DEC-012: cada asset possui estado, spot, rows e histórico próprios; ausência de um modelo não marca a fonte como OFFLINE.
- BUG-001 corrigido: o cache carregava snapshots persistidos somente no histórico; agora hidrata o snapshot corrente e marca os dados como `STALE` até nova coleta.
- BUG-002 corrigido: metadados legados `None` quebravam a ordenação das assinaturas de compatibilidade e causavam HTTP 500 em `/api/snapshot`.
- BUG-005 corrigido: `expired=False` serializado como `False` gerava HTTP 400 na Deribit; a descoberta usa o default não expirado e `collect_metadata` usa booleano minúsculo.
- BUG-006 corrigido: a restauração Alpaca adicionou source routing por registry, cache/histórico isolados e seleção NASDAQ/SPX sem reintroduzir exchanges removidas.
- DEC-013: NASDAQ público é apresentado como ativo NASDAQ, mas usa QQQ como `ETF_PROXY` porque NDX não é aceito no endpoint Alpaca disponível.
- DEC-014: chave operacional de cache/histórico é `SOURCE:ASSET`; a seleção do ativo nunca compartilha snapshot entre Deribit e Alpaca.
- DEC-015: SPX tenta o endpoint de índice direto e, diante de indisponibilidade do plano, infere spot por paridade de opções; o fallback é rastreável.
- DEC-016: `assetLoading` é estado somente de UI; `selectedAsset` pode diferir de `loadedAsset` durante a transição e o payload antigo permanece visível sob overlay.
- DEC-017: troca manual usa request gate + `AbortController`; auto-refresh permanece silencioso e a espera frontend expira em 45s com estado ERROR/retry.
- DEC-018: o renderer atual do gráfico é SVG; a mudança de orientação foi implementada nesse renderer para preservar a arquitetura e evitar migração desnecessária para Plotly.
- DEC-019: `Agg Gamma (Smooth)` suaviza a exposição GEX agregada por strike com kernel triangular em bandwidth de 1,5 espaçamentos medianos; faltantes permanecem `null` e o eixo Y existente é reutilizado.
- DEC-020: VEX não foi encontrado no projeto; a funcionalidade fica explicitamente não aplicável até existir uma definição formal.
- DEC-021 [SUPERSEDED]: DEX não reutiliza a escala numérica primária para gamma; a decisão anterior de renderizar `Agg Gamma (Smooth)` em eixo secundário foi substituída pela remoção visual do overlay no DEX.
- DEC-022: Preferências de visibilidade são estado frontend compartilhado entre GEX/DEX e não geram novas requests.
- DEC-023: Zoom manual é mantido por chave de asset/modelo/filtros e resetado quando essa chave muda ou o usuário seleciona Reset.
- DEC-024: O payload DEX pode manter `gamma_smooth` para compatibilidade, mas o renderer DEX não desenha Agg Gamma nem eixo secundário.
- DEC-025: A legenda é a única interface de visibilidade das séries GEX/DEX; os controles DISPLAY foram removidos.
- DEC-026: Como o renderer ativo é SVG (DEC-018), o box zoom é uma seleção retangular nativa equivalente ao `dragmode=zoom` do Plotly.
- DEC-027: `VANNA_IS_VEX = NO` para a série VANNA legada; ela permanece preservada para compatibilidade.
- DEC-028: `VOL_POINT=0.01`; VEX é uma resposta local de primeira ordem a +1 vol point, sob convenção long-option modelada, sem inferir dealer positioning.
- DEC-029: OI normalizado já incorpora o multiplier; VEX USD aplica apenas o spot uma vez. Native Vanna sem unidade comprovada não entra no cálculo VEX.
- BUG-007: a provenance de Vanna nativa/estimada foi corrigida; a exigência de native Vanna para VEX foi superseded pela política estimada cross-source.
- BUG-008 corrigido: o diagnóstico SC-VEX-021 usava uma variável inexistente ao calcular concentração por expiry; o teste de sanidade agora cobre múltiplos vencimentos.
- BUG-009 corrigido: `ALPACA_MAX_CONTRACTS` tinha default 5000 e interrompia a paginação; o default agora é ilimitado (`0`) e limites positivos são somente configuração explícita.
- Estado de loading de frontend adicionado para carregamento inicial e troca manual de ativo, mantendo o dashboard anterior visível até o novo snapshot estar validado.
- `selectedAsset`, `loadedAsset` e `assetLoading` agora separam seleção, dados renderizados e transição; cards, gráfico, filtros e Data Quality são atualizados em conjunto.
- Request gate e `AbortController` protegem contra respostas obsoletas em trocas rápidas; auto-refresh continua silencioso.
- GEX/DEX Profile agora usam strikes no eixo X, exposição signed no eixo Y, barras verticais, ticks adaptativos e viewport AUTO/NEAR/ALL reutilizado.
- Overlays de preço foram adaptados para linhas verticais somente em GEX/DEX Profile; OI/Vanna/Charm e Expiry Breakdown mantêm o renderer anterior.
- `Agg Gamma (Smooth)` foi derivado do GEX já agregado por strike, suavizado com kernel triangular de 1,5 espaçamentos medianos e desenhado como linha no GEX Profile.
- A linha usa a mesma unidade do GEX (`USD / 1% move`), responde aos filtros/ativos e é refeita uma vez por payload sem duplicar no refresh.
- Refinamento visual: `Agg Gamma (Smooth)` mantém a série e usa stroke-width 1.35px, opacidade .88 e markers menores; o header separa GEX, ativo, separador e descrição com classes tipográficas próprias.
- VEX não existe no registry, nos modelos nem nos payloads atuais; nenhum modelo fictício foi criado.
- O payload DEX preserva `gamma_smooth` para compatibilidade, mas o renderer DEX exibe somente Call, Put e Zero e não cria `yaxis2`.
- A legenda do SVG alterna Call, Put, Zero e Agg Gamma no GEX; em DEX, Agg Gamma fica indisponível, sem novas requests.
- O box zoom usa seleção retangular direta no SVG (`data-drag-mode=zoom`); Reset e resize preservam/recuperam o viewport conforme a chave estrutural.
- VANNA auditada: Vanna estimada é `∂Delta/∂vol` em Black-Scholes spot, com volatilidade decimal; a exposição atual é Vanna × OI normalizado e agrega por strike após os filtros.
- A unidade final atual é `OI*DELTA_PER_VOL` (unidades do underlying por 1,00 de volatilidade), não USD e sem convenção de posição de dealer observável; a UI permanece `VANNA`.
- A provenance foi corrigida para distinguir `native`, `estimated` e `unavailable`; a unidade nativa por source ainda não é verificável no schema atual.
- `VOL_POINT` foi centralizado como `0.01`; `calculate_vex_1vol` retorna underlying delta-equivalent por vol point e `calculate_vex_usd_1vol` aplica `spot` uma única vez.
- Os campos derivados `vex_1vol` e `vex_usd_1vol` usam somente Vanna estimada validável; Vanna nativa ambígua permanece fora do VEX.
- Definição formal: `VEX_1VOL = estimated_vanna * 0.01 * normalized_position_units`; `VEX_USD_1VOL = VEX_1VOL * spot`. É aproximação local de primeira ordem sob convenção de posição long-option modelada.
- DEC-030: Deribit e Alpaca não documentam Vanna nativa nos campos oficiais de Greeks; Vanna nativa não é requisito do VEX.
- DEC-031: Vanna estimada pelo projeto é a fonte canônica do VEX para Deribit e Alpaca, garantindo fórmula, unidade e scaling comparáveis.
- DEC-032: A chave interna `vanna` é mantida por compatibilidade, mas a UI VEX usa exclusivamente `vex_usd_1vol`.

### Native Vanna provenance

- Deribit official option ticker Greeks document delta, gamma, rho, theta and vega; Vanna is not listed: https://docs.deribit.com/api-reference/market-data/public-ticker
- Alpaca official option Greeks document delta, gamma, rho, theta and vega; Vanna is not listed: https://alpaca.markets/sdks/python/api_reference/data/models.html
- Therefore any normalized `vanna` field remains raw/estimated provenance; it is never treated as native Vanna for VEX.

## In Progress

- Nenhum item P1 de VEX bloqueado.
- BUG-010 corrigido: a capability VEX agora é derivada de valores finitos `vex_usd_1vol`; `STALE`/`PARTIAL` não bloqueiam VEX e snapshots persistidos `STALE` entram em SWR para substituir legados pré-VEX.
- PRD-083/BL-083 concluídos: SPY, IWM, TLT, GLD, NVDA, IBIT, TSLA, AAPL, META, AMZN e MSFT foram adicionados ao registry Alpaca com underlying direto; NASDAQ/QQQ e SPX permanecem inalterados.
- PRD-085/BL-085 concluído: USDC foi removido do catálogo operacional e da reidratação/revalidação; arquivos legados permanecem no disco sem reaparecer no selector. BTC/ETH seguem preservados.

## Blocked

- Nenhum blocker ativo para VEX estimado. Vanna nativa permanece unsupported/reference-only.

## Known Issues

- Endpoints públicos podem retornar cobertura de Greeks diferente por asset e vencimento.
- Validação live não deve ser usada como teste automatizado.
- O endpoint direto de valores de índice SPX retornou HTTP 403 no plano Alpaca atual; o adapter usa paridade call-put como fallback explícito, sem fabricar spot.
- Alpaca usa feed `indicative` por padrão, com atraso esperado de 900s; o status só marca STALE após essa janela mais a tolerância do refresh.
- `ALPACA_MAX_CONTRACTS=0` não limita a coleta por padrão; um valor positivo é um teto operacional explícito e torna a coleta `PARTIAL`.
- A Alpaca retornou no smoke pós-correção 19.532 contratos SPX em 11 páginas e 8.184 contratos QQQ em 13 páginas; snapshots recebidos: 19.106/19.532 e 8.080/8.184, respectivamente.
- Cobertura VEX pós-correção: SPX 13.664/19.532 (69,96%) e NASDAQ/QQQ 5.253/8.184 (64,19%). A diferença restante é market data/snapshot ausente, não truncamento de contracts.
- Credenciais locais ficam em `.env.local` com modo `600`; o arquivo é ignorado e nunca deve ser commitado.
- BUG-003 corrigido: Alpaca Basic rejeita `NDX` diretamente; adapter passou a mapear `NDX -> QQQ` com rotulagem explícita de proxy. A coleta atual é limitada por configuração a 5000 contratos por ativo.
- BUG-004 corrigido: feed indicativo pode não fornecer Greeks/IV; adapter busca vencimentos futuros, usa spot QQQ, infere spot SPX por paridade call-put e estima IV/Greeks a partir do mark quando TTE é válido.
- O collector ainda consulta um ticker por instrumento, limitado a 8 threads; universos Deribit muito grandes podem demorar mais que 15s e aparecer como STALE temporariamente.
- Coletas live grandes podem exceder 45s; nesse caso o frontend encerra o loading com ERROR/retry enquanto o backend pode concluir a coleta em segundo plano.
- BL-084: a matriz live dos onze ativos Alpaca é reproduzível por `PYTHONPATH=src python scripts/validate_alpaca_assets.py`; sua execução depende de rede e credentials disponíveis.
- BL-084 live executado: os 11 ativos tiveram discovery válido e coleta PARTIAL; o relatório sanitizado registra contratos, completude e OI/GEX/DEX/VEX/CHARM. Nenhum valor foi inventado para batches de market data ausentes.
- BL-086 concluído: batches parciais agora preservam páginas recebidas e repetem somente símbolos faltantes até limite bounded; o live confirmou request completeness 100% e provider-missing residual, sem technical loss demonstrada. Coverage de modelos permaneceu inalterada.

## Next Action

Reexecutar `PYTHONPATH=src python scripts/validate_vex_live.py` em ambiente com DNS/rede para Deribit e Alpaca; não há alteração quantitativa pendente.

- PRD-089/BL-089 concluídos: GEX agora expõe Call/Put Wall L1/L2; L1 mantém os fields legados, L2 usa o próximo strike distinto, e os demais modelos permanecem sem Walls visuais adicionais.
- PRD-090/BL-090 concluídos: watermark SVG discreta usa somente o display name do asset, acompanha o snapshot renderizado e não altera quant, cache ou interações.

## Last Validation

### Performance audit

- Profiling concluído antes da otimização: em snapshot local de 38.468 rows, load JSON 0,230s, filtro 0,008s, `build_view` 0,002s e serialização 0,005s. A coleta live Deribit não foi concluída no ambiente de rede; as tentativas falharam por DNS/requisições individuais.
- Implementado snapshot compartilhado por `SOURCE:ASSET`, `snapshot_id`, analytics cache bounded, SWR e single-flight. O reload serve snapshot existente e inicia revalidação; o monitor usa auto-refresh fixo de 3600s.
- Pós-medição local: analytics miss 0,007156s, hit 0,000001s; os resultados quantitativos permanecem inalterados.
- A hidratação inicial do servidor deixou de desserializar todo o diretório de snapshots (9,6 GB/1.910 arquivos); startup passa a carregar somente o último por source+asset e histórico completo sob demanda. Smoke de import medido em 0,565s após a mudança.
- Hardening adicional: gzip reduziu o payload medido de 869.761 para 92.648 bytes (10,65%) em 7,866 ms; sequência local cold/warm/model/filter/legend/zoom realizou uma única coleta de mercado.
- Não houve mudança de SVG, transporte Deribit ou matemática; os cenários frontend detalhados permanecem NOT MEASURED fora de um browser instrumentado.
- Artefato: `data/validation/performance_profile.json`.

- Artefatos Alpaca: `data/validation/alpaca_collection_completeness.json` e `data/validation/alpaca_collection_before_after.json`.

Última validação: pytest 133 passed; ruff e mypy PASS; HTML/JS e server smoke PASS. Live Alpaca dos 11 novos ativos executado com discovery PASS e collection PARTIAL por asset.

- DEC-042: CHEX quantitativo usa Charm estimado canônico por calendar day, normalized position units, spot aplicado uma vez e unidade `USD_DELTA_PER_CALENDAR_DAY`; CHARM visual permanece inalterado e CHEX UI não foi implementado.
- DEC-043: A UI principal exibe GEX/OI/DEX/VEX/CHEX; o contrato legacy `model=charm` e `charm_exposure` permanecem preservados, enquanto `model=chex` consome `chex_usd_1day`.


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
