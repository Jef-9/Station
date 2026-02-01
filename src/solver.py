# src/solver.py
# Heuristique constructive pour generer une solution initiale

from collections import defaultdict

class MiniRoute:
    """Represente une mini-route (Loading -> Delivery -> Return)"""

    def __init__(self, product, depot_idx):
        self.product = product
        self.depot_idx = depot_idx
        self.customers = []  # Indices globaux des stations visitees
        self.quantities = {}  # quantities[station_global_idx] = quantite livree
        self.total_load = 0.0

    def add_customer(self, station_global_idx, quantity):
        """Ajoute un client a la mini-route"""
        self.customers.append(station_global_idx)
        self.quantities[station_global_idx] = quantity
        self.total_load += quantity

    def calculate_distance(self, distances):
        """Calcule la distance totale de cette mini-route"""
        if not self.customers:
            return 0.0

        dist = 0.0

        # Depot -> premier client
        dist += distances[self.depot_idx][self.customers[0]]

        # Entre clients
        for i in range(len(self.customers) - 1):
            dist += distances[self.customers[i]][self.customers[i + 1]]

        # Dernier client -> depot
        dist += distances[self.customers[-1]][self.depot_idx]

        return dist

class Solution:
    """Represente une solution complete au probleme"""

    def __init__(self, instance):
        self.instance = instance
        self.routes = defaultdict(list)  # routes[truck_id] = [MiniRoute, ...]
        self.total_cost = 0.0
        self.transport_cost = 0.0
        self.changeover_cost = 0.0
        self.num_changeovers = 0

    def evaluate(self):
        """Calcule le cout total de la solution"""
        self.transport_cost = 0.0
        self.changeover_cost = 0.0
        self.num_changeovers = 0

        for truck_id, mini_routes in self.routes.items():
            if not mini_routes:
                continue

            # Cout de transport
            for mr in mini_routes:
                self.transport_cost += mr.calculate_distance(self.instance.distances)

            # Cout de changeover
            products_sequence = [mr.product for mr in mini_routes]

            if len(products_sequence) > 0:
                # Calculer les changements de produit
                changes = 0

                # Changement initial si produit initial different du premier
                if self.instance.truck_initial_products[truck_id] != products_sequence[0]:
                    changes += 1

                # Changements entre mini-routes consecutives
                for i in range(len(products_sequence) - 1):
                    if products_sequence[i] != products_sequence[i + 1]:
                        changes += 1

                self.num_changeovers += changes

                # Cout de changeover (utiliser cout moyen de la matrice)
                avg_changeover_cost = sum(sum(row) for row in self.instance.changeover_costs) / \
                                      (len(self.instance.changeover_costs) ** 2)
                self.changeover_cost += changes * avg_changeover_cost

        self.total_cost = self.transport_cost + self.changeover_cost
        return self.total_cost

    def validate(self):
        """Verifie que la solution respecte toutes les contraintes"""
        errors = []

        # Verifier que toutes les demandes sont satisfaites
        satisfied = defaultdict(float)

        for truck_id, mini_routes in self.routes.items():
            for mr in mini_routes:
                for station_global_idx, qty in mr.quantities.items():
                    # Convertir l'indice global en indice local de station
                    station_local_idx = station_global_idx - \
                                        self.instance.num_garages - \
                                        self.instance.num_depots
                    satisfied[(station_local_idx, mr.product)] += qty

        for (station_idx, product), demand in self.instance.demands.items():
            delivered = satisfied.get((station_idx, product), 0)
            if abs(delivered - demand) > 0.01:
                errors.append(
                    f"Station {station_idx} Produit {product}: " +
                    f"demande={demand:.2f}, livre={delivered:.2f}"
                )

        # Verifier les capacites
        for truck_id, mini_routes in self.routes.items():
            capacity = self.instance.truck_capacities[truck_id]
            for mr in mini_routes:
                if mr.total_load > capacity + 0.01:
                    errors.append(
                        f"Camion {truck_id}: capacite={capacity:.2f}, " +
                        f"charge={mr.total_load:.2f}"
                    )

        if errors:
            print("[X] SOLUTION INVALIDE :")
            for err in errors[:10]:  # Afficher max 10 erreurs
                print(f"  - {err}")
            return False

        print("[OK] Solution valide")
        return True

def greedy_construction(instance):
    """
    Construction gloutonne d'une solution initiale
    Strategie : Plus proche voisin pour chaque produit
    """
    print("  Construction gloutonne...")

    solution = Solution(instance)

    # Demandes restantes a satisfaire
    unserved = {}
    for (station_idx, product), demand in instance.demands.items():
        if station_idx not in unserved:
            unserved[station_idx] = {}
        unserved[station_idx][product] = demand

    truck_id = 0

    # Pour chaque produit
    for product in range(instance.num_products):

        # Stations demandant ce produit
        stations_needing = [s for s in unserved
                            if product in unserved[s] and unserved[s][product] > 0]

        while stations_needing:
            # Choisir le premier depot
            depot_idx = instance.depot_indices[0]

            # Creer une nouvelle mini-route
            mini_route = MiniRoute(product, depot_idx)

            # Capacite du camion actuel
            current_truck_id = truck_id % instance.num_trucks
            capacity = instance.truck_capacities[current_truck_id]
            current_load = 0.0
            current_location = depot_idx

            # Construire la mini-route par plus proche voisin
            visited_in_this_route = set()

            max_customers_per_route = min(len(stations_needing), 10)
            customers_added = 0

            while stations_needing and current_load < capacity and \
                    customers_added < max_customers_per_route:

                # Trouver la station non servie la plus proche
                min_dist = float('inf')
                nearest_station = None

                for station_idx in stations_needing:
                    if station_idx in visited_in_this_route:
                        continue

                    # Indice global de la station
                    global_idx = instance.station_indices[station_idx]
                    dist = instance.distances[current_location][global_idx]

                    demand = unserved[station_idx][product]

                    # Verifier si on peut livrer cette station
                    if current_load + demand <= capacity + 0.01 and dist < min_dist:
                        min_dist = dist
                        nearest_station = station_idx

                if nearest_station is None:
                    break

                # Ajouter cette station a la mini-route
                demand = unserved[nearest_station][product]
                global_idx = instance.station_indices[nearest_station]

                mini_route.add_customer(global_idx, demand)
                current_load += demand
                current_location = global_idx
                visited_in_this_route.add(nearest_station)
                customers_added += 1

                # Marquer comme servie
                del unserved[nearest_station][product]
                if not unserved[nearest_station]:
                    del unserved[nearest_station]
                stations_needing.remove(nearest_station)

            # Ajouter la mini-route a la solution
            if mini_route.customers:
                solution.routes[current_truck_id].append(mini_route)
                truck_id += 1

    solution.evaluate()
    print(f"  Solution initiale : {len(solution.routes)} camions, " +
          f"cout = {solution.total_cost:.2f}")

    return solution