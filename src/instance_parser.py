# src/instance_parser.py
# Parser pour les fichiers d'instances MPVRP-CC au format .dat

import math

class Instance:
    """Represente une instance du probleme MPVRP-CC"""

    def __init__(self):
        self.num_trucks = 0
        self.num_products = 0
        self.num_garages = 0
        self.num_depots = 0
        self.num_stations = 0

        self.truck_capacities = []
        self.truck_garages = []
        self.truck_initial_products = []

        self.distances = []
        self.demands = {}  # demands[(station_idx, product)] = quantity
        self.changeover_costs = []  # Matrice des couts de changeover

        self.depot_coords = []
        self.station_coords = []
        self.garage_coords = []

        self.garage_indices = []
        self.depot_indices = []
        self.station_indices = []

def euclidean_distance(x1, y1, x2, y2):
    """Calcule la distance euclidienne entre deux points"""
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def parse_instance(filename):
    """
    Parse un fichier d'instance au format .dat
    Format attendu :
    - Ligne 1 : nb_produits nb_depots nb_garages nb_stations nb_camions
    - Lignes suivantes : Matrice couts changeover
    - Lignes camions : ID capacite garage produit_initial
    - Lignes depots : ID x y stock_p1 stock_p2 ...
    - Lignes stations : ID x y demand_p1 demand_p2 ...
    """
    instance = Instance()

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f.readlines()
                     if line.strip() and not line.startswith('#')]

        line_idx = 0

        # Ligne 1 : nb_produits nb_depots nb_garages nb_stations nb_camions
        params = list(map(int, lines[line_idx].split()))
        instance.num_products = params[0]
        instance.num_depots = params[1]
        instance.num_garages = params[2]
        instance.num_stations = params[3]
        instance.num_trucks = params[4]
        line_idx += 1

        # Matrice des couts de changeover
        instance.changeover_costs = []
        for i in range(instance.num_products):
            row = list(map(float, lines[line_idx].split()))
            instance.changeover_costs.append(row)
            line_idx += 1

        # Informations sur les camions
        trucks_data = {}
        for i in range(instance.num_trucks):
            parts = list(map(float, lines[line_idx].split()))
            truck_id = int(parts[0]) - 1  # Convertir en index 0-based
            capacity = parts[1]
            garage = int(parts[2]) - 1
            initial_product = int(parts[3]) - 1

            trucks_data[truck_id] = {
                'capacity': capacity,
                'garage': garage,
                'initial_product': initial_product
            }
            line_idx += 1

        # Reorganiser par ID de camion
        for truck_id in sorted(trucks_data.keys()):
            instance.truck_capacities.append(trucks_data[truck_id]['capacity'])
            instance.truck_garages.append(trucks_data[truck_id]['garage'])
            instance.truck_initial_products.append(trucks_data[truck_id]['initial_product'])

        # Depots
        instance.depot_coords = []
        for i in range(instance.num_depots):
            parts = list(map(float, lines[line_idx].split()))
            depot_id = int(parts[0])
            x, y = parts[1], parts[2]
            instance.depot_coords.append((x, y))
            line_idx += 1

        # Stations (clients)
        instance.station_coords = []
        for i in range(instance.num_stations):
            parts = list(map(float, lines[line_idx].split()))
            station_id = int(parts[0])
            x, y = parts[1], parts[2]

            # Demandes pour chaque produit
            demands = parts[3:]
            for p in range(instance.num_products):
                demand = demands[p] if p < len(demands) else 0
                if demand > 0:
                    instance.demands[(i, p)] = demand

            instance.station_coords.append((x, y))
            line_idx += 1

        # Coordonnees des garages (utiliser les depots)
        instance.garage_coords = instance.depot_coords[:instance.num_garages]

        # Construire la matrice des distances
        all_coords = instance.garage_coords + instance.depot_coords + instance.station_coords
        n = len(all_coords)
        instance.distances = [[0.0] * n for _ in range(n)]

        for i in range(n):
            for j in range(n):
                if i != j:
                    x1, y1 = all_coords[i]
                    x2, y2 = all_coords[j]
                    instance.distances[i][j] = euclidean_distance(x1, y1, x2, y2)

        # Indices
        offset = 0
        instance.garage_indices = list(range(offset, offset + instance.num_garages))
        offset += instance.num_garages

        instance.depot_indices = list(range(offset, offset + instance.num_depots))
        offset += instance.num_depots

        instance.station_indices = list(range(offset, offset + instance.num_stations))

        print(f" Instance chargee : {instance.num_trucks} camions, " +
              f"{instance.num_products} produits, {instance.num_stations} stations")

        return instance

    except Exception as e:
        print(f"[X] ERREUR lors du parsing de {filename}")
        print(f"  Ligne problematique : {line_idx}")
        print(f"  Erreur : {e}")
        import traceback
        traceback.print_exc()
        raise

def analyze_instance_format(filename):
    """Aide a comprendre le format d'un fichier"""
    print(f"\n{'='*60}")
    print(f"ANALYSE DU FICHIER : {filename}")
    print(f"{'='*60}")

    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    for i, line in enumerate(lines[:25]):
        print(f"Ligne {i:3d}: {line.strip()}")

    print(f"{'='*60}")
    print(f"Total de lignes : {len(lines)}")
    print(f"{'='*60}\n")