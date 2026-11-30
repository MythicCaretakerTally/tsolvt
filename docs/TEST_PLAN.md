# Test Plan

Testes normais usam fixtures locais e não acessam Internet.

| IDs | Tipo | Cenário |
|---|---|---|
| TST-001..005 | Unit/UI | Cards GEX, OI, DEX, Vanna e Charm |
| TST-006..008 | Unit | Unidade GEX, DEX e OI |
| TST-009..013 | Unit/UI | All, Material e Near Spot ±5/10/20% |
| TST-014..020 | Unit/UI | Spot, POCs, walls, empate e VAH/VAL |
| TST-021..024 | Unit | Gamma Flip: sinal, interpolação, ausência e zero |
| TST-025..029 | Unit | Histórico anterior/15m/1h, ausência e denominador zero |
| TST-030..035 | Unit/Integration | Unidades, Aggregate, Compare, offline/stale/incompatível | SUPERSEDED |
| TST-036..040 | Unit/UI | GOOD, PARTIAL, STALE, ERROR e Greeks ausentes |
| TST-041..044 | Unit/API | Exchange, expiry, strike e filtros combinados |
| TST-045..049 | Regression | API, monitor, CLI, normalização e cache existentes |

## Execução atual

- `tests/test_evolution.py`: TST-001..024, TST-025..035, TST-040.
- `tests/test_api_evolution.py`: TST-036..039, TST-041..044.
- Legacy multi-source tests were superseded by TST-090; Deribit-only coverage is in `tests/test_deribit_only.py`.
- `tests/test_server.py`: TST-045, monitor single-chart regression.
- Resultado final desta etapa: 31 passed.

## Próxima iteração

| IDs | Tipo | Cenário |
|---|---|---|
| TST-050..061 | Unit/UI | Viewport AUTO material, spot fora, zero/negativo, ALL/NEAR, ticks e zoom |
| TST-062..063 | Unit/UI | Collision de níveis coincidentes e próximos |
| TST-064..067 | Unit | Vanna call/put, native/estimated, inputs inválidos, exposure e coverage |
| TST-068..071 | Unit | Charm call/put, convenção temporal, expiry e agregação |
| TST-072..073 | UI/API | Cards estruturais permanentes e cards contextuais por modelo |
| TST-074 | Integration | Exchanges com Greek nativo, estimado e indisponível |
| TST-075..077 | Unit/UI | OI share, expiry concentration e títulos/subtítulos coerentes |

Resultado desta iteração: 37 passed; `ruff check .`, `mypy src` e validação sintática do JavaScript gerado passaram.

| TST-078 | Regression | Snapshot legado com unidades nulas não gera erro 500 |
| TST-079 | UI/Regression | Template mantém IDs, um gráfico, filtros, auto-refresh e JavaScript válido após polish visual |

Resultado da correção BUG-001: 39 passed; `ruff check .` e `mypy src` passaram.

| TST-080 | Unit | Normalização Alpaca preserva SPX/NDX, multiplicador, USD, feed e atraso | SUPERSEDED |
| TST-081 | Unit | Credenciais ausentes geram erro controlado sem chamada de rede |
| TST-082 | Unit | Contratos e snapshots Alpaca locais produzem linhas normalizadas para SPX/NDX | SUPERSEDED |
| TST-083 | Unit/API | Filtro `underlying=SPX`/`NDX`/`all` restringe corretamente o snapshot | SUPERSEDED |
| TST-084 | Unit | Paginação e erro de um ativo não eliminam dados do outro | SUPERSEDED |

Validação final Alpaca: 47 passed; `ruff check .` e `mypy src` passaram.
| TST-085 | Integration | Alpaca retorna SPX direto e Nasdaq via QQQ proxy claramente identificado | SUPERSEDED |
| TST-086 | Integration | SPX/NDX possuem spot, GEX, DEX, Vanna e Charm quando inputs suficientes existem | SUPERSEDED |
| TST-090 | Unit/Integration | O cache configura somente Deribit e filtra exchanges de snapshots legados |
| TST-087 | UI/Regression | Rail principal contém apenas os seis cards estruturais e Market Structure fica separado |
| TST-088 | UI/Unit contract | Formatação K/M/B/T, USD completo em tooltip, contexto de sinal, ratio e distância do spot |
| TST-089 | UI/Regression | Cards usam layout responsivo, tabular numerals, bordas sutis e sem sombras |

