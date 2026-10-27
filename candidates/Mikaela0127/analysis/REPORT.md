**1. Ceilings. EVIDENCE:** S/N/O=Skill/Network/Output. `maximum@months` lists **last-observation** months at each maximum; ranges indicate sampled plateaus. Terminal m49 follows m48 actions. [maxima.csv](maxima.csv) includes intramonth sightings; [plateaus.csv](plateaus.csv) includes other flat runs.

| Game/level | Skill@months | Network@months | Output@months |
| --- | --- | --- | --- |
| g1/L1 | 9@3–5 | 3@2–5 | 3@4–5 |
| g1/L2 | 21@11 | 7@9–11 | 6@6–7,10–11 |
| g1/L3 | 40@17 | 21@17 | 16@16–17 |
| g1/L4 | 99@35 | 36@29–30,32–35 | 26@21–23,27–35 |
| g1/L5 | 131@47 | 54@45–47 | 38@40,42,45–47 |
| g1/L6 | 137@49 | 53@49 | 46@49 |
| g2/L1 | 9@3–8,10–12 | 3@4–6,10,12 | 3@3,5–6,10 |
| g3/L1 | 9@3–6,8–11 | 3@1–3,6–7,9–11 | 3@1–3,5–8,10–11 |
| g3/L2 | 21@14–17 | 7@13,15,17 | 6@12,16–17 |
| g3/L3 | 42@23–25,27–29 | 21@24–26 | 16@27–29 |
| g3/L4 | 99@47 | 36@35–37,39–47 | 26@34–37,39–40,42–47 |
| g3/L5 | 102@48–49 | 37@49 | 28@49 |
| g4/L1 | 9@3–5 | 3@5 | 3@2–5 |
| g4/L2 | 21@10 | 7@9–11 | 6@6–7,9–11 |
| g4/L3 | 42@17–20,22–23 | 21@18,21–23 | 16@19–23 |
| g4/L4 | 92@41 | 36@36–37,40–41 | 26@30–32,34,36–37 |
| g4/L5 | 108@49 | 49@49 | 35@49 |
| g5/L1 | 9@2–5 | 3@1,3–5 | 3@4–5 |
| g5/L2 | 21@9–17 | 7@8–9,12,15–17 | 6@7–10,12–17 |
| g5/L3 | 42@27–29 | 21@23–25,27–28 | 16@25,27–29 |
| g5/L4 | 99@47 | 36@42–47 | 26@36–39,42–47 |
| g5/L5 | 108@49 | 36@49 | 29@49 |
| g6/L1 | 9@4–5 | 3@1–3,5 | 3@3–5 |
| g6/L2 | 21@9–11 | 7@7–8,10 | 6@6,8–11 |
| g6/L3 | 42@17 | 21@17 | 16@16–17 |
| g6/L4 | 95@35 | 36@24–26,28–30,32–35 | 26@27–35 |
| g6/L5 | 127@49 | 54@49 | 38@49 |

**HYPOTHESIS:** H1's ceilings fit clipping across games. **EVIDENCE:** Advertised gains disappear at caps (g1m6/21). **HYPOTHESIS:** Sub-display growth remains possible; uncapped L4 Skill is unproved.

**2. Reviews. EVIDENCE:** Cells give previous-month last-observed `level:S/N/O,grade`; ↑=promoted, –=not. Reviews settle **on entry into** m6,12,…, before that month's quarterly actions. [reviews.csv](reviews.csv) includes final stories and review-entry states. All 42 reviews:

| Game | 6 | 12 | 18 | 24 | 30 | 36 | 42 | 48 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| g1 | L1:9/3/3,C↑ | L2:21/7/6,B↑ | L3:40/21/16,B↑ | L4:56/28/26,B– | L4:82/36/26,A– | L4:99/36/26,A↑ | L5:116/46/37,B– | L5:131/54/38,A↑ |
| g2 | L1:9/3/3,C– | L1:9/2/0,C– | — | — | — | — | — | — |
| g3 | L1:9/1/3,C– | L1:9/3/3,C↑ | L2:21/7/6,B↑ | L3:42/16/6,B– | L3:42/20/16,B↑ | L4:71/36/26,A– | L4:81/36/25,A– | L4:99/36/26,A↑ |
| g4 | L1:9/3/3,C↑ | L2:20/7/6,B↑ | L3:42/20/13,B– | L3:42/21/16,B↑ | L4:53/28/21,B– | L4:72/35/25,A– | L4:92/36/23,A↑ | L5:105/47/32,B– |
| g5 | L1:9/3/3,C↑ | L2:21/5/5,C– | L2:21/7/6,B↑ | L3:34/21/15,B– | L3:42/19/16,B↑ | L4:57/21/25,B– | L4:72/35/25,A– | L4:99/36/26,A↑ |
| g6 | L1:9/3/3,C↑ | L2:21/6/6,B↑ | L3:42/21/16,B↑ | L4:52/34/21,B– | L4:72/36/26,A– | L4:95/36/26,A↑ | L5:108/38/26,C– | L5:124/52/34,B– |

**HYPOTHESIS:** A sparse descriptive separator fits 42/42 ([rule_fit.csv](rule_fit.csv)):

| Level | Promotion predictor |
| --- | --- |
| L1 | Review-entry N≥3 and O≥3 |
| L2 | Prior-month N≥6 |
| L3 | Prior-month O≥16 |
| L4 | Prior-month S≥90 |
| L5 | Prior-month S≥130 |

