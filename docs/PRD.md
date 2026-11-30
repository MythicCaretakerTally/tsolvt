# GEX BTC Monitor — PRD

## Escopo

Evoluir o monitor existente preservando o dark layout, um único gráfico principal, auto-refresh e CLI/API atuais. Dados ausentes permanecem `null`; exposição é uma convenção analítica, não posição observada de dealers.

| ID | Título | Prioridade | Critérios de aceitação | Status |
|---|---|---|---|---|
| PRD-001 | Cards adaptáveis ao modelo | P1 | Cards refletem GEX/OI/DEX/Vanna/Charm e filtros ativos | DONE |
| PRD-002 | Unidades e legenda | P1 | Unidade e semântica Call/Put ou Pos/Neg explícitas | DONE |
| PRD-003 | Autozoom e foco no spot | P1 | All, Material e Near Spot ±5/10/20% | DONE |
| PRD-004 | Overlays de níveis | P1 | Overlays configuráveis respeitam filtros | DONE |
| PRD-005 | Mudança temporal | P1 | Absolute/Change e referências anterior/15m/1h | DONE |
| PRD-006 | Gamma Flip | P2 | Mudança de sinal, interpolação e ausência documentadas | DONE |
| PRD-007 | Expiry Breakdown | P2 | Profile/Expiry Breakdown no gráfico principal | DONE |
| PRD-008 | Compare Exchanges | P2 | Aggregate/Compare sem somar unidades incompatíveis | SUPERSEDED |
| PRD-009 | Data Quality detalhada | P2 | Status, idade, cobertura, erros e Greeks por exchange | DONE |
| PRD-010 | Tooltip institucional | P2 | Campos disponíveis, contribuição e timestamp | DONE |
| PRD-011 | URL state | P3 | Filtros persistem na query string | TODO |
| PRD-012 | Presets | P3 | Presets principais disponíveis | TODO |
| PRD-013 | Exportação | P3 | Exporta universo filtrado em CSV/JSON | TODO |
| PRD-014 | Alertas | P3 | Arquitetura preparada para alertas de níveis | TODO |
| PRD-015 | Histórico | P2 | Snapshots persistidos e consultáveis | DONE |
| PRD-016 | Cumulative Exposure | P3 | Perfil acumulado com convenção explícita | TODO |
| PRD-017 | Greek Coverage | P2 | Cobertura por Greek sem transformar ausência em zero | DONE |
| PRD-018 | Adaptive Strike Scale | P0 | AUTO, NEAR SPOT e ALL com range material, ticks adaptativos e zoom preservado | DONE |
| PRD-019 | Persistent Market Structure Cards | P1 | Spot, GEX/OI estruturais e walls permanecem visíveis em todos os modelos | DONE |
| PRD-020 | Vanna Model | P1 | Vanna native/estimated, exposure, unidade e coverage | DONE |
| PRD-021 | Charm Model | P1 | Charm native/estimated, exposição, convenção temporal e coverage | DONE |
| PRD-022 | Secondary Analytics | P2 | OI por exchange e exposição por expiry em modo compacto | DONE |
| PRD-023 | Overlay Collision Handling | P1 | Níveis coincidentes ou próximos agrupados sem labels ilegíveis | DONE |
| PRD-024 | Institutional Visual Polish | P2 | Hierarquia compacta, filtros agrupados, gráfico dominante e status bar sem alterar funções | DONE |
| PRD-025 | Alpaca Basic US Index Options | P1 | Integrar contratos/snapshots Alpaca para SPX e NDX sem contaminar os adapters cripto | SUPERSEDED |
| PRD-026 | Underlying Asset Filter | P1 | Selecionar BTC, SPX, NDX ou todos os ativos no mesmo monitor | SUPERSEDED |
| PRD-027 | Card Visual Hierarchy | P1 | Rail principal compacta, Market Structure secundário, números compactos e contexto semântico | DONE |
| PRD-028 | Deribit-only Data Architecture | P0 | Deribit é a única fonte de opções; collectors, cache e dashboard não agregam exchanges | SUPERSEDED |
| PRD-029 | Deribit Asset Discovery and Selection | P0 | Ativos de opções são descobertos na Deribit, BTC é o default quando disponível e a seleção é propagada sem reload | DONE |
| PRD-030 | Asset-aware Pipeline and Independent Model Eligibility | P0 | Cache, histórico, analytics e API isolam ativos; OI/DEX/GEX/Vanna/Charm aplicam elegibilidade independente | DONE |
| PRD-031 | Live, Stale and Empty-state Recovery | P1 | Deribit operacional fica LIVE/STALE corretamente, modelo sem dados não simula OFFLINE e o gráfico informa a causa | DONE |
| PRD-032 | Alpaca Source Restoration | P1 | Cliente, autenticação e adapter Alpaca restaurados para os ativos US sem expor credenciais | DONE |
| PRD-033 | Cross-source Asset Registry | P1 | BTC/ETH continuam em Deribit; NASDAQ/SPX são descobertos e roteados para Alpaca | DONE |
| PRD-034 | Cross-source Cache and History Isolation | P1 | Cache, snapshots e referências são isolados por source + asset | DONE |
| PRD-035 | Alpaca Data Quality and Fallbacks | P1 | Feed, atraso, cobertura de Greeks e fallback de spot são explícitos | DONE |
| PRD-036 | Source Failure Isolation | P1 | Falha Alpaca não derruba Deribit e falha Deribit não derruba Alpaca | DONE |
| PRD-037 | Alpaca Credential Safety | P0 | Credenciais vêm do ambiente/.env.local ignorado e nunca aparecem em logs, repr ou fixtures | DONE |
| PRD-038 | Asset Transition Loading State | P1 | Troca e carregamento inicial mostram estado de loading sem limpar o dashboard anterior | DONE |
| PRD-039 | Atomic Asset Rendering | P1 | selectedAsset e loadedAsset permanecem distintos até cards, gráfico, filtros e qualidade estarem prontos | DONE |
| PRD-040 | Asset Request Race Protection | P1 | Requests obsoletas são ignoradas/abortadas e auto-refresh continua silencioso | DONE |
| PRD-041 | GEX Horizontal Strike Axis | P1 | GEX Profile usa strike numérico no eixo X e exposição signed no eixo Y | DONE |
| PRD-042 | DEX Horizontal Strike Axis | P1 | DEX Profile usa strike numérico no eixo X e exposição signed no eixo Y | DONE |
| PRD-043 | Strike-axis Overlay Adaptation | P1 | Overlays de preço ficam verticais em GEX/DEX Profile e a linha zero fica horizontal | DONE |
| PRD-044 | Agg Gamma Smooth Series | P1 | Série agregada e suavizada por strike, determinística, filtrada e sem converter gamma ausente em zero | DONE |
| PRD-045 | GEX Smooth Overlay | P1 | GEX Profile mantém as barras e exibe `Agg Gamma (Smooth)` com unidade compatível, tooltip e legenda | DONE |
| PRD-046 | VEX Smooth Overlay | P1 | Auditar VEX e adicionar overlay somente se o modelo existir | NOT APPLICABLE |
| PRD-047 | Smooth Series Regression Protection | P1 | Smoothing não altera GEX, níveis, filtros, assets ou ciclos de refresh | DONE |
| PRD-048 | DEX Agg Gamma Overlay | P1 | DEX Profile exibe `Agg Gamma (Smooth)` do mesmo universo em eixo secundário com unidade explícita | SUPERSEDED |
| PRD-049 | Trace Visibility Controls | P1 | Controles frontend alternam Call, Put, Zero e Agg Gamma sem alterar dados ou analytics | SUPERSEDED |
| PRD-050 | Chart Zoom Controls | P1 | Zoom In, Zoom Out e Reset alteram somente o viewport de strikes | SUPERSEDED |
| PRD-051 | Viewport Persistence | P1 | Preferências de traces e zoom manual sobrevivem a refresh; Reset respeita o Strike View | DONE |
| PRD-052 | Box Zoom Interaction | P1 | GEX/DEX Profile permitem selecionar diretamente uma região retangular do gráfico e restaurar o viewport | DONE |
| PRD-053 | Legend Trace Toggle | P1 | A legenda alterna Call, Put, Zero e, no GEX, Agg Gamma sem novas requests ou alteração analítica | DONE |
| PRD-054 | Remove Duplicate Display Controls | P1 | A seção DISPLAY e os botões Zoom In/Out deixam de existir; a interface mantém somente interações nativas/compactas | DONE |
| PRD-055 | Remove Agg Gamma from DEX | P1 | DEX Profile exibe apenas Call, Put e Zero, sem Agg Gamma visual ou eixo secundário gamma | DONE |
| PRD-056 | Agg Gamma Visual Refinement | P2 | A linha GEX `Agg Gamma (Smooth)` usa espessura, opacidade e markers mais discretos sem alterar a série | DONE |
| PRD-057 | Header Typography Hierarchy | P2 | Header separa visualmente GEX, ativo dinâmico, separador e descrição do monitor | DONE |
| PRD-058 | Vanna Mathematical Audit | P1 | Mapear fórmula, inputs, provenance, scaling, unidades e agregação do modelo VANNA antes de qualquer conversão semântica | DONE |
| PRD-059 | VEX Definition Validation | P1 | Aprovar VANNA como VEX somente com definição formal de exposição, sinal e compatibilidade cross-source verificáveis | BLOCKED |
| PRD-060 | VEX Unit Validation | P1 | Validar unidade de volatilidade, OI, multiplier e unidade final antes de exibir VEX | BLOCKED |
| PRD-061 | VEX Cross-Source Validation | P1 | Validar Vanna estimada e unidades entre Deribit e Alpaca com fixtures locais | DONE |
| PRD-062 | VEX 1-Vol Definition | P1 | Formalizar `VOL_POINT=0.01` e derivar VEX underlying como Vanna estimada × 0.01 × OI normalizado | DONE |
| PRD-063 | VEX USD Definition | P1 | Derivar VEX USD por 1 vol point como VEX underlying × spot, sem duplicar multiplier ou spot | DONE |
| PRD-064 | VEX Implementation Gate | P1 | Liberar VEX estimado quando a unidade canônica cross-source for comprovada; native Vanna não é requisito | DONE |