| IDs | Tipo | Cenário |
|---|---|---|
| TST-091 | Unit | Deribit descobre somente currencies com opções ativas e normaliza BTC/ETH |
| TST-092 | Unit | BTC é default; fallback e ativo inválido não deixam seleção inconsistente |
| TST-093 | Unit | Cache e histórico mantêm spot/rows separados por asset |
| TST-094 | Integration/API | `/api/assets` e `/api/snapshot?asset=...` propagam o ativo selecionado |
| TST-095 | Integration/API | Primeiro snapshot de asset sem cache coleta dados e retorna LIVE |
| TST-096 | Integration | Fixture Deribit produz pontos GEX/OI/DEX e cards não vazios |
| TST-097 | Unit | Greek ausente não elimina OI/DEX elegível nem converte ausência em zero |
| TST-098 | API/UI | Modelo vazio é distinto de Deribit ERROR/OFFLINE |
| TST-099 | UI/Regression | Asset selector, título dinâmico, gráfico e auto-refresh preservam seleção |
| TST-100 | Live smoke | Deribit real retorna catálogo, spot e instrumentos; não é requisito de CI |

Implementação local: `tests/test_asset_pipeline.py`; TST-091..099 passam com fixtures locais. TST-100 foi executado manualmente para o catálogo e coleta BTC.

| IDs | Tipo | Cenário |
|---|---|---|
| TST-101 | Unit | Registry roteia BTC/ETH para Deribit e NASDAQ/SPX para Alpaca |
| TST-102 | Unit | Fixture Alpaca normaliza SPX direto e NASDAQ como proxy QQQ, com source/feed/unidades |
| TST-103 | Unit | Descoberta retorna somente ativos Alpaca com contratos elegíveis |
| TST-104 | Unit | Credenciais configuradas inicializam o cliente sem exposição; ausência falha de forma controlada |
| TST-105 | Integration/API | NASDAQ fixture produz spot, opções, OI e payload de gráfico não vazio |
| TST-106 | Integration/API | SPX fixture produz spot, opções, OI e payload de gráfico não vazio |
| TST-107 | Integration | Troca BTC → NASDAQ → SPX → ETH mantém source, cache, cards e dados isolados |
| TST-108 | Integration | Falha QQQ/Alpaca não elimina o universo SPX restante |
| TST-109 | Regression | Snapshot/API aceita as duas fontes sem reintroduzir OKX, Binance ou Bybit |
| TST-110 | Live smoke | Alpaca retorna catálogo/opções para NASDAQ e SPX; não é requisito de CI |
| TST-111 | Unit/API | Auto-refresh renova o asset selecionado quando o snapshot vence, sem renovar em cada filtro |

Implementação: `tests/test_alpaca_restore.py`; TST-101..109 e TST-111 passam com fixtures locais. TST-110 foi executado manualmente com credenciais já configuradas; opções retornaram para NASDAQ/SPX. O endpoint direto de índice SPX retornou 403 no plano atual e o adapter usou fallback de paridade, sem fabricar preço.

| ID | Tipo | Cenário |
|---|---|---|
| TST-112 | UI/Contract | Carregamento inicial exibe overlay e mensagem de loading |
| TST-113 | UI/Contract | selectedAsset muda imediatamente e loadedAsset só muda após sucesso |
| TST-114 | UI/Contract | Cards, gráfico e filtros são comitados juntos sem relabelar dados antigos |
| TST-115 | UI/Contract | Controles dependentes ficam desabilitados durante loading e o asset selector permanece ativo |
| TST-116 | UI/Contract | Resposta válida remove loading e restaura status operacional |
| TST-117 | UI/Contract | Falha limpa loading, preserva dados anteriores e mostra erro/retry |
| TST-118 | UI/Contract | Abort de request obsoleta não é exibido como erro |
| TST-119 | Unit/JS | Request gate ignora resposta atrasada na sequência NASDAQ → SPX |
| TST-120 | UI/Contract | Auto-refresh usa caminho silencioso sem overlay completo |
| TST-121 | UI/Contract | Modelo vazio permanece distinto de loading |

Implementação: `tests/test_asset_loading.py`; TST-112..121 cobertos por contratos do template e teste determinístico do request gate.

