# Méthodologie expérimentale et résultats — contribution Personne 3

## V. Méthodologie expérimentale

### A. Génération des instances

Nous avons généré 36 instances indépendantes du problème du sac à dos 0-1. Les tailles étudiées sont $n\in\{20,50,100,150\}$ et les ratios de capacité sont $r\in\{0,3;0,5;0,7\}$. Trois instances sont générées pour chaque combinaison taille-ratio. Les poids sont tirés uniformément parmi les entiers de 1 à 20 et les valeurs parmi les entiers de 1 à 30. La capacité est calculée par $C=\max(1,\operatorname{round}(r\sum_i w_i))$. La graine du générateur est 20261214 et les graines de chaque instance sont enregistrées pour permettre la reproduction des données.

### B. Protocole de comparaison

Hill Climbing, Simulated Annealing et Genetic Algorithm sont exécutés sur les mêmes instances avec les mêmes graines de recherche (11, 22 et 33) et un budget maximal identique de 1 000 évaluations par exécution. Le protocole produit 108 exécutions par méthode, soit 324 exécutions heuristiques au total. Les sorties sont vérifiées avec le modèle commun afin de confirmer que le vecteur retourné respecte la capacité et que son poids et sa valeur correspondent aux données de l’instance.

Les paramètres de Simulated Annealing sont : température initiale 10, refroidissement géométrique avec un taux de 0,993 et température d’arrêt de $10^{-9}$. Ce seuil permet d’atteindre le budget de 1 000 évaluations sans arrêt prématuré. Pour l’algorithme génétique, nous avons retenu une population de 40 individus, un taux de croisement de 0,8, une mutation par gène de probabilité $1/n$, une sélection par tournoi de taille 3 et un élitisme de 1 individu.

La programmation dynamique est exécutée une fois sur chacune des 36 instances afin de fournir la valeur optimale de référence. Toutes les instances respectent la limite de 1 000 000 de cellules de la table DP ; la plus grande table comporte 165,496 cellules. La programmation dynamique est une méthode exacte et n’est donc pas comparée au même budget d’évaluations que les heuristiques.

### C. Paramétrage de l’algorithme génétique

Avant l’étude finale, trois configurations de l’algorithme génétique ont été comparées sur 18 instances pilotes, avec cinq graines et 1 000 évaluations par exécution (90 exécutions par configuration). La configuration équilibrée a obtenu la plus faible erreur moyenne et le meilleur taux d’atteinte de l’optimum parmi les trois configurations testées. Elle a donc été retenue pour l’étude finale.

| Configuration | Écart optimal moyen (%) | Écart médian (%) | Taux d’optimum (%) |
|---|---:|---:|---:|
| balanced_default | 16.59 | 14.86 | 8.89 |
| explorative | 17.64 | 15.48 | 3.33 |
| exploitative | 17.73 | 17.71 | 5.56 |

### D. Mesures

L’écart à l’optimum est calculé par $Gap(\%)=100\,(V_{DP}-V_{alg})/V_{DP}$. La qualité d’une solution est $100-Gap$. Nous mesurons également le temps d’exécution, le taux de candidats générés qui dépassent la capacité, la stabilité entre graines et la mémoire Python allouée. Le temps est mesuré sans instrumentation mémoire. La mémoire est mesurée séparément par une réexécution déterministe avec la graine 11 pour chaque instance et chaque heuristique, soit 36 échantillons par méthode. Les valeurs de mémoire correspondent au pic d’allocation Python obtenu avec `tracemalloc`, et non à la mémoire résidente totale du processus.

## VI. Résultats et discussion

### A. Comparaison globale

| Méthode | Écart moyen (%) | Écart médian (%) | Qualité moyenne (%) | Optimum atteint (%) | Temps médian (ms) | Mémoire Python moyenne (Kio) |
|---|---:|---:|---:|---:|---:|---:|
| Hill Climbing | 34.08 | 33.90 | 65.92 | 0.00 | 9.507 | 6.85 |
| Simulated Annealing | 5.20 | 4.41 | 94.80 | 6.48 | 11.807 | 10.10 |
| Genetic Algorithm | 12.08 | 12.17 | 87.92 | 10.19 | 14.943 | 74.80 |
| Programmation dynamique (référence) | 0,00 | 0,00 | 100,00 | 100,00 | 2.819 | 1078.17 |

