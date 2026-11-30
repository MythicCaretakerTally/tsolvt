# Traceability

| Requirement | Backlog | Tests | Implementation | Status |
|---|---|---|---|---|
| PRD-001 | BL-001 | TST-001..005 | `src/analytics.py`, `src/monitor_template.py` | DONE |
| PRD-002 | BL-002 | TST-006..008 | `src/normalization.py`, `src/monitor_template.py` | DONE |
| PRD-003 | BL-003 | TST-009..013 | `src/analytics.py`, `src/monitor_template.py` | DONE |
| PRD-004 | BL-004 | TST-014..020 | `src/analytics.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| PRD-005 | BL-005 | TST-025..029 | `src/cache.py`, `src/analytics.py`, `src/server.py` | DONE |
| PRD-006 | BL-006 | TST-021..024 | `src/analytics.py` | DONE |
| PRD-007 | BL-007 | TST-044 | `src/analytics.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| PRD-008 | BL-008 | TST-030..035 | `src/normalization.py`, `src/analytics.py`, `src/server.py` | SUPERSEDED |
| PRD-009 | BL-009 | TST-036..040 | `src/cache.py`, `src/server.py` | DONE |
| PRD-010 | BL-010 | TST-045 | `src/monitor_template.py` | DONE |
| PRD-015 | BL-011 | TST-025..029 | `src/cache.py` | DONE |
| PRD-017 | BL-012 | TST-040 | `src/analytics.py`, `src/server.py` | DONE |
| PRD-018 | BL-014 | TST-050..061 | `src/viewport.py`, `src/analytics.py`, `src/monitor_template.py` | DONE |
| PRD-019 | BL-015 | TST-072..073 | `src/analytics.py`, `src/monitor_template.py` | DONE |
| PRD-020 | BL-016 | TST-064..067 | `src/greeks.py`, `src/cache.py`, `src/normalization.py` | DONE |
| PRD-021 | BL-017 | TST-068..071 | `src/greeks.py`, `src/cache.py`, `src/normalization.py` | DONE |
| PRD-022 | BL-018 | TST-075..076 | `src/analytics.py`, `src/monitor_template.py` | DONE |
| PRD-023 | BL-019 | TST-062..063 | `src/monitor_template.py`, `src/analytics.py` | DONE |
| BUG-002 | BL-020 | TST-078 | `src/analytics.py`, `tests/test_evolution.py` | DONE |
| PRD-024 | BL-021 | TST-079 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_server.py` | DONE |
| PRD-025 | BL-022, BL-024 | TST-080..082, TST-084 | `src/alpaca_client.py`, `src/exchange_clients.py`, `src/normalization.py` | SUPERSEDED |
| PRD-026 | BL-023 | TST-083 | `src/server.py`, `src/analytics.py`, `src/monitor_template.py` | SUPERSEDED |
| BUG-003 | BL-025 | TST-085 | `src/exchange_clients.py`, `src/normalization.py`, `src/monitor_template.py` | SUPERSEDED |
| BUG-004 | BL-026 | TST-086 | `src/exchange_clients.py`, `src/greeks.py`, `src/cache.py`, `src/server.py` | SUPERSEDED |
| PRD-027 | BL-027 | TST-087..089 | `src/monitor_template.py`, `tests/test_cards_visual.py` | DONE |
| PRD-028 | BL-028 | TST-090 | `src/exchange_clients.py`, `src/cache.py`, `src/server.py`, `src/analytics.py`, `src/monitor_template.py` | SUPERSEDED by PRD-032..036 |
| BUG-005 | BL-029..031 | TST-091..100 | `src/exchange_clients.py`, `src/cache.py`, `src/server.py`, `src/analytics.py`, `src/monitor_template.py`, `tests/test_asset_pipeline.py` | DONE |
| PRD-029 | BL-029 | TST-091..095, TST-099..100 | `src/exchange_clients.py`, `src/cache.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| PRD-030 | BL-030 | TST-093..097 | `src/cache.py`, `src/analytics.py`, `src/server.py` | DONE |
| PRD-031 | BL-031 | TST-095, TST-098..100 | `src/monitor_template.py`, `src/server.py`, `tests/test_asset_pipeline.py` | DONE |
| PRD-032 | BL-032 | TST-102, TST-104..106, TST-110 | `src/alpaca_client.py`, `src/exchange_clients.py` | DONE |
| PRD-033 | BL-033 | TST-101..103, TST-105..107 | `src/assets.py`, `src/cache.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| PRD-034 | BL-034 | TST-107 | `src/cache.py`, `src/server.py` | DONE |
| PRD-035 | BL-035 | TST-102, TST-105..106, TST-110..111 | `src/exchange_clients.py`, `src/normalization.py`, `src/server.py` | DONE |
| PRD-036 | BL-036 | TST-108 | `src/exchange_clients.py`, `src/cache.py`, `tests/test_alpaca_restore.py` | DONE |
| PRD-037 | BL-037 | TST-104, TST-109 | `src/alpaca_client.py`, `tests/test_alpaca_restore.py` | DONE |
| BUG-006 | BL-032..037 | TST-101..110 | `src/assets.py`, `src/alpaca_client.py`, `src/exchange_clients.py`, `src/cache.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| BUG-008 | BL-069 | TST-172 | `src/vex_validation.py`, `tests/test_vex_validation.py` | DONE: corrigido erro no diagnóstico de concentração por expiry |
| PRD-038 | BL-038 | TST-112, TST-116..117, TST-120..121 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_asset_loading.py` | DONE |
| PRD-039 | BL-039 | TST-113..116 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_asset_loading.py` | DONE |
| PRD-040 | BL-040 | TST-118..119 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_asset_loading.py` | DONE |
| PRD-041 | BL-041 | TST-122..123, TST-125..128 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_strike_axis.py` | DONE |
| PRD-042 | BL-042 | TST-122..123, TST-125..128 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_strike_axis.py` | DONE |
| PRD-043 | BL-043 | TST-123..125 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_strike_axis.py` | DONE |
| PRD-044 | BL-044 | TST-129..130 | `src/analytics.py`, `tests/test_gamma_smooth.py` | DONE |
| PRD-045 | BL-045 | TST-131, TST-133 | `src/analytics.py`, `src/monitor_template.py`, `data/monitor.html`, `tests/test_gamma_smooth.py` | DONE |
| PRD-046 | BL-046 | TST-133 | VEX inexistente; nenhum modelo/alias criado | NOT APPLICABLE |
| PRD-047 | BL-047 | TST-131..133 | `src/analytics.py`, `src/monitor_template.py`, `tests/test_gamma_smooth.py` | DONE |
| PRD-048 | BL-048 | TST-134..135, TST-143 | `src/analytics.py`, `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | SUPERSEDED by PRD-055 |
| PRD-049 | BL-049 | TST-136..138 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | SUPERSEDED by PRD-053 |
| PRD-050 | BL-050 | TST-139..141 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | SUPERSEDED by PRD-052 |
| PRD-051 | BL-051 | TST-138..142 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | DONE |
| PRD-052 | BL-052 | TST-146..148 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | DONE |
| PRD-053 | BL-053 | TST-149..152 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | DONE |
| PRD-054 | BL-054 | TST-151 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | DONE |
| PRD-055 | BL-055 | TST-150, TST-153..155 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_dex_gamma_controls.py` | DONE |
| PRD-056 | BL-056 | TST-156 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_gamma_smooth.py` | DONE |
| PRD-057 | BL-057 | TST-157..158 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_gamma_smooth.py` | DONE |
| PRD-058 | BL-058 | TST-159..162 | `src/greeks.py`, `src/normalization.py`, `src/analytics.py`, `tests/test_vanna_audit.py` | DONE |
| PRD-059 | BL-059 | TST-159..162 | `src/greeks.py`, `tests/test_vanna_audit.py`, `docs/STATUS.md` | BLOCKED: VEX definition not sufficiently specified |
| PRD-060 | BL-060 | TST-160, TST-162 | `src/normalization.py`, `src/greeks.py`, `tests/test_vanna_audit.py` | BLOCKED: final unit is OI*DELTA_PER_VOL |
| PRD-061 | BL-061 | TST-161..162, TST-168 | `src/greeks.py`, `src/exchange_clients.py`, `tests/test_vanna_audit.py` | PARTIAL: native source unit remains unverified |
| PRD-062 | BL-062 | TST-163, TST-166..167 | `src/greeks.py`, `tests/test_vanna_audit.py` | DONE |
| PRD-063 | BL-063 | TST-164..166 | `src/greeks.py`, `tests/test_vanna_audit.py` | DONE |
| PRD-064 | BL-064 | TST-165, TST-169..171 | `src/greeks.py`, `src/analytics.py`, `src/monitor_template.py`, `docs/STATUS.md` | DONE: estimated VEX gate |
| PRD-065 | BL-065 | TST-163..168, TST-169 | `src/greeks.py`, `tests/test_vanna_audit.py`, `tests/test_vex_monitor.py` | DONE |
| PRD-066 | BL-066 | TST-169 | `src/greeks.py`, `docs/STATUS.md` | DONE |
| PRD-067 | BL-067 | TST-170..171 | `src/analytics.py`, `src/monitor_template.py`, `data/monitor.html`, `tests/test_vex_monitor.py` | DONE |
| PRD-068 | BL-068 | TST-173..174 | `scripts/validate_vex_live.py`, `data/validation/vex_live_validation.json` | PARTIAL: live blocked by unavailable external DNS |
| PRD-069 | BL-069 | TST-172 | `src/vex_validation.py`, `tests/test_vex_validation.py` | DONE |
| PRD-070 | BL-070 | TST-173..174 | `scripts/validate_vex_live.py` | BLOCKED: Deribit/Alpaca hosts unavailable |

