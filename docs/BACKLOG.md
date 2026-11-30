# Backlog

| ID | PRD | Prioridade | Tarefa | Status | Dependências |
|---|---|---:|---|---|---|
| BL-001 | PRD-001 | P1 | Criar métricas por modelo e cards dinâmicos | DONE | analytics |
| BL-002 | PRD-002 | P1 | Adicionar unidades, legenda e linha zero | DONE | schema |
| BL-003 | PRD-003 | P1 | Material strikes e foco near spot | DONE | filtros |
| BL-004 | PRD-004 | P1 | Overlays e configuração de níveis | DONE | levels |
| BL-005 | PRD-005 | P1 | Persistência temporal e modo Change | DONE | snapshots |
| BL-006 | PRD-006 | P2 | Gamma Flip estimado | DONE | GEX |
| BL-007 | PRD-007 | P2 | Breakdown por expiry | DONE | agregação |
| BL-008 | PRD-008 | P2 | Aggregate/Compare e compatibilidade | SUPERSEDED | normalização |
| BL-009 | PRD-009 | P2 | Data Quality por exchange | DONE | cache |
| BL-010 | PRD-010 | P2 | Tooltip institucional | DONE | frontend |
| BL-011 | PRD-015 | P2 | Histórico local indexado | DONE | BL-005 |
| BL-012 | PRD-017 | P2 | Cobertura de Greeks | DONE | schema |
| BL-013 | PRD-011..014,016 | P3 | URL, presets, export, alertas e cumulative | TODO | P1/P2 |
| BL-014 | PRD-018 | P0 | Implementar viewport material, modos AUTO/NEAR/ALL e densidade adaptativa | DONE | analytics/frontend |
| BL-015 | PRD-019 | P1 | Separar cards estruturais permanentes dos cards do modelo | DONE | analytics/frontend |
| BL-016 | PRD-020 | P1 | Implementar Vanna Black-Scholes, source mode, exposure e coverage | DONE | normalização |
| BL-017 | PRD-021 | P1 | Implementar Charm com convenção por dia, exposure e coverage | DONE | BL-016 |
| BL-018 | PRD-022 | P2 | Adicionar OI share e concentração por expiry | DONE | BL-014 |
| BL-019 | PRD-023 | P1 | Agrupar e deslocar labels de níveis próximos | DONE | BL-014 |
| BL-020 | BUG-002 | P0 | Aceitar metadados legados nulos na verificação de compatibilidade | DONE | snapshots |
| BL-021 | PRD-024 | P2 | Aplicar polish visual institucional somente no template | DONE | frontend |
| BL-022 | PRD-025 | P1 | Implementar cliente/adaptador Alpaca Basic para contratos, snapshots e índice spot | SUPERSEDED | credenciais/config |
| BL-023 | PRD-026 | P1 | Adicionar filtro de ativo e propagar underlying pela API e frontend | SUPERSEDED | BL-022 |
| BL-024 | PRD-025 | P1 | Cobrir Alpaca com fixtures offline, feed indicativo e falha isolada | SUPERSEDED | BL-022 |
| BL-025 | BUG-003 | P0 | Mapear NDX indisponível para proxy QQQ claramente identificado | SUPERSEDED | BL-022 |
| BL-026 | BUG-004 | P0 | Buscar vencimentos futuros, estimar Greeks por mark/IV e inferir spot SPX por paridade | SUPERSEDED | BL-022 |
| BL-027 | PRD-027 | P1 | Reorganizar cards, compactar números, adicionar contexto e responsividade sem alterar funções | DONE | frontend |
| BL-028 | PRD-028 | P0 | Remover collectors externos, simplificar cache/API/Data Quality e fixar Deribit como fonte única | SUPERSEDED | frontend/backend |
| BL-029 | PRD-029 | P0 | Descobrir currencies com opções ativas, expor `/api/assets` e restaurar o seletor de ativo | DONE | Deribit adapter/frontend |
| BL-030 | PRD-030 | P0 | Propagar `asset` por cache, histórico, filtros, cards, níveis e analytics com elegibilidade independente | DONE | BL-029 |
| BL-031 | PRD-031 | P1 | Corrigir contratos do template, estados LIVE/STALE/ERROR e primeira coleta de ativo novo | DONE | BL-030 |
| BL-032 | PRD-032 | P1 | Restaurar cliente e adapter Alpaca para contratos, snapshots e spot | DONE | credenciais/config |
| BL-033 | PRD-033 | P1 | Registrar ativos US, resolver source e propagar NASDAQ/SPX pelo monitor | DONE | BL-032 |
| BL-034 | PRD-034 | P1 | Isolar cache, snapshots e histórico por source + asset | DONE | BL-033 |
| BL-035 | PRD-035 | P1 | Preservar feed indicative, atraso, coverage e fallback de spot Alpaca | DONE | BL-032 |
| BL-036 | PRD-036 | P1 | Isolar erros de uma fonte/underlying e manter o outro mercado disponível | DONE | BL-033 |
| BL-037 | PRD-037 | P0 | Validar configuração e não exposição de credenciais Alpaca | DONE | BL-032 |
| BL-038 | PRD-038 | P1 | Adicionar loading visual para carregamento inicial e troca manual de ativo | DONE | BL-033 |
| BL-039 | PRD-039 | P1 | Renderizar payload do ativo de forma atômica e proteger filtros dependentes | DONE | BL-038 |
| BL-040 | PRD-040 | P1 | Adicionar request gate e AbortController para respostas obsoletas | DONE | BL-038 |
| BL-041 | PRD-041 | P1 | Renderizar GEX Profile com strike no eixo X e barras verticais signed | DONE | BL-014 |
| BL-042 | PRD-042 | P1 | Renderizar DEX Profile com strike no eixo X sem alterar exposição | DONE | BL-041 |
| BL-043 | PRD-043 | P1 | Adaptar overlays, zero line, ticks, largura de barras e tooltip ao novo eixo | DONE | BL-041, BL-042 |
| BL-044 | PRD-044 | P1 | Agregar GEX compatível por strike e aplicar smoothing determinístico | DONE | analytics |
| BL-045 | PRD-045 | P1 | Adicionar linha, legenda e tooltip `Agg Gamma (Smooth)` ao GEX Profile | DONE | BL-044, frontend |
| BL-046 | PRD-046 | P1 | Auditar VEX e manter o modelo ausente sem criar alias fictício | DONE | VEX inexistente |
| BL-047 | PRD-047 | P1 | Proteger analytics, filtros, assets e refresh contra regressão do overlay | DONE | BL-044, BL-045 |
| BL-048 | PRD-048 | P1 | Reutilizar Agg Gamma no DEX Profile com eixo secundário e unidade própria | SUPERSEDED | BL-044, frontend |
| BL-049 | PRD-049 | P1 | Adicionar toggles Call, Put, Zero e Agg Gamma sem novas requests | SUPERSEDED | frontend |
| BL-050 | PRD-050 | P1 | Adicionar Zoom In, Zoom Out e Reset para o eixo de strikes | SUPERSEDED | PRD-041, PRD-042 |
| BL-051 | PRD-051 | P1 | Persistir preferências visuais e viewport durante refresh e troca de ativo | DONE | BL-049, BL-050 |
| BL-052 | PRD-052 | P1 | Implementar box zoom retangular no SVG e Reset de viewport | DONE | BL-041, BL-042 |
| BL-053 | PRD-053 | P1 | Tornar a legenda a fonte única de toggle para as séries | DONE | BL-052 |
| BL-054 | PRD-054 | P1 | Remover DISPLAY e os controles Zoom In/Out da UI e handlers | DONE | BL-053 |
| BL-055 | PRD-055 | P1 | Remover Agg Gamma visual e yaxis2 do DEX mantendo o payload | DONE | BL-044, BL-052 |
| BL-056 | PRD-056 | P2 | Refinar espessura, opacidade e markers da linha Agg Gamma no GEX | DONE | BL-045 |
| BL-057 | PRD-057 | P2 | Separar semanticamente a tipografia do título, ativo e descrição do header | DONE | frontend |
| BL-058 | PRD-058 | P1 | Auditar VANNA atual, fórmula Black-Scholes, inputs, scaling, unidades e agregação | DONE | src/greeks.py, src/normalization.py, src/analytics.py |
| BL-059 | PRD-059 | P1 | Registrar decisão formal VANNA_IS_VEX e não renomear a UI enquanto a definição permanecer bloqueada | DONE | BL-058 |
| BL-060 | PRD-060 | P1 | Definir unidade alvo, scaling de vol e convenção de posição para futura conversão VEX | BLOCKED | decisão quantitativa |
| BL-061 | PRD-061 | P1 | Validar unidades nativas por source e ampliar fixtures cross-source de Vanna | PARTIAL | Deribit/Alpaca metadata |
| BL-062 | PRD-062 | P1 | Implementar helpers determinísticos para VEX underlying por 1 vol point | DONE | BL-061 |
| BL-063 | PRD-063 | P1 | Implementar helper VEX USD por 1 vol point e campos derivados sem alterar o modelo VANNA | DONE | BL-062 |
| BL-064 | PRD-064 | P1 | Remover dependência de Vanna nativa e disponibilizar VEX estimado cross-source | DONE | BL-061..063 |

