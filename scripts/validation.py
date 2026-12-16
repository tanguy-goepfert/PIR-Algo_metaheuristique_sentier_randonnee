import numpy as np
import matplotlib.pyplot as plt

from shapely.geometry import LineString
from shapely.ops import unary_union
from shapely.affinity import rotate, translate
from scipy.optimize import minimize


def evaluation_reseau(solution, tracks, pas=0.3, tolerance=2,
                      plot_forme=True):

    # Conversion des Track en géométries Shapely
    R = unary_union([
        LineString(list(zip(t.getX(), t.getY())))
        for t in solution
    ])

    G = unary_union([
        LineString(list(zip(t.getX(), t.getY())))
        for t in tracks
    ])

    # Échantillonnage régulier des lignes
    def echantillonner(geometrie):

        points = []

        if geometrie.geom_type == "LineString":
            lignes = [geometrie]
        else:
            lignes = list(geometrie.geoms)

        for ligne in lignes:

            n = max(2, int(np.ceil(ligne.length / pas)) + 1)

            for distance in np.linspace(0, ligne.length, n):
                points.append(ligne.interpolate(distance))

        return points

    # Fonction de calcul des distances dans les deux sens
    def calcul_distances(R, G):

        points_R = echantillonner(R)
        points_G = echantillonner(G)

        distances_RG = np.array([
            p.distance(G) for p in points_R
        ])

        distances_GR = np.array([
            p.distance(R) for p in points_G
        ])

        return distances_RG, distances_GR

    distances_RG, distances_GR = calcul_distances(R, G)

    # 1. RMSE réseau -> vérité terrain
    rmse_RG = np.sqrt(np.mean(distances_RG**2))

    # 2. RMSE vérité terrain -> réseau
    rmse_GR = np.sqrt(np.mean(distances_GR**2))

    # 3. RMSE bidirectionnelle
    rmse_bidir = (rmse_RG + rmse_GR) / 2

    # 4. Distance de Hausdorff échantillonnée
    hausdorff = max(
        np.max(distances_RG),
        np.max(distances_GR)
    )

    # 5. Distance moyenne bidirectionnelle
    moyenne_RG = np.mean(distances_RG)
    moyenne_GR = np.mean(distances_GR)

    distance_moyenne = (moyenne_RG + moyenne_GR) / 2

    # 6. Taux de couverture
    couverture = (
        G.intersection(R.buffer(tolerance)).length
        / G.length
    ) * 100

    # 7. Taux de précision
    precision = (
        R.intersection(G.buffer(tolerance)).length
        / R.length
    ) * 100

    # 8. F1-score géométrique
    if precision + couverture > 0:
        f1 = (
            2 * precision * couverture
            / (precision + couverture)
        )
    else:
        f1 = 0

    # 9. Comparaison des longueurs
    longueur_R = R.length
    longueur_G = G.length

    erreur_longueur = (
        abs(longueur_R - longueur_G)
        / longueur_G
    ) * 100

    # ========================================================
    # 10. EVALUATION DU RESPECT DE LA FORME
    # ========================================================

    # Centre du réseau final
    centre_R = R.centroid

    # Centre de la vérité terrain
    centre_G = G.centroid

    # Translation initiale pour rapprocher les deux centres
    tx_initial = centre_G.x - centre_R.x
    ty_initial = centre_G.y - centre_R.y

    # Application d'une roto-translation
    def roto_translation(parametres):

        theta, tx, ty = parametres

        # Rotation autour du centre du réseau
        R_transforme = rotate(
            R,
            theta,
            origin=(centre_R.x, centre_R.y),
            use_radians=False
        )

        # Translation selon X et Y
        R_transforme = translate(
            R_transforme,
            xoff=tx,
            yoff=ty
        )

        return R_transforme

    # Fonction objectif : RMSE bidirectionnelle
    def objectif_forme(parametres):

        R_transforme = roto_translation(parametres)

        d_RG, d_GR = calcul_distances(R_transforme, G)

        rmse1 = np.sqrt(np.mean(d_RG**2))
        rmse2 = np.sqrt(np.mean(d_GR**2))

        return (rmse1 + rmse2) / 2

    # La transformation identité constitue la solution initiale
    meilleurs_parametres = np.array([0.0, 0.0, 0.0])
    meilleure_rmse = rmse_bidir

    # Plusieurs angles initiaux pour limiter les minima locaux
    for angle_initial in np.arange(0, 360, 45):

        resultat = minimize(
            objectif_forme,
            x0=[
                angle_initial,
                tx_initial,
                ty_initial
            ],
            method="Powell",
            options={
                "maxiter": 200,
                "xtol": 1e-4,
                "ftol": 1e-6
            }
        )

        if np.isfinite(resultat.fun) and resultat.fun < meilleure_rmse:

            meilleure_rmse = resultat.fun
            meilleurs_parametres = resultat.x

    # Paramètres optimaux
    theta_opt, tx_opt, ty_opt = meilleurs_parametres

    # Normalisation de l'angle entre -180 et 180 degrés
    theta_opt = (theta_opt + 180) % 360 - 180

    # Réseau final après recalage
    R_recale = roto_translation([
        theta_opt,
        tx_opt,
        ty_opt
    ])

    # Calcul des distances après recalage
    d_RG_forme, d_GR_forme = calcul_distances(R_recale, G)

    rmse_RG_forme = np.sqrt(np.mean(d_RG_forme**2))
    rmse_GR_forme = np.sqrt(np.mean(d_GR_forme**2))

    # Indicateur de respect de la forme
    rmse_forme = (rmse_RG_forme + rmse_GR_forme) / 2

    # ========================================================
    # AFFICHAGE DES RESULTATS
    # ========================================================

    print("\n" + "=" * 60)
    print("EVALUATION DU RESEAU FINAL")
    print("=" * 60)

    print(f"Pas d'échantillonnage : {pas} m")
    print(f"Tolérance : {tolerance} m")

    print("\n--- EXACTITUDE DU POSITIONNEMENT ---")

    print(f"RMSE réseau -> référence : {rmse_RG:.3f} m")
    print(f"RMSE référence -> réseau : {rmse_GR:.3f} m")
    print(f"RMSE bidirectionnelle    : {rmse_bidir:.3f} m")
    print(f"Distance de Hausdorff    : {hausdorff:.3f} m")

    print(f"Distance moyenne R -> G  : {moyenne_RG:.3f} m")
    print(f"Distance moyenne G -> R  : {moyenne_GR:.3f} m")
    print(f"Distance moyenne globale : {distance_moyenne:.3f} m")

    print("\n--- RESPECT DE LA FORME ---")

    print(f"RMSE avant recalage : {rmse_bidir:.3f} m")
    print(f"RMSE minimale après roto-translation : {rmse_forme:.3f} m")
    
    print(f"Rotation optimale      : {theta_opt:.3f} degrés")
    print(f"Translation optimale X : {tx_opt:.3f} m")
    print(f"Translation optimale Y : {ty_opt:.3f} m")
    if rmse_bidir > 0:
        reduction = (1 - rmse_forme / rmse_bidir) * 100
    else:
        reduction = 0
    
    print(f"Réduction de la RMSE : {reduction:.2f} %")

    print("\n--- QUALITE DE RECONSTRUCTION ---")

    print(f"Taux de couverture : {couverture:.2f} %")
    print(f"Taux de précision  : {precision:.2f} %")
    print(f"F1-score           : {f1:.2f} %")

    print("\n--- LONGUEUR DU RESEAU ---")

    print(f"Longueur de référence : {longueur_G:.2f} m")
    print(f"Longueur reconstruite : {longueur_R:.2f} m")
    print(f"Erreur de longueur    : {erreur_longueur:.2f} %")

    print("=" * 60)

    # ========================================================
    # VISUALISATION AVANT ET APRES RECALAGE
    # ========================================================

    if plot_forme:

        def afficher_geometrie(geometrie, couleur, label):

            if geometrie.geom_type == "LineString":
                lignes = [geometrie]
            else:
                lignes = list(geometrie.geoms)

            for i, ligne in enumerate(lignes):

                x, y = ligne.xy

                plt.plot(
                    x, y,
                    color=couleur,
                    linewidth=2,
                    label=label if i == 0 else None
                )

        plt.figure(figsize=(14, 6))

        # Avant recalage
        plt.subplot(1, 2, 1)

        afficher_geometrie(G, "black", "Vérité terrain")
        afficher_geometrie(R, "red", "Réseau final")

        plt.title(f"Avant recalage - RMSE : {rmse_bidir:.3f} m")
        plt.axis("equal")
        plt.legend()
        plt.grid()

        # Après recalage
        plt.subplot(1, 2, 2)

        afficher_geometrie(G, "black", "Vérité terrain")
        afficher_geometrie(R_recale, "blue", "Réseau recalé")

        plt.title(f"Après recalage - RMSE : {rmse_forme:.3f} m")
        plt.axis("equal")
        plt.legend()
        plt.grid()

        plt.tight_layout()
        plt.show()

    # ========================================================
    # RETOUR DES METRIQUES
    # ========================================================

    return {
        "rmse_RG": rmse_RG,
        "rmse_GR": rmse_GR,
        "rmse_bidirectionnelle": rmse_bidir,
        "hausdorff": hausdorff,
        "distance_moyenne_RG": moyenne_RG,
        "distance_moyenne_GR": moyenne_GR,
        "distance_moyenne": distance_moyenne,
        "rmse_forme_RG": rmse_RG_forme,
        "rmse_forme_GR": rmse_GR_forme,
        "rmse_forme": rmse_forme,
        "rotation": theta_opt,
        "translation_x": tx_opt,
        "translation_y": ty_opt,
        "couverture": couverture,
        "precision": precision,
        "f1": f1,
        "longueur_reference": longueur_G,
        "longueur_solution": longueur_R,
        "erreur_longueur": erreur_longueur
    }