Mixed timing prevents identifying the engine formula; alternative thresholds/weights and hidden inputs remain possible. **EVIDENCE:** Prior-month S/N/O cannot separate g1/g2m6.

**EVIDENCE:** H2's ceiling conjunction fails: g1m18 promotes with Skill40; g4m42 with Output23. L4 review-entry Skill83 fails (g3m42), 92 succeeds (g4m42); 94–107 includes later gains. All six m6 grades are C; outcomes differ.

**3. First promotion. EVIDENCE:** H=health recovery, N=network maintenance, R=report materials, F=defuse, W=high-intensity work; P=key project, Q=report results, L=lay low. Slash separates energy/main actions. H/W=Health/Wealth at m5; all Dignity10.

| Game | m3 | m6 | m5 N;H/W | Review-entry N |
| --- | --- | --- | --- | --- |
| g1 | HNR/P | RRN/P | 3;6/2 | 3 |
| g2 | HF/L | RNH/Q | 3;7/1 | 2 |
| g3 | HNR/P | FR/Q | 1;6/4 | 1 |
| g4 | HNR/P | RRH/L | 3;5/3 | 3 |
| g5 | HRH/P | RNR/P | 3;5/2 | 3 |
| g6 | HHR/P | WN/P | 3;8/2 | 3 |

**EVIDENCE:** g3's m5 gossip admission drops N2→0; pitching restores 1, refuting identical m5 stats. g2's final m5 blame rebuttal drops N3→2 before review. g4 promotes despite HR “some”; g2/g3 are “calm” at m6. Wealth/Health do not separate outcomes. m6 actions are too late for m6 promotion.

**4. Growth. EVIDENCE:** Key projects advertise S/N/O +1/+1/+2; actual deltas vary:

| g1 month/level | Actual ΔS/N/O |
| --- | --- |
| 3/L1 | 0/0/1 |
| 6/L2 | 1/1/0 |
| 12/L3 | 1/1/2 |
| 21/L4 | 1/1/0 |
| 36/L5 | 1/1/2 |
| 48/L6 | 1/1/2 |

**EVIDENCE:** g1's L4 actions (m18–35) add Skill60: stories55, quarterly5, averaging +3.33/month. CI automation gives +3 (g1m23); publishing methodology +2 then training +3 (g6m31–32); AI learning/design +2 each (g5m41–42). Skill learning advertises/produces +1 for two energy (g5m18). [actions.csv](actions.csv) contains paired deltas; transitions include settlement/salary.

**5. Wealth. EVIDENCE:** Same-month changes exclude salary; grouped examples below, full observations in [wealth.csv](wealth.csv). Displays hide fractions: g2 ends displaying 0; its score records 0.7.

| Choices | Displayed Δ; game/month |
| --- | --- |
| Shared cab; compliant expenses; karaoke breakfast | −1,g2m3; −1,g2m6; −2,g1m18 |
| Side-project disclosure/legal terms; sick leave; conference | −2,g1m33/−2,g5m41; −3,g1m43; −3,g1m45 |
| Conditional pay cut; buying personal kit | −2,g5m39; −3,g6m42 |
| Café client lunch; accepting umbrella | +1,g3m1; +1,g3m3 |
| Bonus negotiation; outside-offer negotiation; promotion pay request | +1,g1m16; +1,g1m18; +1,g1m28 |
| Defending pay allocation; refusing forced settlement | +1,g4m41; +1,g3m24 |
| Emergency fund; affordable mortgage | +1,g6m40; +1,g4m26 |
| Negotiating covenant; IP inventorship/compensation | +1,g6m36; +1,g6m39/+2,g6m40 |

**EVIDENCE:** g2's cab/expense losses, L1 salary +0.3, and C deductions −0.3 at m6/m12 leave prolonged displayed zero after m6's expense choice. Debt warning: m9; “Broke”: m12. **HYPOTHESIS:** sustained low fractional wealth triggers failure; duration/cutoff remain unknown.

**6. Hidden risk. EVIDENCE:** Temporal associations below; [risk_rises.csv](risk_rises.csv) lists every rise and preceding choices. Individual story-risk increments remain unobserved.

| Choices preceding warning | Following tier |
| --- | --- |
| Core-logic-only code review, g1m8/g4m38/g5m18 | high, m9/m39/m19 |
| HR conflict report plus owning it, g3m22/g4m32/g6m19 | high, m23/m33/m20 |
| g6m6 core-only review + high-intensity work | critical,m7; DETONATE warning,m8 |
| g6m38 stay/travel + request remote; m39 IP filing/on-call refusal/project | some,m39; high,m40 |
| g6m40 IP compensation + safety net + staged refactor | DETONATE warning,m41 |

**EVIDENCE:** g6's last quarterly risk-reduction action is m27. Its m41 shortcut hotfix immediately precedes detonation: Output36→26, Dignity10→7, Wealth33→31. High-intensity work advertises HiddenRisk+1; defuse/lay-low −1 each. “DETONATE” warnings alone are not explosions.

**HYPOTHESIS — policy:** Prepare by m3/9/15; preserve Network/Output through the final pre-review story. Prioritise L3 Output and L4 technical stories toward Skill90. Use report preparation for Output; redirect energy from capped stats to recovery/defusing. At rising HR tiers, combine defuse with lay-low. Preserve cash for story costs. These are fitted patterns, not guaranteed thresholds.
