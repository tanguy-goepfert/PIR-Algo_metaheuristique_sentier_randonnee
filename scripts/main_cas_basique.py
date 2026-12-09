# -*- coding: utf-8 -*-
"""
Created on Wed Oct 21 2026

@author: thomas
"""
from modification_reseau import *
from initialisation_jeu_de_trace import *
from fonction_objectif import *
from RJMCMC import *
from validation import *


if __name__=="__main__":
    
    
   

    
    ### Générer les traces GPS
    
    tkl.seed(110)
    tracks = traces_random(nb=1, sinuosite=0.1)  # Vérité terrain
    tracks[0].resample(npts=30)
    
    gps_tracks = bruitage(tracks, 3)  # Traces GPS bruitées
    
    
    ### Initialisation d'un premier réseau
    
    tkl.seed(2)
    reseau = traces_random(nb=1, sinuosite=0.5)
    reseau[0].resample(npts=12)
    
    
    ### Paramètres du RJMCMC
    
    actions = [deplacer_vertex_prox]
    # Pour ajouter d'autres actions plus tard :
    # actions = [deplacer_vertex_prox, ajouter_vertex, supprimer_vertex]
    
    prob_perturbations = np.ones(len(actions)) / len(actions)
    
    params = {
        "arret": 2000,
        "duree_palier": 100,
        "p0": 0.5,
        "T_final": 0.01
    }
    
    
    ### Calcul du réseau final
    
    solution = RJMCMC_reseau_traces(r0=reseau, traces=gps_tracks, perturbations=actions, objectif=objectif, params = params, plot=True, print_infos=True)
    
    print(
        "Score initial :",
        objectif(reseau=reseau, gps_tracks=gps_tracks, print_infos=True)
    )
    print(
        "Score solution :",
        objectif(reseau=solution, gps_tracks=gps_tracks, print_infos=True)
    )
    
    
    
    
    ### Évaluation du réseau final
    
    pas_echantillonnage = 0.3
    tolerance = 2
    
    resultats = evaluation_reseau(
        solution=solution,
        tracks=tracks,  # Vérité terrain, pas gps_tracks
        pas=pas_echantillonnage,
        tolerance=tolerance,
        plot_forme=True
    )
    
    
    ### Enregistrement des résultats
    
    if resultats["rmse_bidirectionnelle"] > 0:
        reduction = (
            1
            - resultats["rmse_forme"]
            / resultats["rmse_bidirectionnelle"]
        ) * 100
    else:
        reduction = 0
    
    