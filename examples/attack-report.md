# Subnet Red-Team Report

| Attack | Attacker emission share | Gini before | Gini after |
|---|---|---|---|
| weight_copying | 5.1% | 0.372 | 0.370 |
| sybil_miners | 3.1% | 0.372 | 0.507 |
| collusion_ring | 13.9% | 0.372 | 0.400 |
| lazy_validator | 4.4% | 0.372 | 0.354 |

## Kappa sweep (attacker share by consensus quantile)

| kappa | weight_copying | sybil_miners | collusion_ring | lazy_validator |
|---|---|---|---|---|
| 0.3 | 5.1% | 3.1% | 14.2% | 4.4% |
| 0.4 | 5.1% | 3.1% | 14.0% | 4.4% |
| 0.5 | 5.1% | 3.1% | 13.9% | 4.4% |
| 0.6 | 5.1% | 3.1% | 13.8% | 4.4% |
| 0.7 | 5.1% | 3.1% | 13.8% | 4.4% |

Pick the kappa that minimises the worst-case attacker share for your subnet's stake distribution.
