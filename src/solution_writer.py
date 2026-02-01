# src/solution_writer.py
# Ecriture des solutions dans des fichiers texte

def write_solution(solution, filename):
    """
    Ecrit la solution dans un fichier
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            # En-tete
            f.write(f"Cost: {solution.total_cost:.2f}\n")
            f.write(f"Transport: {solution.transport_cost:.2f}\n")
            f.write(f"Changeover: {solution.changeover_cost:.2f}\n")
            f.write(f"Num_Changeovers: {solution.num_changeovers}\n")
            f.write("\n")

            # Nombre de camions utilises
            num_trucks_used = len([t for t in solution.routes if solution.routes[t]])
            f.write(f"Trucks_Used: {num_trucks_used}\n")
            f.write("\n")

            # Pour chaque camion
            for truck_id in sorted(solution.routes.keys()):
                mini_routes = solution.routes[truck_id]

                if not mini_routes:
                    continue

                f.write(f"=== TRUCK {truck_id} ===\n")
                f.write(f"Capacity: {solution.instance.truck_capacities[truck_id]:.2f}\n")
                f.write(f"Mini-routes: {len(mini_routes)}\n")
                f.write("\n")

                # Pour chaque mini-route
                for idx, mr in enumerate(mini_routes):
                    f.write(f"  Mini-route {idx + 1}:\n")
                    f.write(f"    Product: {mr.product}\n")
                    f.write(f"    Depot: {mr.depot_idx}\n")
                    f.write(f"    Load: {mr.total_load:.2f}\n")

                    # Sequence de clients
                    customers_str = " -> ".join([str(c) for c in mr.customers])
                    f.write(f"    Route: {mr.depot_idx} -> {customers_str} -> {mr.depot_idx}\n")

                    # Quantites
                    quantities_list = [f"{c}:{mr.quantities[c]:.1f}"
                                       for c in mr.customers]
                    quantities_str = ", ".join(quantities_list)
                    f.write(f"    Quantities: {quantities_str}\n")

                    # Distance
                    dist = mr.calculate_distance(solution.instance.distances)
                    f.write(f"    Distance: {dist:.2f}\n")
                    f.write("\n")

        print(f"[OK] Solution ecrite : {filename}")

    except Exception as e:
        print(f"[X] ERREUR ecriture {filename}: {e}")