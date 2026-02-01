# src/main.py
# Point d'entree principal du solveur MPVRP-CC avec detection automatique du chemin

import os
import sys
import time
import csv
from pathlib import Path

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# DETECTION AUTOMATIQUE DU REPERTOIRE RACINE
script_dir = Path(__file__).parent  # Dossier src/
project_root = script_dir.parent    # Dossier racine du projet

# Changer vers le repertoire racine
os.chdir(project_root)

print(f"[INFO] Repertoire de travail : {os.getcwd()}\n")

from instance_parser import parse_instance
from solver import greedy_construction
from local_search import two_opt_improvement
from solution_writer import write_solution

def solve_instance(input_file, output_file, categorie='medium'):
    """
    Resout une instance complete

    Args:
        input_file: Chemin du fichier d'instance
        output_file: Chemin du fichier de solution
        categorie: 'small', 'medium' ou 'large'

    Returns:
        Dictionnaire avec les resultats ou None en cas d'erreur
    """
    print(f"\n{'='*70}")
    print(f"RESOLUTION : {os.path.basename(input_file)}")
    print(f"{'='*70}")

    start_time = time.time()

    # Parametres selon categorie
    parametres = {
        'large': {'max_iterations': 50},
        'medium': {'max_iterations': 30},
        'small': {'max_iterations': 20}
    }
    max_iter = parametres.get(categorie, {}).get('max_iterations', 30)

    # 1. Charger l'instance
    try:
        instance = parse_instance(input_file)
    except Exception as e:
        print(f"[X] Impossible de charger : {e}")
        import traceback
        traceback.print_exc()
        return None

    # 2. Construction initiale
    print("\nPhase 1 : Construction gloutonne")
    print("-" * 70)
    construction_start = time.time()

    try:
        solution = greedy_construction(instance)
        construction_time = time.time() - construction_start

        print(f"  Cout initial : {solution.total_cost:.2f}")
        print(f"    -> Transport  : {solution.transport_cost:.2f}")
        print(f"    -> Changeovers: {solution.changeover_cost:.2f} " +
              f"({solution.num_changeovers} changements)")
        print(f"  Temps : {construction_time:.2f}s")
    except Exception as e:
        print(f"[X] Erreur construction : {e}")
        import traceback
        traceback.print_exc()
        return None

    # 3. Amelioration locale
    print("\nPhase 2 : Amelioration 2-opt")
    print("-" * 70)
    improvement_start = time.time()

    try:
        solution = two_opt_improvement(solution, max_iterations=max_iter)
        improvement_time = time.time() - improvement_start

        print(f"  Cout final : {solution.total_cost:.2f}")
        print(f"    -> Transport  : {solution.transport_cost:.2f}")
        print(f"    -> Changeovers: {solution.changeover_cost:.2f} " +
              f"({solution.num_changeovers} changements)")
        print(f"  Temps : {improvement_time:.2f}s")
    except Exception as e:
        print(f"[!] Erreur amelioration (solution initiale conservee) : {e}")
        improvement_time = 0

    # 4. Validation
    print("\nValidation de la solution")
    print("-" * 70)
    is_valid = solution.validate()

    # 5. Ecriture de la solution
    if is_valid:
        try:
            write_solution(solution, output_file)
        except Exception as e:
            print(f"[!] Erreur ecriture : {e}")

    total_time = time.time() - start_time
    print(f"\n{'='*70}")
    print(f"[OK] TERMINE en {total_time:.2f}s")
    print(f"{'='*70}\n")

    return {
        'categorie': categorie,
        'instance': os.path.basename(input_file),
        'stations': instance.num_stations,
        'products': instance.num_products,
        'trucks_used': len(solution.routes),
        'total_cost': solution.total_cost,
        'transport_cost': solution.transport_cost,
        'changeover_cost': solution.changeover_cost,
        'num_changeovers': solution.num_changeovers,
        'time': total_time,
        'valid': is_valid
    }