## Convenções quantitativas

| PRD-074 | Performance Profiling | P1 | Medir coleta, analytics e serialização por asset antes de otimizar | DONE |
| PRD-075 | Shared Market Snapshot | P1 | Reutilizar um snapshot imutável por source+asset entre requests e modelos | DONE |
| PRD-076 | Analytics Cache | P1 | Reutilizar views calculadas por snapshot e filtros sem nova coleta de mercado | DONE |
| PRD-077 | Stale-While-Revalidate | P1 | Servir snapshot disponível imediatamente e revalidar stale/reload em background | DONE |
| PRD-078 | Single-Flight Refresh | P1 | Coalescer refreshes concorrentes por source+asset | DONE |
| PRD-079 | One-hour Monitor Refresh | P1 | Centralizar auto-refresh do monitor em 3600 segundos | DONE |
| PRD-080 | Response Compression | P1 | Comprimir respostas HTTP materialmente grandes sem alterar o contrato JSON | DONE |
| PRD-081 | Warm Interaction Hardening | P1 | Garantir zero market fetch em model/filter/legend/zoom com snapshot pronto | DONE |

- GEX: `gamma * OI_normalizado * spot² * 1%`, com sinal configurável e unidade USD por 1%.
- DEX: `delta * OI_normalizado * spot`, unidade USD.
- OI: unidade normalizada declarada por instrumento/exchange; não agregar quando incompatível.
- Gamma Flip: nível estimado por interpolação entre strikes adjacentes com mudança de sinal.
- Vanna estimada: `∂Delta/∂vol` em Black-Scholes spot quando os inputs necessários existem; exposição = Greek unitário × OI normalizado.
- Charm estimado: `-∂Delta/∂T`, isto é, decay enquanto o tempo passa, convertido para delta por dia; exposição = Charm × OI normalizado.
- Vanna/Charm estimados não são misturados silenciosamente com valores nativos; cada instrumento registra `native`, `estimated` ou `unavailable`.
- `Agg Gamma (Smooth)` usa o GEX já calculado e agregado por strike (`gamma * OI_normalizado * multiplicador * escala`), mantendo a unidade `USD / 1% move`; não é gamma unitário.
- VEX não existe na arquitetura atual; nenhum alias ou modelo fictício foi criado.
- PRD-048 foi superseded: o payload DEX ainda pode carregar `gamma_smooth` para compatibilidade analítica, mas o DEX Profile não renderiza essa série nem um eixo secundário.
- Call, Put, Zero e Agg Gamma são preferências exclusivamente visuais do frontend; não alteram payload, cards, níveis ou analytics.
- Zoom manual é distinto de Strike View: usa o range corrente como base, respeita os strikes recebidos e é limpo somente por Reset ou mudança estrutural de asset/filtro/modelo.
- O renderer ativo é SVG (DEC-018); `dragmode=zoom` é exposto como contrato equivalente e o box zoom é implementado por seleção retangular nativa do SVG.
- A legenda é a única interface de visibilidade das séries no GEX/DEX Profile; `Zero` é renderizado como linha visual controlada pelo mesmo estado frontend.
- Escala AUTO usa strikes cujo agregado excede `material_threshold` do pico absoluto, inclui spot e aplica padding por strikes vizinhos.
- Alpaca usa credenciais somente por ambiente (`ALPACA_API_KEY`/`ALPACA_SECRET_KEY`), feed `indicative` por padrão e marca a defasagem/qualidade no schema.
- SPX é tratado como índice quando disponível; o adapter preserva `underlying_type=INDEX`, `settlement_currency=USD`, multiplicador do contrato e campos ausentes como `null`.
- A Alpaca Basic rejeita contratos `NDX`; o monitor usa QQQ como proxy Nasdaq somente quando selecionado, marcando `underlying_type=ETF_PROXY` e `source_underlying=QQQ`.
- Quando Greeks/IV nativos estão ausentes, o monitor estima IV por Black-Scholes a partir do mark, spot, strike e TTE; a janela e o limite de contratos futuros são configuráveis por `ALPACA_MAX_EXPIRY_DAYS` e `ALPACA_MAX_CONTRACTS`.

