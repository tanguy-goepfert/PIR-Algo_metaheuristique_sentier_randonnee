# -*- coding: utf-8 -*-
"""
Created on Wed Oct 21 2026

@author: thomas
"""
from modification_reseau import *
from initialisation_jeu_de_trace import *
from fonction_objectif import *
from RJMCMC import *



if __name__=="__main__":
    
    
    ### Generer les traces GPS
    tkl.seed(110) #bloque l'aléatoire 110
    tracks = traces_random(nb=1, sinuosite=0.1) # Vérité terrain
    # Sous échantillonage
    tracks[0].resample(npts=30)

    # Bruitage 
    gps_tracks = bruitage(tracks, 1) # Données gps

    ### Initialisation d'un premier réseau 
    tkl.seed(2)#2
    reseau = traces_random(nb=1, sinuosite=0.5)
    # Sous échantillonage
    reseau[0].resample(npts=12)


    ### RJMCMC

    # Parametres
    actions = [deplacer_vertex_prox] # , ajouter_vertex, supprimer_vertex
    #prob_perturbations = [0.9, 0.05, 0.05]
    prob_perturbations = np.ones(len(actions))/len(actions) # Equiprobabilité

    params = {
        "arret":10000,
        "duree_palier":100, # 100 itérations par palliers
        "p0":0.5,
        "T_final":0.01
        }

    indices_actions=list(range(len(actions))) 
    


    # Calcul

    solution = RJMCMC_reseau_traces(r0=reseau, traces=gps_tracks, perturbations=actions, objectif=objectif, prob_perturbations=prob_perturbations, params=params, plot=True, print_infos=True)
    print("Score initial : ", objectif(reseau=reseau, gps_tracks=gps_tracks, print_infos=True))
    print("Score solution : ", objectif(reseau=solution, gps_tracks=gps_tracks, print_infos=True))



    ### Affichage solution
    plt.figure(figsize=(8, 6))

    # Affichage des traces
    for t in gps_tracks:
        plt.plot(t.getX(), t.getY(), linewidth=1, color='black')
    
    # Reseau init par dessus
    for t in reseau:
        plt.plot(t.getX(), t.getY(), linewidth=3, color='blue')

    for s in solution:
        plt.plot(s.getX(), s.getY(), linewidth=2, color='red')
    plt.show()