| ID | Tipo | Cenário |
|---|---|---|
| TST-122 | UI/Contract | GEX e DEX Profile usam strike no X, exposição no Y e barras verticais |
| TST-123 | UI/Contract | Exposição signed preserva sinais e a linha zero é horizontal |
| TST-124 | UI/Contract | Spot, POCs, walls, Gamma Flip e VAH/VAL usam linhas verticais |
| TST-125 | UI/Contract | Ticks, largura de barras e tooltip usam escala numérica de strikes |
| TST-126 | Unit/JS | Somente GEX/DEX Profile usam o novo eixo; OI/Vanna/Charm e Expiry permanecem inalterados |
| TST-127 | Unit/Analytics | Orientação não altera totais, pontos agregados ou valores de GEX/DEX |
| TST-128 | Unit/UI | Viewport e tick strategy permanecem válidos para BTC, SPX e NASDAQ |

Implementação: `tests/test_strike_axis.py`; TST-122..128 passam com fixture local e contrato JS determinístico.

| ID | Tipo | Cenário |
|---|---|---|
| TST-129 | Unit | Agg Gamma Smooth determinístico para séries constante, crescente, decrescente, pico simples, picos separados, negativas e crossover |
| TST-130 | Unit | Smoothing trata 1/2 pontos, bordas, strikes irregulares e mantém missing como `null` |
| TST-131 | Unit/Analytics | GEX agregado por strike produz `gamma_smooth` sem alterar pontos, Net GEX, POC ou walls |
| TST-132 | Unit/UI | Filtros e assets BTC/SPX/NASDAQ preservam a série; ausência de GEX não vira zero |
| TST-133 | UI/Regression | GEX renderiza barras + linha/legenda/tooltip; refresh não duplica; VEX não é criado |

Implementação: `tests/test_gamma_smooth.py`; TST-129..133 cobertos por fixtures locais e contratos do template.

| ID | Tipo | Cenário |
|---|---|---|
| TST-134 | Unit/Analytics | DEX Profile reutiliza `gamma_smooth`, preserva Net DEX e declara `USD` versus `USD / 1% move` |
| TST-135 | UI/Contract | DEX usa eixo primário para barras e eixo secundário `yaxis2` para Agg Gamma |
| TST-136 | UI/Contract | Controles Call/Put aparecem e são aplicados somente em GEX/DEX Profile |
| TST-137 | UI/Contract | Zero e Agg Gamma alternam somente visibilidade, sem alterar analytics |
| TST-138 | UI/Regression | Preferências de traces persistem em auto-refresh, troca de asset e troca GEX/DEX |
| TST-139 | UI/Unit contract | Zoom In reduz range, Zoom Out amplia e Reset restaura AUTO/NEAR/ALL |
| TST-140 | UI/Regression | Refresh preserva zoom manual; asset/filtro/modelo estrutural recalcula viewport |
| TST-141 | Unit/Regression | Zoom e toggles não alteram Net GEX, Net DEX, POCs, walls ou cards |
| TST-142 | UI/Integration | BTC, SPX e NASDAQ renderizam GEX/DEX com Agg Gamma sem parâmetros hardcoded de asset |
| TST-143 | Regression | Barras DEX, cards e overlays permanecem idênticos após o novo trace |
| TST-144 | Regression | OI, Vanna, Charm, loading, source routing e auto-refresh permanecem inalterados |
| TST-145 | UI/Contract | Dados ausentes/desligados ocultam Agg Gamma e o eixo secundário; VEX continua ausente |

Implementação: `tests/test_dex_gamma_controls.py` e contratos do template; TST-134..145 cobertos por fixtures/contratos locais.

TST-135..137 e TST-139 são históricos superseded pela especificação PRD-052..055; as invariantes analíticas continuam cobertas pelos novos contratos.