| PRD-068 | VEX Live Validation Gate | P1 | Executar validação live segregada por source/asset sem alterar fórmula ou UI | PARTIAL: rede externa indisponível |
| PRD-069 | VEX Production Sanity Checks | P1 | Manter checks SC-VEX-001..023 para finitude, unidades, scaling, agregação e isolamento | DONE |
| PRD-070 | VEX Runtime Cross-Source Validation | P1 | Validar Deribit e Alpaca ao vivo com relatório sanitizado e status operacional explícito | BLOCKED: rede externa indisponível |
| PRD-071 | Alpaca Contract Pagination | P1 | Percorrer todo o universo retornado pelo endpoint de contratos, sem teto implícito de 5.000 | DONE |
| PRD-072 | Alpaca Snapshot Batching | P1 | Recuperar símbolos ausentes por batches controlados e reconciliar recebidos/faltantes | DONE |
| PRD-073 | Alpaca Collection Completeness | P1 | Expor metadata de páginas, batches, deduplicação e completude sem alterar analytics | DONE |
## PRD-065 — VEX estimado canônico cross-source

- Prioridade: P1
- Descrição: usar Vanna estimada pelo projeto como fonte única de VEX em Deribit e Alpaca.
- Critérios: fórmula Black-Scholes spot validada; `VOL_POINT=0.01`; unidade canônica `USD / 1 vol pt`; sem double-count de multiplier ou spot.
- Status: DONE

