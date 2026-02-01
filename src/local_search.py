# src/local_search.py
# Amelioration locale par recherche 2-opt

def two_opt_improvement(solution, max_iterations=50):
    """
    Amelioration 2-opt : inverse des segments de route
    pour reduire les croisements
    """
    print("  Amelioration 2-opt...")

    improved = True
    iterations = 0

    initial_cost = solution.total_cost

    while improved and iterations < max_iterations:
        improved = False
        iterations += 1

        for truck_id, mini_routes in list(solution.routes.items()):
            for mr in mini_routes:
                customers = mr.customers

                if len(customers) < 4:
                    continue

                best_improvement = 0.0
                best_i, best_j = None, None

                # Tester toutes les paires de segments
                for i in range(len(customers) - 1):
                    for j in range(i + 2, len(customers)):

                        # Calculer le gain potentiel
                        improvement = calculate_2opt_gain(
                            solution.instance.distances,
                            customers, i, j,
                            mr.depot_idx
                        )

                        if improvement > best_improvement:
                            best_improvement = improvement
                            best_i, best_j = i, j

                # Appliquer la meilleure amelioration trouvee
                if best_improvement > 0.01:
                    customers = (customers[:best_i + 1] +
                                 customers[best_i + 1:best_j + 1][::-1] +
                                 customers[best_j + 1:])
                    mr.customers = customers
                    improved = True

    solution.evaluate()

    if initial_cost > 0:
        improvement_pct = ((initial_cost - solution.total_cost) / initial_cost) * 100
        print(f"  Amelioration : {improvement_pct:.2f}% ({iterations} iterations)")
    else:
        print(f"  Termine apres {iterations} iterations")

    return solution

def calculate_2opt_gain(distances, customers, i, j, depot_idx):
    """
    Calcule le gain d'un mouvement 2-opt
    """
    n = len(customers)

    # Trouver les voisins
    if i == 0:
        before_i = depot_idx
    else:
        before_i = customers[i - 1]

    node_i = customers[i]
    node_i1 = customers[i + 1]
    node_j = customers[j]

    if j == n - 1:
        after_j = depot_idx
    else:
        after_j = customers[j + 1]

    # Distance avant
    old_dist = distances[node_i][node_i1] + distances[node_j][after_j]

    # Distance apres
    new_dist = distances[node_i][node_j] + distances[node_i1][after_j]

    return old_dist - new_dist

def shake_solution(solution):
    """
    Perturbation aleatoire de la solution
    (pour eviter les optima locaux)
    """
    import random

    for truck_id, mini_routes in solution.routes.items():
        for mr in mini_routes:
            if len(mr.customers) >= 2 and random.random() < 0.3:
                # Echanger deux clients aleatoires
                i, j = random.sample(range(len(mr.customers)), 2)
                mr.customers[i], mr.customers[j] = mr.customers[j], mr.customers[i]

    solution.evaluate()
    return solution