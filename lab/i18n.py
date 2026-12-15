"""Session-local UI translations. Internal identifiers and export data stay in English."""

import re

import streamlit as st


def french():
    return st.session_state.get("language", "FR") == "FR"


def number(value, spec=""):
    """Format display values without changing the process locale or stored numbers."""
    text = format(value, spec)
    if french():
        return text.replace(",", " ").replace(".", ",").replace("%", " %")
    return text


def tr(message, *args):
    template = FR.get(message, message) if french() else message
    if not args:
        return template
    text = template.format(*args)
    if french():
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", " ", text)
        text = re.sub(r"(?<=\d)\.(?=\d)", ",", text)
        text = text.replace(" %", " %")
    return text


def problem_name(label):
    _, separator, seed = label.partition(" · seed ")
    if separator:
        return f"{tr('Random instance · seed')} {seed}"
    return tr(label)


def dimensions(problem):
    if problem.item_count == 1:
        return tr("1 item · capacity {:,}", problem.capacity)
    return tr("{} items · capacity {:,}", problem.item_count, problem.capacity)


def error_text(error):
    message = str(error)
    if not french():
        return message
    message = message.removeprefix("ValueError: ")
    if message in FR:
        return tr(message)
    if "must be a whole number" in message:
        item = re.search(r"Item (\d+) (weight|value)", message)
        field = "Capacité" if not item else f"{tr(item[2].capitalize())} de l’objet {item[1]}"
        return f"{field} · saisissez un entier de 1 à 1 000 000."
    if message.startswith("Provide between"):
        return "Le problème doit contenir de 1 à 250 objets."
    if message.startswith("Evaluation budget must"):
        return "Le budget doit être un entier positif ou nul dans la plage indiquée."
    return "Vérifiez les paramètres et les données de l’instance."


def localize_chart(fig):
    """Translate a fresh display figure, keeping solver histories and study rows intact."""
    if not french():
        return
    fig.update_layout(separators=", ")
    for axis in (fig.layout.xaxis, fig.layout.yaxis):
        if axis.title.text:
            axis.title.text = tr(axis.title.text)
        if axis.categoryarray:
            axis.categoryarray = [tr(label) for label in axis.categoryarray]
        if axis.ticksuffix == "%":
            axis.ticksuffix = " %"
    for note in fig.layout.annotations:
        if note.text.startswith("Exact optimum · "):
            note.text = f"{tr('Exact optimum')} · {number(note.text.split()[-1])}"
    for trace in fig.data:
        if trace.name:
            trace.name = tr(trace.name)
        if trace.hovertemplate:
            trace.hovertemplate = tr(trace.hovertemplate).replace("}%<", "} %<")
        if trace.y is not None and len(trace.y) and isinstance(trace.y[0], str):
            trace.y = [tr(label) for label in trace.y]
            if trace.type == "bar":
                fig.update_yaxes(tickmode="array", tickvals=list(trace.y),
                                 ticktext=[label.replace("par ascension", "par<br>ascension")
                                           for label in trace.y])
        if trace.type == "bar" and trace.text is not None:
            trace.text = [number(label) for label in trace.text]