def main():
    """
    Point d'entree principal - Resolution par categorie
    """
    print("\n" + "="*70)
    print(" "*20 + "SOLVEUR MPVRP-CC")
    print("="*70 + "\n")

    # Verification de la structure
    print("Verification de la structure des dossiers...")

    data_exists = Path("data").exists()
    print(f"  {'[OK]' if data_exists else '[X]'} data/")

    if data_exists:
        # Verifier les sous-dossiers
        has_subdirs = False
        for cat in ['small', 'medium', 'large']:
            cat_path = Path(f"data/{cat}")
            exists = cat_path.exists()
            print(f"  {'[OK]' if exists else '[X]'} data/{cat}/")
            if exists:
                has_subdirs = True
                files = list(cat_path.glob("*.dat"))
                print(f"       -> {len(files)} fichiers .dat")

        # Si pas de sous-dossiers, verifier data/ directement
        if not has_subdirs:
            print("\n[!] Les instances ne sont pas organisees par categorie")
            print("    Recherche dans data/ directement...")

            data_files = list(Path("data").glob("*.dat"))
            print(f"    Trouve : {len(data_files)} fichiers .dat\n")

            if data_files:
                print("[!] LANCEZ D'ABORD : python organiser_instances.py")
                print("    pour organiser les instances par categorie\n")
                input("Appuyez sur ENTREE pour quitter...")
                return
    else:
        print("\n[X] Le dossier data/ n'existe pas !")
        print("    Structure attendue :")
        print("      data/")
        print("        small/")
        print("        medium/")
        print("        large/\n")
        input("Appuyez sur ENTREE pour quitter...")
        return

    print()

    # Creer les dossiers necessaires
    Path("solutions").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)

    # Categories d'instances
    categories = ['small', 'medium', 'large']

    # Creer les sous-dossiers de solutions
    for cat_en in categories:
        Path(f"solutions/{cat_en}").mkdir(parents=True, exist_ok=True)

    # Resultats globaux
    tous_resultats = []

    # Traiter chaque categorie
    for categorie_en in categories:
        data_dir = Path(f"data/{categorie_en}")

        if not data_dir.exists():
            print(f"[!] Categorie '{categorie_en}' non trouvee, passage...\n")
            continue

        instance_files = sorted(data_dir.glob("*.dat"))

        if not instance_files:
            print(f"[!] Aucune instance dans '{categorie_en}/', passage...\n")
            continue

        print(f"\n{'='*70}")
        print(f"CATEGORIE : {categorie_en.upper()} ({len(instance_files)} instances)")
        print(f"{'='*70}")

        resultats_cat = []

        # Resoudre chaque instance de cette categorie
        for i, input_file in enumerate(instance_files, 1):
            print(f"\n[{i}/{len(instance_files)}]")

            output_file = f"solutions/{categorie_en}/{input_file.stem}_solution.txt"

            result = solve_instance(str(input_file), output_file, categorie_en)

            if result:
                resultats_cat.append(result)
                tous_resultats.append(result)

        # Sauvegarder CSV par categorie
        if resultats_cat:
            csv_cat = f"results/resultats_{categorie_en}.csv"

            try:
                with open(csv_cat, 'w', newline='', encoding='utf-8') as f:
                    fieldnames = ['instance', 'stations', 'products', 'trucks_used',
                                  'total_cost', 'transport_cost', 'changeover_cost',
                                  'num_changeovers', 'time', 'valid']
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(resultats_cat)

                print(f"\n[OK] Resultats sauvegardes : {csv_cat}")
            except Exception as e:
                print(f"[X] Erreur sauvegarde CSV : {e}")

    # Sauvegarder CSV global
    if tous_resultats:
        csv_global = "results/resultats_complet.csv"

        try:
            with open(csv_global, 'w', newline='', encoding='utf-8') as f:
                fieldnames = ['categorie', 'instance', 'stations', 'products',
                              'trucks_used', 'total_cost', 'transport_cost',
                              'changeover_cost', 'num_changeovers', 'time', 'valid']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(tous_resultats)

            # Afficher le resume final
            print(f"\n{'='*70}")
            print("RESUME GLOBAL")
            print(f"{'='*70}")
            print(f"{'Categorie':<12} {'Instances':<12} {'Cout moyen':<15} {'Temps moyen':<12}")
            print("-" * 70)

            for cat_en in categories:
                resultats_cat = [r for r in tous_resultats if r['categorie'] == cat_en]

                if resultats_cat:
                    nb_inst = len(resultats_cat)
                    cout_moy = sum(r['total_cost'] for r in resultats_cat) / nb_inst
                    temps_moy = sum(r['time'] for r in resultats_cat) / nb_inst

                    print(f"{cat_en:<12} {nb_inst:<12} {cout_moy:<15.2f} {temps_moy:<12.2f}s")

            # Moyenne generale
            if tous_resultats:
                print("-" * 70)
                nb_total = len(tous_resultats)
                cout_moy_total = sum(r['total_cost'] for r in tous_resultats) / nb_total
                temps_moy_total = sum(r['time'] for r in tous_resultats) / nb_total
                valides = sum(1 for r in tous_resultats if r['valid'])

                print(f"{'TOTAL':<12} {nb_total:<12} {cout_moy_total:<15.2f} {temps_moy_total:<12.2f}s")
                print(f"{'='*70}")
                print(f"Solutions valides : {valides}/{nb_total} ({(valides/nb_total)*100:.1f}%)")

            print(f"\n[OK] Resultats complets : {csv_global}")
            print(f"[OK] Solutions detaillees : solutions/small/, medium/, large/")

        except Exception as e:
            print(f"[X] Erreur creation CSV global : {e}")

    else:
        print("\n[!] Aucun resultat a sauvegarder")

    print("\n" + "="*70)
    print("TERMINE !")
    print("="*70 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[!] Interruption par l'utilisateur")
    except Exception as e:
        print(f"\n[X] ERREUR FATALE : {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\nAppuyez sur ENTREE pour fermer...")