| DEC-033 | Validation | Live VEX status is reported per source/asset; operational BLOCKED is never promoted to mathematical PASS and no formula/UI change is authorized by this validation |
| PRD-071 | BL-071 | TST-175..176 | `src/exchange_clients.py`, `tests/test_alpaca_completeness.py` | DONE: paginação completa sem cap padrão |
| PRD-072 | BL-072 | TST-177 | `src/exchange_clients.py`, `tests/test_alpaca_completeness.py` | DONE: fallback em batches com falhas explícitas |
| PRD-073 | BL-073 | TST-178 | `src/exchange_clients.py`, `src/cache.py`, `src/server.py` | DONE: completude propagada ao status/Data Quality |
| DEC-034 | Data completeness | `ALPACA_MAX_CONTRACTS=0` significa sem teto operacional; a conclusão da coleta depende do fim da paginação e da reconciliação dos snapshots |
| BUG-009 | BL-071 | TST-175 | `src/exchange_clients.py` | DONE: adapter interrompia paginação exatamente em 5.000 contratos |
| PRD-074 | BL-074 | TST-179 | `data/validation/performance_profile.json`, `tests/test_performance.py` | DONE |
| PRD-075 | BL-075 | TST-180 | `src/cache.py` | DONE |
| PRD-076 | BL-076 | TST-181 | `src/performance.py`, `src/server.py` | DONE |
| PRD-077 | BL-077 | TST-182 | `src/cache.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| PRD-078 | BL-078 | TST-183 | `src/cache.py` | DONE |
| PRD-079 | BL-079 | TST-184 | `src/config.py`, `src/server.py`, `src/monitor_template.py`, `data/monitor.html` | DONE |
| PRD-080 | BL-080 | TST-185 | `src/server.py`, `tests/test_performance.py` | DONE |
| PRD-081 | BL-081 | TST-186..187 | `tests/test_performance.py`, `data/validation/performance_profile.json` | DONE |

| DEC-035 | Performance | O snapshot atual é a unidade compartilhada por `SOURCE:ASSET`; analytics é invalidado naturalmente por `snapshot_id` novo |
| DEC-036 | Refresh | Reload força revalidação assíncrona; snapshot existente é servido imediatamente; auto-refresh do monitor é 3600s |
| DEC-037 | Transport | Gzip é aplicado a respostas HTTP acima de 1 KiB; conteúdo e campos JSON permanecem inalterados |
| DEC-038 | Deribit | Bulk REST/WebSocket não foi implementado: o profiling live não completou por bloqueio de rede; transporte atual permanece sem alteração |
| BUG-010 | BL-082 | TST-188..192 | `src/cache.py`, `src/server.py`, `src/monitor_template.py`, `tests/test_vex_availability.py` | DONE: VEX usa capability finita do payload; snapshots STALE entram em SWR |
| PRD-082 | BL-082 | TST-188..192 | `src/cache.py`, `src/server.py`, `src/monitor_template.py` | DONE |
| DEC-039 | Asset routing | Direct Alpaca assets use their own underlying ticker; NASDAQ remains the explicit QQQ proxy and SPX remains the existing index path |
| PRD-083 | BL-083 | TST-193..196 | `src/assets.py`, `src/exchange_clients.py`, `tests/test_alpaca_direct_assets.py` | DONE |
| PRD-084 | BL-084 | TST-197..198 | `scripts/validate_alpaca_assets.py`, `tests/test_alpaca_direct_assets.py` | PARTIAL: live executado com cobertura parcial |
| PRD-085 | BL-085 | TST-199 | `src/assets.py`, `src/cache.py`, `src/exchange_clients.py`, `tests/test_asset_pipeline.py` | DONE |
| BUG-011 | BL-086 | TST-200..205 | `src/exchange_clients.py`, `tests/test_alpaca_completeness.py` | DONE: partial snapshots now retry missing symbols; received pages are preserved |
| PRD-086 | BL-086 | TST-200..205 | `src/exchange_clients.py`, `scripts/validate_alpaca_assets.py`, `data/validation/alpaca_collection_completeness.json` | DONE |
| PRD-087 | BL-087 | TST-206..213 | `src/greeks.py`, `tests/test_vanna_audit.py`, `data/validation/chex_canonicalization.json` | DONE: camada CHEX aditiva; CHARM visual preservado |
| PRD-088 | BL-088 | TST-214..218 | `src/analytics.py`, `src/server.py`, `src/monitor_template.py`, `data/validation/chex_ui_validation.json` | DONE: CHEX visual; CHARM legacy preservado |

| DEC-040 | Asset lifecycle | USDC is retired operationally; legacy snapshot files are preserved but excluded from discovery, hydration, revalidation and `/api/assets` |
| DEC-041 | Alpaca completeness | Collection completeness is transport accounting; provider-missing snapshots after bounded retries remain separate from model-input missingness |
| DEC-042 | CHEX canonicalization | CHEX usa Charm estimado `-dDelta/dT / 365`, normalized position units, spot uma vez e `USD_DELTA_PER_CALENDAR_DAY`; native Charm permanece diagnóstico não verificado |
| DEC-043 | CHEX UI migration | O botão visual CHARM é substituído por CHEX; `model=charm` permanece legacy e `model=chex` usa exclusivamente `chex_usd_1day`; não há sexto botão |
| PRD-089 | BL-089 | TST-219..222 | `src/analytics.py`, `src/server.py`, `src/monitor_template.py`, `tests/test_evolution.py`, `tests/test_strike_axis.py` | DONE |
| DEC-044 | GEX wall levels | L1 é o Wall canônico existente; L2 é o próximo strike distinto no mesmo ranking por tipo de opção; overlays somente no GEX, sem claims de suporte/resistência ou dealer positioning |
| PRD-090 | BL-090 | TST-223 | `src/monitor_template.py`, `data/monitor.html`, `tests/test_strike_axis.py` | DONE |
| DEC-045 | Asset watermark | Watermark usa o display name do catálogo, é decorativa, centralizada no plot, opacity aproximada de 0.03 e não participa da legenda ou interação |


---

📡 free trading signals — daily picks → [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)