| ID | Tipo | Cenário |
|---|---|---|
| TST-146 | UI/Contract | GEX/DEX Profile expõem box zoom por arraste retangular e `dragmode=zoom` equivalente no SVG |
| TST-147 | UI/Contract | Reset retorna ao viewport do Strike View atual sem alterar analytics |
| TST-148 | UI/Regression | Resize e auto-refresh preservam viewport manual até mudança estrutural |
| TST-149 | UI/Contract | Legenda GEX alterna Call, Put, Zero e Agg Gamma por clique/teclado |
| TST-150 | UI/Contract | Legenda DEX contém Call, Put e Zero, sem Agg Gamma |
| TST-151 | UI/Regression | DISPLAY, checkboxes de séries e botões Zoom In/Out não existem no HTML |
| TST-152 | UI/Unit | Toggle visual não gera request nem altera payload/analytics |
| TST-153 | UI/Contract | DEX não renderiza Agg Gamma nem eixo secundário gamma |
| TST-154 | Regression | GEX smooth, DEX bars, cards, níveis e outros modelos permanecem inalterados |
| TST-155 | Regression | VEX continua ausente e séries ocultas não contaminam o refresh |
| TST-156 | UI/Contract | Agg Gamma mantém a série, mas usa stroke-width 1.35px, opacidade .88 e marker reduzido |
| TST-157 | UI/Contract | Header possui classes separadas para GEX, ativo, separador e descrição |
| TST-158 | UI/Integration | BTC, SPX e NASDAQ atualizam somente o ativo dinâmico no título |
| TST-159 | Unit/Quant | Vanna analítica coincide com diferença finita de Delta em relação à volatilidade decimal |
| TST-160 | Unit/Quant | Vanna exposure usa OI normalizado, preserva missing como null e mantém unidade explícita |
| TST-161 | Unit/Contract | Vanna nativa é marcada como native e Vanna estimada como estimated |
| TST-162 | Integration/Quant | Fixtures Deribit e Alpaca preservam multiplier/OI e não rotulam a exposição atual como USD VEX |
| TST-163 | Unit/Quant | `VOL_POINT` é exatamente 0.01 e VEX underlying aplica o choque uma única vez |
| TST-164 | Unit/Quant | VEX USD aplica spot exatamente uma vez sobre VEX underlying |
| TST-165 | Unit/Regression | VEX usa Vanna estimada quando native Vanna está presente, mantendo native fora do cálculo VEX |
| TST-166 | Unit/Quant | OI normalizado já inclui multiplier e VEX não faz double counting |
| TST-167 | Unit/Quant | Inputs ausentes retornam VEX null/unavailable, nunca zero |
| TST-168 | Integration/Quant | Fixtures ETH Deribit e NASDAQ/QQQ Alpaca produzem unidades VEX comparáveis após normalização |

| TST-169 | Unit/Policy | Deribit e Alpaca não exigem native Vanna para VEX; provenance VEX é estimated |
| TST-170 | Unit/Analytics | View VEX usa `vex_usd_1vol`, unidade USD / 1 vol pt e não usa `vanna_exposure` |
| TST-171 | UI/Contract | Botão visual VEX preserva a chave interna `vanna` e não cria `vex` como modelo de API |

Implementação: `tests/test_vex_monitor.py`, `tests/test_dex_gamma_controls.py`, `tests/test_gamma_smooth.py`.

Implementação: `tests/test_dex_gamma_controls.py`; TST-146..155 cobertos por contratos locais do template e payload.

| TST-172 | Unit/Quant | SC-VEX-001..023 validam finitude, spot, vol point, multiplier, identidade, agregação, coverage e isolamento |
| TST-173 | Integration/Operational | `validate_vex_live.py` produz resultado segregado por BTC, ETH, SPX e NASDAQ sem expor credenciais |
| TST-174 | Regression/Operational | Falha de DNS, credenciais, rate limit ou plano é classificada como BLOCKED/PARTIAL, não como falha matemática |

Implementação: `tests/test_vex_validation.py` e `scripts/validate_vex_live.py`.

| TST-175 | Integration/Alpaca | Paginação processa mais de 5.000 contratos, deduplica símbolos e termina no token final |
| TST-176 | Unit/Alpaca | Token repetido não é tratado como coleta completa |
| TST-177 | Unit/Alpaca | Snapshot fallback processa todos os batches e registra batches falhos |
| TST-178 | Contract/Data Quality | Metadata reconcilia contratos descobertos, snapshots solicitados/recebidos e `collection_complete` |

Implementação: `tests/test_alpaca_completeness.py`.

| TST-179 | Performance/Profile | Artefato registra tempos antes/depois e identifica coleta de mercado como gargalo dominante quando a rede está disponível |
| TST-180 | Cache/Snapshot | Requests concorrentes compartilham um refresh e o snapshot possui `snapshot_id` por source+asset |
| TST-181 | Analytics Cache | Mesmo snapshot/filtros retornam analytics em cache sem executar `build_view` novamente |
| TST-182 | SWR | Snapshot antigo é servido imediatamente e revalidação ocorre em background |
| TST-183 | Concurrency | Single-flight evita coleta duplicada para o mesmo source+asset |
| TST-184 | UI/Refresh | Monitor usa constante de 3600s, remove seletor de intervalo e força revalidação no reload |
| TST-185 | API/Performance | Middleware gzip é configurado para payloads materialmente grandes sem alterar JSON |
| TST-186 | Integration/Performance | GEX/OI/DEX/VEX/CHARM e filtros reutilizam snapshot sem nova coleta de mercado |
| TST-187 | Performance/Profile | Perfil local registra cold/warm, cache hit, filtros e gzip com dados reais do ambiente |
### TST-188..192 — VEX availability