La table DP fournit l’optimum sur toutes les instances. Parmi les trois heuristiques, Simulated Annealing obtient le meilleur résultat global : son écart moyen à l’optimum est de 5,20 % et sa qualité moyenne atteint 94,80 %. Genetic Algorithm atteint l’optimum plus souvent (10,19 % des exécutions, contre 6,48 % pour Simulated Annealing), mais ses écarts sont plus importants lorsqu’il ne trouve pas l’optimum ; son écart moyen est de 12,08 %. Hill Climbing est la méthode la plus rapide et celle qui alloue le moins de mémoire parmi les heuristiques, mais sa qualité moyenne est la plus faible (écart moyen de 34,08 %).

### B. Effet de la taille du problème

| Nombre d’objets | Gap moyen HC (%) | Gap moyen SA (%) | Gap moyen GA (%) |
|---:|---:|---:|---:|
| 20 | 28.49 | 1.40 | 1.04 |
| 50 | 37.08 | 3.72 | 6.97 |
| 100 | 35.45 | 6.14 | 16.58 |
| 150 | 35.32 | 9.55 | 23.72 |

L’écart moyen de Simulated Annealing augmente avec la taille de l’instance, de 1,40 % pour 20 objets à 9,55 % pour 150 objets. La dégradation est plus marquée pour Genetic Algorithm, dont l’écart moyen passe de 1,04 % à 23,72 %. Hill Climbing reste autour de 28–37 % d’écart sur les tailles étudiées, ce qui illustre sa difficulté à sortir d’un optimum local avec un voisinage fondé sur une seule inversion de bit et une acceptation strictement améliorante. Le temps d’exécution médian augmente avec le nombre d’objets pour les trois méthodes.

### C. Effet du ratio de capacité

| Ratio de capacité | Gap moyen HC (%) | Gap moyen SA (%) | Gap moyen GA (%) |
|---:|---:|---:|---:|
| 0.3 | 47.27 | 7.27 | 15.07 |
| 0.5 | 34.46 | 5.65 | 11.60 |
| 0.7 | 20.53 | 2.68 | 9.56 |

Les trois méthodes obtiennent de meilleurs résultats lorsque le ratio de capacité augmente. Pour Simulated Annealing, l’écart moyen diminue de 7,27 % à 2,68 % entre les ratios 0,3 et 0,7. Cette tendance s’observe également pour Genetic Algorithm et Hill Climbing.

### D. Interprétation et limites

Les résultats indiquent que Simulated Annealing offre le meilleur compromis de qualité parmi les heuristiques dans le protocole étudié. L’acceptation probabiliste de mouvements moins bons lui permet d’explorer au-delà des améliorations immédiates, contrairement à Hill Climbing. Genetic Algorithm explore une population de solutions et atteint parfois l’optimum, mais nécessite davantage de mémoire et son écart augmente avec la taille des instances sous le budget retenu. Hill Climbing conserve l’avantage d’un temps et d’une mémoire plus faibles, au prix d’une qualité moindre.

Ces conclusions doivent être interprétées dans le cadre des paramètres et des instances synthétiques testés. Chaque condition ne comprend que trois instances indépendantes et trois graines de recherche par heuristique. Le pilote GA compare trois configurations et ne constitue pas une optimisation exhaustive des hyperparamètres. Les mesures de temps dépendent de l’environnement d’exécution (Python 3.13.5 sous Linux x86-64, cinq processeurs logiques signalés) et ne doivent pas être considérées comme des constantes matérielles. Enfin, la mémoire mesurée par `tracemalloc` représente les allocations Python suivies, pas la mémoire totale du processus.

En conclusion, Simulated Annealing est la méthode heuristique la plus précise en moyenne sur cette étude, Genetic Algorithm présente le meilleur taux d’atteinte exacte de l’optimum et Hill Climbing est le plus léger et le plus rapide parmi les heuristiques. La programmation dynamique reste la référence exacte pour les tailles et capacités considérées, mais son coût dépend de $nC$ et augmente avec la capacité.