| BL-065 | PRD-065 | P1 | Formalizar Vanna estimada como fonte canônica cross-source do VEX | DONE | BL-064 |
| BL-066 | PRD-066 | P1 | Registrar auditoria oficial de Greeks e política native Vanna unsupported | DONE | BL-064 |
| BL-067 | PRD-067 | P1 | Expor VEX USD por 1 vol point no monitor usando a série derivada correta | DONE | BL-065 |
| BL-068 | PRD-068 | P1 | Executar gate live VEX por ativo e source sem modificar a matemática aprovada | PARTIAL | rede externa indisponível |
| BL-069 | PRD-069 | P1 | Adicionar sanity checks permanentes SC-VEX-001..023 e relatório determinístico | DONE | BL-064 |
| BL-070 | PRD-070 | P1 | Validar runtime cross-source e gerar relatório live sanitizado | BLOCKED | DNS/rede externa |
| BL-071 | PRD-071 | P1 | Remover teto implícito de 5000 e completar paginação de contratos Alpaca | DONE | API page_token |
| BL-072 | PRD-072 | P1 | Completar snapshots Alpaca por batches e preservar dados parciais explicitamente | DONE | market snapshots |
| BL-073 | PRD-073 | P1 | Propagar metadata de completude ao status/Data Quality sem alterar UI estrutural | DONE | BL-071..072 |
| BL-074 | PRD-074 | P1 | Profiling BTC/ETH do caminho de coleta, analytics e serialização | DONE | validação operacional |
| BL-075 | PRD-075 | P1 | Compartilhar snapshot por source+asset com snapshot_id estável | DONE | BL-074 |
| BL-076 | PRD-076 | P1 | Adicionar cache bounded de analytics por snapshot e filtros | DONE | BL-075 |
| BL-077 | PRD-077 | P1 | Aplicar SWR na página/requisições sem limpar snapshot anterior | DONE | BL-075 |
| BL-078 | PRD-078 | P1 | Adicionar single-flight para refresh concorrente | DONE | BL-075 |
| BL-079 | PRD-079 | P1 | Fixar refresh automático do monitor em 60 minutos | DONE | BL-077 |
| BL-080 | PRD-080 | P1 | Habilitar gzip somente para respostas HTTP acima do tamanho mínimo | DONE | BL-074 |
| BL-081 | PRD-081 | P1 | Testar interações quentes sem nova coleta de mercado | DONE | BL-075..078 |
| BL-082 | PRD-082 | P1 | Corrigir disponibilidade VEX por capability do payload e revalidar snapshots persistidos STALE | DONE | BL-064, BL-077 |
| BL-083 | PRD-083 | P1 | Adicionar ativos Alpaca diretos ao registry e reutilizar discovery, cache e analytics existentes | DONE | PRD-032..037 |
| BL-084 | PRD-084 | P1 | Validar live os 11 ativos Alpaca e gerar matriz sanitizada de coverage por modelo | PARTIAL | coleta live executada; batches de market data ausentes |
| BL-085 | PRD-085 | P1 | Remover USDC do catálogo operacional sem apagar snapshots legados | DONE | cache/discovery |
| BL-086 | PRD-086 | P1 | Auditar o funil Alpaca, repetir apenas símbolos ausentes e gerar accounting de completude | DONE | BL-071..073 |
| BL-087 | PRD-087 | P1 | Formalizar CHEX USD por 1 dia-calendário como camada quantitativa aditiva sem alterar CHARM | DONE | BL-058, BL-064 |
| BL-088 | PRD-088 | P1 | Migrar somente a representação visual CHARM para CHEX com routing e cards canônicos | DONE | BL-087 |
| BL-089 | PRD-089 | P1 | Adicionar Call/Put Wall L1/L2 como overlays GEX com ranking existente e compatibilidade legada | DONE | BL-088 |
| BL-090 | PRD-090 | P2 | Adicionar watermark discreta do ticker no plot sem alterar dados ou interações | DONE | BL-089 |


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