- TST-188: finite `vex_usd_1vol` enables VEX.
- TST-189: STALE/PARTIAL quality does not disable valid VEX.
- TST-190: legacy/all-null VEX remains unavailable without error.
- TST-191: VEX routes to `vex_usd_1vol` and keeps `USD / 1 vol pt`.
- TST-192: model button remains VEX-only and uses finite canonical eligibility.

### TST-193..196 — Alpaca direct assets

- TST-193: all eleven direct assets route to ALPACA with asset=underlying.
- TST-194: direct Alpaca spot and normalized rows preserve the selected underlying.
- TST-195: existing Deribit, SPX and NASDAQ/QQQ routing remains unchanged.
- TST-196: direct-asset discovery uses the existing lazy adapter path without startup prefetch.

| ID | Tipo | Cenário |
|---|---|---|
| TST-197 | Integration/Alpaca | Discovery dos onze ativos diretos usa underlying correto e só ativos com contratos entram no catálogo |
| TST-198 | Integration/Alpaca | Matriz live registra contratos, completude e coverage independente para OI/GEX/DEX/VEX/CHARM; pytest usa fixtures locais |
| TST-199 | Regression/Assets | USDC não é descoberto, não é reidratado do snapshot, não reaparece em `/api/assets` e não altera BTC/ETH |
| TST-200 | Unit/Alpaca | Respostas parciais repetem somente símbolos ausentes e recuperam 100% quando o provider responde no retry |
| TST-201 | Unit/Alpaca | Falha parcial após retries bounded classifica provider-missing sem technical loss silenciosa |
| TST-202 | Unit/Alpaca | Paginação >5000, deduplicação e token repetido preservam accounting de contratos |
| TST-203 | Unit/Alpaca | Contrato recebido com OI/Greeks ausentes permanece normalizável e não altera model coverage por descarte técnico |
| TST-204 | Integration/Alpaca | Request/response/normalization completeness coexistem com coverage OI/GEX/DEX/VEX/CHARM inalterada |
| TST-205 | Artifact/Operational | Relatório sanitizado registra funil, batches, retries, provider missing e matriz sem credentials/payload gigante |
| TST-206 | Unit/Quant | Raw Charm canônico é Delta por calendar day com TTE em anos e fração 1/365 |
| TST-207 | Unit/Quant | Charm position usa raw Charm × normalized position units sem reaplicar multiplier |
| TST-208 | Unit/Quant | CHEX USD usa Charm position × spot, exige spot positivo e preserva missing como null |
| TST-209 | Unit/Quant | Finite difference confirma passagem de um dia reduzindo TTE em 1/365 |
| TST-210 | Unit/Quant | CHEX é linear em posição e spot; não há ×100 adicional |
| TST-211 | Regression/Quant | `charm_exposure` existente permanece numericamente inalterado |
| TST-212 | Integration/Quant | Deribit e Alpaca convergem para `USD_DELTA_PER_CALENDAR_DAY` após normalização |
| TST-213 | UI/Regression | CHEX não era selecionável antes da migração visual | SUPERSEDED by TST-214..218 |
| TST-214 | UI/Contract | Seletor visual contém GEX, OI, DEX, VEX e CHEX sem sexto botão |
| TST-215 | API/Analytics | `model=chex` usa `chex_usd_1day` e unidade `USD / calendar day` |
| TST-216 | API/Regression | `model=charm` continua usando `charm_exposure` e unidade legada |
| TST-217 | Unit/UI | CHEX cards usam Net, Positive, Negative, POC e Coverage canônicos |
| TST-218 | Performance/Regression | Seleção CHEX usa snapshot/cache sem market fetch adicional |
| TST-219 | Unit/Quant | Call/Put Wall L1 preservam os campos existentes e L2 usa o próximo strike distinto após agregação por strike |
| TST-220 | Unit/Quant | Wall L2 retorna null para universo vazio ou com apenas um strike elegível |
| TST-221 | UI/Contract | GEX renderiza quatro overlays verticais com L1 mais forte, L2 discreto e pointer-events desabilitado; outros modelos não os desenham |
| TST-222 | Regression/API | Legacy call_wall/put_wall continuam válidos e Levels não gera market fetch adicional |
| TST-223 | UI/Regression | Watermark usa display name, acompanha o dataset renderizado, é decorativa e permanece fora da legenda/interações |


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
