# Cartographie réglementaire

| Thème | Texte | Article / paragraphe | Où dans le projet |
|---|---|---|---|
| Définition du défaut | CRR art. 178 ; EBA GL/2016/07 | 90 jours d'impayé ou improbabilité de paiement | `credit/data.py` (cible), stage 3 |
| PD de long terme | CRR art. 180 ; EBA GL/2017/16 § 79-88 | moyenne des taux de défaut annuels sur un cycle | `credit/calibration.py` |
| Marge de prudence | EBA GL/2017/16 § 36-57 | catégories A, B, C | `credit/calibration.py` |
| Planchers PD / LGD | CRR3 art. 160, 164 | PD 0,05 % ; LGD retail non garanti 30 % | `config.pdFloor`, `config.lgdFloorUnsecured` |
| LGD downturn | EBA GL/2019/03 | LGD calibrée sur une période de ralentissement | `credit/lgdEad.py` |
| Formule IRB retail | CRR art. 154 | corrélation 3 %-16 %, quantile 99,9 % | `credit/capital.py` |
| Comparaison EL / provisions | CRR art. 36, 159 | shortfall déduit du CET1 | `credit/pipeline.py` |
| Non-discrimination | Directive 2004/113/CE ; CJUE Test-Achats (2011) | sexe interdit en tarification | `credit/scorecard.py` |
| Dépréciation | IFRS 9 § 5.5 ; B5.5.17-42 | 3 stages, SICR, ECL pondérée par scénarios | `credit/ifrs9.py` |
| Présomption de 30 jours | IFRS 9 § 5.5.11 | retard > 30 j = SICR (réfragable) | `credit/ifrs9.py` |
| VaR / sVaR | CRR art. 365 ; Bâle 2.5 | 99 %, 10 jours, période stressée de 12 mois | `market/var.py`, `market/stress.py` |
| Backtesting | CRR art. 366 ; Bâle 1996 | feux vert/orange/rouge, majoration 0-1 | `market/backtest.py` |
| FRTB IMA | CRR3 / BCBS d457 (2019) MAR33 | ES 97,5 %, horizons de liquidité 10-120 jours | `market/stress.py` |
| EAD contrepartie (IMM) | CRR art. 284 | α = 1,4 ; EEPE sur 1 an | `counterparty/pipeline.py` |
| SA-CCR | CRR2 art. 274-280 ; BCBS 279 | RC + PFE, facteur de supervision taux 0,5 % | `counterparty/cvaSaccr.py` |
| Marge de sécurité | CRR art. 285 | 10 jours (appels quotidiens) | `config.mporDays` |
| CVA / DVA comptables | IFRS 13 | ajustements de valeur pour risque de crédit | `counterparty/cvaSaccr.py` |
| DVA hors fonds propres | CRR art. 33 | filtre prudentiel | dossier contrepartie § 5 |
| Qualité des données | BCBS 239 | exactitude, complétude, actualité | `common/dataQuality.py` |
| Risque de modèle | SR 11-7 ; guide BCE sur les modèles internes | documentation, validation indépendante | `docs/` |
| Output floor | Bâle III final / CRR3 art. 92 | RWA ≥ 72,5 % de l'approche standard (montée en charge 2025-2030) | dossier contrepartie § 6 |
