# -*- coding: utf-8 -*-
"""
Created on Wed Oct 21 2026

@author: thomas
"""
from validation import *
from modification_reseau import *
from initialisation_jeu_de_trace import *
from fonction_objectif import *
from RJMCMC import *
import csv


if __name__=="__main__":
    
    
    ### Generer les traces GPS
    tkl.seed(110) #bloque l'aléatoire
    tracks = traces_random(nb=1, sinuosite=0.1)
    # Sous échantillonage
    tracks[0].resample(npts=30)

    # Bruitage 
    gps_tracks = bruitage(tracks, 3)

    ### Initialisation d'un premier réseau 
    tkl.seed(2)
    reseau = traces_random(nb=1, sinuosite=0.5)
    # Sous échantillonage
    reseau[0].resample(npts=12)



    ### Affichage
    plt.figure(figsize=(8, 6))

    # Affichage des traces
    for t in gps_tracks:
        plt.plot(t.getX(), t.getY(), linewidth=1, color='black')
    
    # Reseau par dessus
    for t in reseau:
        plt.plot(t.getX(), t.getY(), linewidth=3, color='blue')



    ### RJMCMC
    actions = [deplacer_vertex_prox]
    
    solution = RJMCMC_reseau_traces(r0=reseau, traces=gps_tracks, perturbations=actions, objectif=objectif, arret=2000, plot=True, print_infos=True)
    print("Score initial : ", objectif(reseau=reseau, gps_tracks=gps_tracks, print_infos=True))
    print("Score solution : ", objectif(reseau=solution, gps_tracks=gps_tracks, print_infos=True))


    ### EVALUATION DU RESEAU FINAL
    
    resultats = evaluation_reseau(
    solution,
    tracks,
    pas=0.3,
    tolerance=2,
    plot_forme=True
    )
    
    
    ### Affichage solution
    
    for s in solution:
        plt.plot(
            s.getX(),
            s.getY(),
            linewidth=2,
            color='red'
        )
    
    # Affichage de la vérité terrain
    
    for t in tracks:
        plt.plot(
            t.getX(),
            t.getY(),
            linewidth=2,
            color='green',
            linestyle='--'
        )

    plt.show()
    # Affichage solution
    for s in solution:
        plt.plot(s.getX(), s.getY(), linewidth=2, color='red')
    plt.show()


    ### Evaluation du réseau final
    resultats = evaluation_reseau(
        solution=solution,
        tracks=tracks,
        pas=0.3,
        tolerance=2
    )
    


    ### Enregistrement des résultats
    
    # Calcul de la réduction de la RMSE
    if resultats["rmse_bidirectionnelle"] > 0:
        reduction = (
            1 - resultats["rmse_forme"]
            / resultats["rmse_bidirectionnelle"]
        ) * 100
    else:
        reduction = 0
    
    with open("resultats_evaluation.csv", "w", newline="", encoding="utf-8-sig") as fichier:
    
        writer = csv.writer(fichier, delimiter=";")
    
        writer.writerow(["Indicateur", "Métrique", "Valeur", "Unité"])
    
        # Paramètres de validation
        writer.writerow(["Paramètres", "Pas d'échantillonnage", 0.3, "m"])
        writer.writerow(["Paramètres", "Tolérance", 2, "m"])
    
        # Exactitude du positionnement
        writer.writerow(["Positionnement", "RMSE réseau -> référence", round(resultats["rmse_RG"], 3), "m"])
        writer.writerow(["Positionnement", "RMSE référence -> réseau", round(resultats["rmse_GR"], 3), "m"])
        writer.writerow(["Positionnement", "RMSE bidirectionnelle", round(resultats["rmse_bidirectionnelle"], 3), "m"])
        writer.writerow(["Positionnement", "Distance de Hausdorff", round(resultats["hausdorff"], 3), "m"])
        writer.writerow(["Positionnement", "Distance moyenne R -> G", round(resultats["distance_moyenne_RG"], 3), "m"])
        writer.writerow(["Positionnement", "Distance moyenne G -> R", round(resultats["distance_moyenne_GR"], 3), "m"])
        writer.writerow(["Positionnement", "Distance moyenne globale", round(resultats["distance_moyenne"], 3), "m"])
    
        # Respect de la forme
        writer.writerow(["Forme", "RMSE avant recalage", round(resultats["rmse_bidirectionnelle"], 3), "m"])
        writer.writerow(["Forme", "RMSE minimale après roto-translation", round(resultats["rmse_forme"], 3), "m"])
        writer.writerow(["Forme", "Rotation optimale", round(resultats["rotation"], 3), "°"])
        writer.writerow(["Forme", "Translation optimale X", round(resultats["translation_x"], 3), "m"])
        writer.writerow(["Forme", "Translation optimale Y", round(resultats["translation_y"], 3), "m"])
        writer.writerow(["Forme", "Réduction de la RMSE", round(reduction, 2), "%"])
    
        # Qualité de reconstruction
        writer.writerow(["Reconstruction", "Taux de couverture", round(resultats["couverture"], 2), "%"])
        writer.writerow(["Reconstruction", "Taux de précision", round(resultats["precision"], 2), "%"])
        writer.writerow(["Reconstruction", "F1-score", round(resultats["f1"], 2), "%"])
    
        # Respect des longueurs
        writer.writerow(["Longueur", "Longueur de référence", round(resultats["longueur_reference"], 2), "m"])
        writer.writerow(["Longueur", "Longueur reconstruite", round(resultats["longueur_solution"], 2), "m"])
        writer.writerow(["Longueur", "Erreur relative de longueur", round(resultats["erreur_longueur"], 2), "%"])
    