## PRD-066 — Política de Vanna nativa

- Prioridade: P1
- Descrição: não exigir Vanna nativa quando ela não é campo oficialmente documentado pelas fontes.
- Critérios: provenance explícita e native unsupported/reference-only para VEX.
- Status: DONE

## PRD-067 — Exposição VEX no monitor

- Prioridade: P1
- Descrição: disponibilizar visualmente VEX mantendo `vanna` como chave interna compatível.
- Critérios: gráfico/cards usam `vex_usd_1vol`, botão visual VEX e cobertura própria.
- Status: DONE
### PRD-082 — VEX model availability

VEX availability is determined by finite `vex_usd_1vol` values in the current payload. Freshness, partial coverage and legacy snapshot metadata must not override a valid VEX series; legacy snapshots without the field remain unavailable until revalidation.

### PRD-083 — Alpaca direct option assets

Extend the existing Alpaca asset registry with SPY, IWM, TLT, GLD, NVDA, IBIT, TSLA, AAPL, META, AMZN and MSFT using direct underlying symbols and the existing lazy collection pipeline.

### PRD-084 — Alpaca live availability matrix

Validate the eleven direct Alpaca assets through the existing discovery/collection path and record sanitized OI, GEX, DEX, VEX and CHARM coverage without changing quantitative formulas or selector behavior.

### PRD-085 — Remove retired USDC asset

USDC is no longer operational. It must not be discovered, rehydrated, revalidated or exposed by `/api/assets`; legacy files remain untouched on disk and do not reappear in the selector.

### PRD-086 — Alpaca collection completeness accounting

Separate discovery, request, response and normalization completeness from model coverage; reconcile partial responses with bounded retries of missing symbols and classify provider-unavailable contracts without changing quantitative outputs.

### PRD-087 — Canonical CHEX quantitative layer

Formalize additive `raw_charm_1day`, `charm_position_1day` and `chex_usd_1day` fields using estimated Charm, normalized position units, one multiplier application and spot monetization, while preserving existing CHARM semantics.

### PRD-088 — CHEX visual migration

Replace only the primary visual CHARM model with CHEX, routing the new view to `chex_usd_1day` and preserving the legacy `model=charm` contract.

### PRD-089 — GEX secondary wall levels

Expose Call Wall L1/L2 and Put Wall L1/L2 on the GEX chart only. L1 remains the existing canonical wall; L2 is the next distinct strike under the same per-type GEX ranking. Legacy fields and all other models remain unchanged.

### PRD-090 — Asset ticker watermark

Render one decorative, centered SVG watermark using only the selected asset display name, at approximately 3% opacity, without affecting data, interaction, layout or model semantics.


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