FR = {
    r"P(\mathrm{accept}) = e^{-L/T}": r"P(\mathrm{acceptation}) = e^{-L/T}",
    "%": " %",
    "Choose a valid item count and capacity share.": "Vérifiez le nombre d’objets et le ratio de capacité.",
    "Select only items from the active problem.": "Sélectionnez uniquement les objets du problème actif.",
    "Temperature must be positive and loss must be nonnegative.": "La température doit être positive et la perte positive ou nulle.",
    "Knapsack Optimization Lab": "Laboratoire d’optimisation du sac à dos",
    "ACTIVE PROBLEM": "PROBLÈME ACTIF",
    "Presentation mode": "Mode présentation",
    "INF444 · Artificial Intelligence": "INF444 · Intelligence artificielle",
    "Study data unavailable.": "Données de l’étude indisponibles.",
    "Research findings": "Voir les résultats",
    "Problem Builder": "Construction du problème",
    "Pack the active instance by hand, or edit its weights, values and capacity.": "Remplissez le sac à la main ou modifiez les poids, les valeurs et la capacité.",
    "Choose your items": "Choisissez vos objets",
    "Manual packing": "Remplissage manuel",
    "Verified optimum · 8 by hand enumeration": "Optimum vérifié par énumération · 8",
    "Instance editor": "Éditeur d’instances",
    "Edit items": "Modifier les objets",
    "Generate an instance": "Générer une instance",
    "Knapsack capacity": "Capacité du sac à dos",
    "Apply problem": "Appliquer les modifications",
    "The editor matches the active problem.": "Ces données correspondent déjà au problème actif.",
    "Load classroom example": "Charger l’exemple du cours",
    "Random item count": "Nombre d’objets",
    "Instance seed": "Graine de génération",
    "Capacity share (%)": "Capacité relative (%)",
    "Capacity is this share of total generated weight.": "La capacité correspond à cette fraction du poids total des objets générés.",
    "Generate problem": "Générer le problème",
    "Item weights, values and ratios": "Poids, valeurs et rapports valeur/poids",
    "Mathematical model": "Modèle mathématique",
    "For each item, choose a binary decision xᵢ. The objective maximizes total value under the weight constraint.": "Chaque variable binaire xᵢ indique si l’objet i est retenu. On maximise la valeur totale sous la contrainte de capacité.",
    "Scenario Lab": "Scénarios expérimentaux",
    "Load reproducible instances that isolate different knapsack challenges.": "Explorez des instances reproductibles qui illustrent différentes difficultés du problème du sac à dos.",
    "Experiment notes": "Notes sur l’expérience",
    "Comparison Lab": "Comparaison des méthodes",
    "Run available algorithms on one instance, with a shared budget and seed for the heuristics.": "Comparez les méthodes sur une même instance, avec un budget et une graine identiques pour les heuristiques.",
    "Run comparison": "Comparer",
    "Settings": "Paramètres",
    "**Simulated Annealing**": "**Recuit simulé**",
    "**Genetic Algorithm**": "**Algorithme génétique**",
    "Dynamic Programming uses capacity states. The heuristic evaluation budget does not apply.": "La programmation dynamique utilise des états de capacité. Le budget d’évaluations des heuristiques ne s’applique pas.",
    "Running available methods…": "Comparaison en cours…",
    "What will you compare?": "Quelles méthodes comparer ?",
    "Each curve will stop at the actual evaluation count. The CSV includes all validated runs.": "Chaque courbe s’arrête à la dernière évaluation effectuée. Le fichier CSV contient tous les résultats validés.",
    "Settings have changed. Charts and export still show the completed comparison.": "Les paramètres ont changé. Les graphiques et le fichier CSV correspondent à la dernière comparaison effectuée.",
    "This attempt produced no validated results.": "Aucun résultat validé pour cet essai.",
    "One heuristic is available. A ranking requires multiple heuristics.": "Une seule heuristique est disponible. Il en faut plusieurs pour établir un classement.",
    "A heuristic exceeded the exact reference. Check the solver implementations before interpreting gaps.": "Une heuristique dépasse l’optimum exact. Vérifiez les implémentations avant d’interpréter les écarts.",
    "Convergence": "Convergence",
    "DP uses table states. Its timing is separate from the heuristic budget comparison.": "La programmation dynamique remplit un tableau d’états. Son temps d’exécution se mesure séparément de celui des heuristiques.",
    "Solution quality": "Qualité des solutions",
    "Runtime": "Temps d’exécution",
    "Run measurements": "Mesures détaillées",
    "Download comparison CSV": "Télécharger la comparaison au format CSV",
    "Algorithm Explorer": "Exploration des algorithmes",
    "Run a solver and inspect how the search moves through feasible and infeasible packings.": "Exécutez un algorithme et observez comment il évalue les solutions et traite les dépassements de capacité.",
    "Run & replay": "Exécution et relecture",
    "Temperature simulator": "Simulateur de température",
    "Parameter playground": "Comparaison A/B",
    "No solver passed the availability check.": "Aucun algorithme n’a passé le contrôle de disponibilité.",
    "Run configuration": "Configuration",
    "Algorithm": "Algorithme",
    "Annealing parameters": "Paramètres du recuit",
    "Genetic parameters": "Paramètres génétiques",
    "The exact reference uses no heuristic evaluation budget.": "La méthode exacte n’utilise pas de budget d’évaluations.",
    "Run solver": "Exécuter",
    "This solver implementation is pending.": "Cet algorithme est en cours de développement.",
    "Decision Inspector": "Analyse des décisions",
    "Search workspace": "Espace de recherche",
    "Run a solver to see its packing. Select Simulated Annealing for decision replay.": "Exécutez un algorithme pour afficher sa solution. Choisissez le recuit simulé pour revoir ses décisions.",
    "Settings have changed. The results below still reflect the completed run.": "Les paramètres ont changé. Les résultats affichés correspondent à la dernière exécution.",
    "This run evaluated no proposals. Replay starts after the first evaluation.": "Aucun candidat évalué. La relecture commence après la première évaluation.",
    "Best feasible value": "Meilleure valeur réalisable",
    "Exact packing": "Solution optimale",
    "Best feasible packing and run measurements": "Meilleure solution réalisable et mesures",
    "Improvement history": "Historique des améliorations",
    "**Best feasible packing**": "**Meilleure solution réalisable**",
    "Selected and unselected items": "Objets retenus et écartés",
    "The recorded trace is incomplete.": "La trace enregistrée est incomplète.",
    "Evaluation timeline": "Évaluation",
    "Reset replay": "Début",
    "Previous step": "Retour",
    "Next step": "Suivante",
    "**Evaluation 0 · Initial state**": "**Évaluation 0 · État initial**",
    "The run starts with an empty knapsack. Current and best value are both zero.": "Au départ, le sac est vide. La valeur actuelle et la meilleure valeur sont nulles.",
    "Raw trace for this evaluation": "Données brutes de cette évaluation",
    "Temperature and decision traces": "Température et historique des décisions",
    "Worsening-move acceptance": "Acceptation d’une dégradation",
    "Theoretical model · no recorded solver data": "Modèle théorique · aucune donnée d’exécution",
    "Test temperature": "Température d’essai",
    "Positive temperature from 0.000001 to 1,000,000. Try 1, 10 and 100.": "Température positive comprise entre 0,000001 et 1 000 000. Essayez 1, 10 et 100.",
    "Objective value loss": "Perte de valeur",
    "A nonnegative loss in objective units, from 0 to 1,000,000.": "Perte comprise entre 0 et 1 000 000, exprimée en unités de valeur.",
    "Higher temperatures make temporary losses easier to accept and encourage exploration. As temperature falls, the search favors improving and equal moves.": "À haute température, le recuit accepte plus facilement des pertes temporaires et explore davantage. En refroidissant, il privilégie les améliorations et les mouvements à valeur égale.",
    "Compare two annealing configurations": "Comparer deux configurations du recuit",
    "Both runs use the active problem, the same seed, and the same maximum number of evaluations.": "Les deux essais utilisent le même problème, la même graine et le même budget d’évaluations.",
    "Edit configurations A and B": "Modifier les configurations A et B",
    "Run A/B experiment": "Lancer l’expérience A/B",
    "Running both configurations…": "Exécution des deux configurations…",
    "Simulated Annealing is pending.": "Le recuit simulé est en cours de développement.",
    "Run the pair to compare their best feasible value over time.": "Lancez les deux essais pour comparer l’évolution de leurs meilleures valeurs réalisables.",
    "Settings have changed. The charts still show the completed pair.": "Les paramètres ont changé. Les courbes correspondent aux derniers essais effectués.",
    "Initial temperature": "Température initiale",
    "Higher starting temperatures make feasible losses easier to accept.": "Une température initiale élevée favorise l’acceptation de dégradations réalisables.",
    "Cooling rate": "Taux de refroidissement",
    "Geometric cooling multiplies by this rate after each evaluation. Linear cooling uses an absolute decrement.": "Le refroidissement géométrique multiplie la température par ce taux à chaque évaluation. Le refroidissement linéaire retranche une quantité fixe.",
    "Cooling schedule": "Loi de refroidissement",
    "Stopping temperature": "Température d’arrêt",
    "The solver stops before evaluating at or below this temperature.": "La recherche s’arrête avant l’évaluation suivante dès que la température atteint ce seuil ou passe en dessous.",
    "Evaluation budget": "Budget d’évaluations",
    "Maximum candidate proposals, including overweight ones.": "Nombre maximal de candidats évalués, dépassements de capacité compris.",
    "Solver seed": "Graine aléatoire",
    "Use the same seed and settings to replay the same search.": "Gardez la même graine et les mêmes paramètres pour reproduire la recherche.",
    "Population size": "Taille de la population",
    "Crossover rate": "Taux de croisement",
    "Mutation rate": "Taux de mutation",
    "Probability per gene.": "Probabilité de mutation par gène.",
    "Tournament size": "Taille du tournoi",
    "Elitism": "Élitisme",
    "Feasible · selected weight is within capacity.": "Solution réalisable · le poids respecte la capacité du sac.",
    "Binary vector · item order": "Vecteur binaire · ordre des objets",
    "Study figure": "Figure de l’étude",
    "Hill Climbing used the least time and Python memory": "La recherche par ascension est la plus rapide et la plus économe en mémoire Python",
    "Peak Python allocation was tracked with tracemalloc in 36 separate seed-11 replays per method. Total process memory was outside the measurement. Timings exclude memory tracing.": "Pour chaque méthode, tracemalloc a mesuré le pic des allocations Python lors de 36 réexécutions distinctes avec la graine 11. Ce pic ne représente pas la mémoire totale du processus. Les temps ont été mesurés sans suivi des allocations.",
    "Annealing came closest on average": "Le recuit simulé obtient le plus faible écart moyen",
    "How quickly did each search improve?": "À quelle vitesse les méthodes progressent-elles ?",
    "Each point averages 108 runs per method. The study recorded best feasible values every 50 evaluations.": "Chaque point représente la moyenne de 108 exécutions par méthode. La meilleure valeur réalisable a été relevée toutes les 50 évaluations.",
    "The genetic search lost ground on larger problems": "L’algorithme génétique perd en précision sur les grandes instances",
    "All three methods improved with more room": "Les trois méthodes progressent quand la capacité augmente",
    "Each size averages 27 runs per method across three capacity ratios.": "Chaque taille regroupe 27 exécutions par méthode, réparties sur trois ratios de capacité.",
    "Each ratio averages 36 runs per method across four sizes. Capacity was rounded to a whole weight.": "Chaque ratio regroupe 36 exécutions par méthode sur quatre tailles. La capacité a été arrondie à l’entier le plus proche.",
    "Study design, limitations and source files": "Protocole, limites et fichiers sources",
    "These saved results are independent of live runs. Each size and ratio pair used three synthetic instances and seeds 11, 22 and 33. The sample and settings limit generalization. Timings depend on the study machine (Linux, Python 3.13.5). DP used table states outside the candidate budget.": "Ces résultats sont indépendants des essais interactifs. Pour chaque combinaison de taille et de ratio, l’étude utilise trois instances synthétiques et les graines 11, 22 et 33. La taille de l’échantillon et les paramètres limitent la généralisation. Les temps dépendent de la machine utilisée (Linux, Python 3.13.5). La programmation dynamique calcule des états hors du budget des heuristiques.",
    "Annealing started at 10. Study cooling was geometric at 0.993 with a 1e−9 stop. Live defaults use 0.99 and 0.01 and can stop early. The GA pilot compared three configurations and selected population 40, crossover 0.8, mutation 1/n, tournament 3 and one elite.": "Le recuit démarre à 10. L’étude utilise un refroidissement géométrique de taux 0,993 et un seuil de 10⁻⁹. Les valeurs interactives par défaut (0,99 et 0,01) permettent un arrêt anticipé. Parmi trois configurations génétiques testées, le pilote a retenu une population de 40 individus, un taux de croisement de 0,8, une probabilité de mutation de 1/n, des tournois de 3 individus et un individu élite.",
    "Overview": "Accueil",
    "Research Results": "Résultats expérimentaux",
    "Hill Climbing": "Recherche par ascension",
    "Simulated Annealing": "Recuit simulé",
    "Genetic Algorithm": "Algorithme génétique",
    "Dynamic Programming": "Programmation dynamique",
    "Local search that improves a candidate solution.": "Recherche locale par améliorations successives.",
    "Temperature-controlled search that can accept losses.": "La température règle la probabilité d’accepter une perte.",
    "Population search using selection and variation.": "Une population évolue par sélection, croisement et mutation.",
    "Exact reference based on item and capacity states.": "Calcul exact par sous-problèmes sur les objets et la capacité.",
    "Flip one choice at a time. Keep only improvements.": "Inversez un seul choix et ne gardez que les améliorations.",
    "Accept an occasional loss to escape a local optimum.": "Acceptez parfois une perte pour sortir d’un optimum local.",
    "Combine and mutate packings across generations.": "Faites évoluer les solutions par croisement et mutation.",
    "Find the exact optimum by solving smaller capacities.": "Calculez l’optimum à partir de sous-problèmes plus petits.",
    "Build a problem": "Créer un problème",
    "Explore algorithms": "Explorer les algorithmes",
    "Compare strategies": "Comparer les méthodes",
    "Limited space.": "Espace limité.",
    "Maximum value.": "Valeur maximale.",
    "0–1 Knapsack &nbsp; / &nbsp; Interactive lab": "Sac à dos 0–1 &nbsp; / &nbsp; Laboratoire interactif",
    "Each item goes in once or stays out. Which combination gives the highest value without exceeding the weight limit?": "Chaque objet est pris une seule fois ou laissé de côté. Quel choix maximise la valeur sans dépasser la capacité du sac ?",
    "From the final study": "Résultats de l’étude",
    "Across 36 problems, <b>Simulated Annealing</b> finished <b>{:.2f}%</b> below the optimum on average.": "Sur 36 instances, le <b>recuit simulé</b> présente un écart moyen de <b>{:.2f} %</b> à l’optimum.",
    "Classroom example. Items one and two fill capacity five and give value eight.": "Exemple du cours. Les objets 1 et 2 remplissent le sac de capacité 5 pour une valeur de 8.",
    "EXAMPLE · V = 8": "EXEMPLE · V = 8",
    "W 2 · V 3": "P 2 · V 3",
    "W 3 · V 5": "P 3 · V 5",
    "CAPACITY 5 / 5": "CAPACITÉ 5 / 5",
    "Exact · hand enumeration": "Optimum exact · énumération manuelle",
    "Exact · Dynamic Programming": "Optimum exact · programmation dynamique",
    "Heuristic": "Heuristique",
    "Feasible manual packing": "Solution manuelle réalisable",
    "Active problem": "Problème actif",
    "Best known value": "Meilleure valeur connue",
    "Total available value": "Valeur totale disponible",
    "value": "valeur",
    "Selected": "Retenu",
    "Available": "Disponible",
    "Pending": "En attente",
    "Interface check failed": "Échec de la vérification",
    "Weight": "Poids",
    "Value": "Valeur",
    "Value / weight": "Valeur / poids",
    "Item": "Objet",
    "Pack item {}": "Ajouter {}",
    "Remove item {}": "Retirer {}",
    "{} items · capacity {:,}": "{} objets · capacité {:,}",
    "1 item · capacity {:,}": "1 objet · capacité {:,}",
    "Solver packing": "Solution calculée",
    "Random instance · seed": "Instance aléatoire · graine",
    "Custom problem": "Problème personnalisé",
    "Classroom example": "Exemple du cours",
    "Tight capacity": "Capacité restreinte",
    "Relaxed capacity": "Capacité élargie",
    "Hand-checkable optimum": "Optimum vérifiable à la main",
    "Larger random instance": "Grande instance aléatoire",
    "Correlated weights and values": "Poids et valeurs corrélés",
    "Single-move local optimum": "Optimum local en un mouvement",
    "Three items and capacity 5. Items 1 and 2 give the hand-checked optimum of 8.": "Trois objets et une capacité de 5. Les objets 1 et 2 donnent l’optimum de 8, vérifié à la main.",
    "Scarce capacity makes many additions infeasible. Compare with Relaxed capacity, which uses the same items.": "De nombreux ajouts dépassent la capacité. Comparez avec le scénario « Capacité élargie » qui reprend les mêmes objets.",
    "Every item fits together. Since all values are positive, selecting all items is optimal.": "Tous les objets tiennent ensemble dans le sac. Leurs valeurs étant positives, les prendre tous est optimal.",
    "Items 1 and 4 give value 11. Three items weigh at least 9, so checking singles and pairs verifies the optimum.": "Les objets 1 et 4 valent 11. Trois objets pèsent au moins 9. Il suffit donc d’examiner chaque objet et chaque paire pour vérifier l’optimum.",
    "Ninety reproducible items from seed 2026. The item set is large enough to make manual search impractical.": "La graine 2026 génère 90 objets. Le nombre de combinaisons rend une recherche manuelle impraticable.",
    "Heavier items tend to be worth more. Similar value-to-weight ratios make the discrete combinations important.": "Les objets les plus lourds ont tendance à valoir davantage. Les rapports valeur/poids étant proches, le choix des combinaisons devient déterminant.",
    "Selecting items 1 and 2 gives 12. Every feasible flip or one-for-one swap lowers value, but item 3 alone gives 15.": "Les objets 1 et 2 valent 12. Toute inversion ou tout échange réalisable réduit cette valeur, alors que l’objet 3 seul vaut 15.",
    "Can a single flip escape item 3?": "Peut-on améliorer le choix de l’objet 3 en inversant un seul bit ?",
    "Which search rejects the most proposals?": "Quelle méthode rejette le plus de candidats ?",
    "How quickly does each method pack every item?": "En combien d’évaluations chaque méthode retient-elle tous les objets ?",
    "Can the search recover the best pair?": "La recherche trouve-t-elle la meilleure paire ?",
    "What does a fixed budget buy at scale?": "Que permet un budget fixe sur une grande instance ?",
    "Can search distinguish similar value densities?": "Comment départager des rapports valeur/poids proches ?",
    "Can annealing leave the two-item trap?": "Le recuit peut-il sortir du piège des deux objets ?",
    "● Active": "● Actif",
    "of total weight": "du poids total",
    "Load {}": "Charger · {}",
    "Geometric": "Géométrique",
    "Linear": "Linéaire",
    "geometric": "géométrique",
    "linear": "linéaire",
    "Knapsack load": "Charge du sac",
    "Excess weight": "Excédent de poids",
    "weight": "poids",
    "items": "objets",
    "Empty": "Vide",
    "Overweight": "Surcharge",
    "Capacity limit": "Capacité maximale",
    "Load {} out of capacity {}": "Charge de {} pour une capacité de {}",
    "Selected value": "Valeur",
    "Remaining": "Reste",
    "Excess": "Excédent",
    "Utilization": "Remplissage",
    "Infeasible · selected weight exceeds capacity by {:,}.": "Solution non réalisable · dépassement de capacité de {:,}.",
    "Draw": "Tirage",
    "recorded draw": "tirage enregistré",
    "Accept below": "Accepté si tirage &lt;",
    "Reject at or above": "Rejeté si tirage ≥",
    "Acceptance cutoff": "Seuil d’acceptation",
    "Solver time": "Temps d’exécution",
    "Evaluations": "Évaluations",
    "Infeasible candidates": "Candidats non réalisables",
    "Final current value": "Dernière valeur",
    "Previous value": "Valeur précédente",
    "Candidate value": "Valeur candidate",
    "Current value": "Valeur actuelle",
    "Best value": "Meilleure valeur",
    "Previous": "Avant",
    "Candidate": "Proposition",
    "Current": "Valeur actuelle",
    "Best kept": "Meilleure valeur",
    "Flip": "Inversion",
    "Swap": "Échange",
    "Feasible": "Réalisable",
    "Infeasible": "Non réalisable",
    "Unavailable": "Indisponible",
    "Accepted improvement": "Amélioration acceptée",
    "Accepted tie": "Égalité acceptée",
    "Accepted loss": "Dégradation acceptée",
    "Rejected loss": "Dégradation rejetée",
    "The candidate fit and increased the current objective. Improvements are accepted.": "Le candidat est réalisable et améliore la valeur actuelle. Il est accepté.",
    "The candidate fit and kept the same objective. Ties are accepted.": "Le candidat est réalisable et conserve la même valeur. Il est accepté.",
    "The candidate lowered the objective. The recorded draw was below the acceptance probability.": "Malgré la perte, le tirage est inférieur au seuil d’acceptation. Le mouvement est accepté.",
    "The candidate lowered the objective. The recorded draw was at or above the acceptance probability.": "La valeur diminue. Le tirage atteint ou dépasse la probabilité d’acceptation, donc le mouvement est rejeté.",
    "The candidate exceeded capacity and was rejected before value scoring or an acceptance draw.": "Le candidat dépasse la capacité. Il est rejeté sans calcul de sa valeur ni tirage aléatoire.",
    "Evaluation": "Évaluation",
    "Move": "Mouvement",
    "Outcome": "Décision",
    "Feasibility": "Réalisabilité",
    "Candidate weight": "Poids du candidat",
    "Value change": "Variation de valeur",
    "Temperature": "Température",
    "Acceptance probability": "Probabilité d’acceptation",
    "Random draw": "Tirage aléatoire",
    "Recorded field": "Champ enregistré",
    "Used budget": "Budget utilisé",
    "Stop temperature": "Température d’arrêt",
    "This instance exceeds the {:,}-cell exact reference limit.": "Cette instance dépasse la limite de {:,} cellules du calcul exact.",
    "Replay records one event per evaluation, up to {:,} per run.": "Relecture disponible jusqu’à {:,} évaluations.",
    "Running {}…": "Exécution en cours · {}…",
    "{} · best value {:,}": "{} · meilleure valeur {:,}",
    "{:,} / {:,} evaluations · seed {}": "{:,} / {:,} évaluations · graine {}",
    "{} cooling · rate {:g} · initial {:g} · stop {:g}": "Refroidissement {} · taux {:g} · départ {:g} · arrêt {:g}",
    "Completed pair · budget {:,} · seed {}": "Essais terminés · budget {:,} · graine {}",
    "B − A best value · {:+,} on this instance and seed.": "Différence des meilleures valeurs (B − A) · {:+,} pour cette instance et cette graine.",
    "Dynamic Programming safeguard · {:,} cells exceeds the {:,}-cell limit.": "Calcul exact désactivé · {:,} cellules dépassent la limite de {:,}.",
    "Live run · budget {:,} · seed {}": "Essai interactif · budget {:,} · graine {}",
    "{} stopped after {:,} of {:,} evaluations.": "{} · arrêt après {:,} évaluations sur {:,}.",
    "Hand-checked classroom example": "Exemple vérifié à la main",
    "Convergence · {} optimum {:,}": "Convergence · {0} · optimum {1:,}",
    "Method": "Méthode",
    "Gap": "Écart",
    "Load": "Charge",
    "Time (ms)": "Temps (ms)",
    "Exact reference": "Référence exacte",
    "Problem items": "Nombre d’objets",
    "Selected items": "Objets retenus",
    "Infeasible evaluations": "Candidats non réalisables",
    "Budget": "Budget",
    "Capacity": "Capacité",
    "Utilization (%)": "Remplissage (%)",
    "Capacity used (%)": "Capacité utilisée (%)",
    "Gap (%)": "Écart (%)",
    "Seed": "Graine",
    "Optimum": "Optimum",
    "Optimality gap": "Écart à l’optimum",
    "Problem size": "Taille du problème",
    "Resources": "Ressources",
    "Mean gap (%)": "Écart moyen (%)",
    "Exact hits (%)": "Optimum atteint (%)",
    "Median ms": "Durée médiane (ms)",
    "Mean peak KiB": "Pic moyen (Kio)",
    "Mean share of optimum": "Qualité moyenne",
    "Mean gap to the exact optimum · lower is better": "Écart moyen à l’optimum (%)",
    "Median runtime (ms)": "Temps médian (ms)",
    "Mean peak allocation (KiB)": "Pic moyen (Kio)",
    "Number of items": "Nombre d’objets",
    "Target capacity / total item weight": "Capacité cible / poids total",
    "Cumulative evaluations": "Évaluations cumulées",
    "Objective value": "Valeur de la fonction objectif",
    "Exact optimum": "Optimum exact",
    "Acceptance curve": "Courbe d’acceptation",
    "Selected temperature": "Température choisie",
    "Temperature (log scale)": "Température (échelle logarithmique)",
    "Elapsed time (ms)": "Temps écoulé (ms)",
    "Evaluation %{x}<br>Best value %{y}<extra>%{fullData.name}</extra>": "Évaluation %{x}<br>Meilleure valeur %{y}<extra>%{fullData.name}</extra>",
    "Evaluation %{x}<br>Candidate weight %{customdata}<extra>%{y}</extra>": "Évaluation %{x}<br>Poids du candidat %{customdata}<extra>%{y}</extra>",
    "Temperature %{x:.3g}<br>Probability %{y:.2%}<extra></extra>": "Température %{x:.3g}<br>Probabilité %{y:.2%}<extra></extra>",
    "Selected T %{x:.3g}<br>Probability %{y:.2%}<extra></extra>": "Température choisie %{x:.3g}<br>Probabilité %{y:.2%}<extra></extra>",
    "Research results &nbsp; / &nbsp; Final study": "Résultats expérimentaux &nbsp; / &nbsp; Étude finale",
    "How close can search get?": "À quelle distance de l’optimum ?",
    "36 synthetic instances · 324 saved runs · 1,000 evaluations each · Dynamic Programming supplied every optimum.": "36 instances synthétiques · 324 exécutions de 1 000 évaluations · Optimum calculé par programmation dynamique.",
    "**Genetic Algorithm** reached the exact optimum most often ({:.2f}% of runs). **Simulated Annealing** matched it in {:.2f}% of runs and had smaller misses on average.": "L’**algorithme génétique** atteint le plus souvent l’optimum ({:.2f} % des exécutions). Le **recuit simulé** l’atteint dans {:.2f} % des cas, avec un écart moyen plus faible en cas d’échec.",
    "Download {}": "Télécharger · {}",
    "Final study unavailable.": "Étude finale indisponible.",
    "Implementation pending.": "Implémentation en attente.",
    "Temperature and rate must be finite.": "La température et le taux doivent être finis.",
    "Stopping temperature must be positive and at most the initial temperature.": "La température d’arrêt doit être positive et ne pas dépasser la température initiale.",
    "Cooling rate must be strictly between 0 and 1.": "Le taux de refroidissement doit être strictement compris entre 0 et 1.",
    "Choose a supported cooling schedule.": "Choisissez une loi de refroidissement proposée.",
    "Solver exceeded its evaluation budget.": "L’algorithme a dépassé son budget d’évaluations.",
    "Could not complete the run": "Échec de l’exécution",
    "Could not complete the experiment": "Échec de l’expérience",
    "The study files do not match the final protocol.": "Les fichiers ne correspondent pas au protocole final."
}
