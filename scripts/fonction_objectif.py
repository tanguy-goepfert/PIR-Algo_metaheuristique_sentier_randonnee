import math
import statistics
import numpy as np
import time
import tracklib as trk
import scipy.signal
from shapely.geometry import LineString
from initialisation_jeu_de_trace import *
from modification_reseau import *



def cost_haussdorf_2(traces, arcs):
    for trace in traces:
        semi_haussdorf = 0
        pq = [None, None]
        for p in trace:
            dmin = 1e300
            for arc in arcs:
                for q in arc:
                    d = (p.position.E-q.position.E)**2 + (p.position.N-q.position.N)**2
                    if d < dmin:
                        qmin = q
                        dmin = d
            if dmin > semi_haussdorf: # On prend le max des dmin
                pq = [p, qmin]
                semi_haussdorf = dmin
    plt.plot([pq[0].position.E, pq[1].position.E], [pq[0].position.N, pq[1].position.N], 'b--', linewidth=0.5)
    # print("ici ",semi_haussdorf)
    return semi_haussdorf

def distance_hausdorff(trace, arc):
    """
    Calcule la distance de Hausdorff discrète entre deux lignes (ensembles de points)
    """
    # Passage des Tracks en lignes
    ligne_trace = []
    ligne_arc = []
    liste_coords_trace = trace.getCoord()
    liste_coords_arc = arc.getCoord()
    for coords in liste_coords_trace :
        ligne_trace.append([coords.getX(), coords.getY(), coords.getZ()])
    for coords in liste_coords_arc :
        ligne_arc.append([coords.getX(), coords.getY(), coords.getZ()])
    ligne_trace = np.array(ligne_trace)
    ligne_arc = np.array(ligne_arc)

    # Calcul de la matrice des distances euclidiennes entre chaque point de ligne_trace et ligne_arc
    # ligne_trace: shape (N, D), ligne_arc: shape (M, D) (D -> dimension : 2 ou 3)

    diff = ligne_trace[:, np.newaxis, :] - ligne_arc[np.newaxis, :, :]
    dist_matrix = np.linalg.norm(diff, axis=-1)

    # # Pour chaque point de ligne_trace, la plus petite distance vers ligne_arc
    H12 = np.min(dist_matrix, axis=1)
    # Pour chaque point de ligne_arc, la plus petite distance vers ligne_trace
    H21 = np.min(dist_matrix, axis=0)

    # La somme des maximums de ces minimums
    # print("LA ", np.max(H12))
    return np.max(H12) + np.max(H21)

def distance_moyenne(trace1, trace2):
    """
    Calcule la distance de Hausdorff discrète entre deux lignes (ensembles de points)
    """
    # Passage des Tracks en lignes
    ligne1 = []
    ligne2 = []
    liste_coords_1 = trace1.getCoord()
    liste_coords_2 = trace2.getCoord()
    for coords in liste_coords_1 :
        ligne1.append([coords.getX(), coords.getY(), coords.getZ()])
    for coords in liste_coords_2 :
        ligne2.append([coords.getX(), coords.getY(), coords.getZ()])
    ligne1 = np.array(ligne1)
    ligne2 = np.array(ligne2)

    # Calcul de la matrice des distances euclidiennes entre chaque point de ligne1 et ligne2
    # ligne1: shape (N, D), ligne2: shape (M, D) (D -> dimension : 2 ou 3)
    diff = ligne1[:, np.newaxis, :] - ligne2[np.newaxis, :, :]
    dist_matrix = np.linalg.norm(diff, axis=-1)

    # Pour chaque point de ligne1, la moyenne des distances vers ligne2
    d = np.mean(dist_matrix)
    return d

def autointersection(arc) :
    """
    Test si un arc s'autointersecte. True si auto intersection, False sinon
    """

    liste = []
    for i in range(len(arc)) :
        obs = arc.getObs(i)
        pos = (obs.position.getX(), obs.position.getY())
        liste.append(pos)

    poly = LineString(liste)
    intersection = not poly.is_simple
    #if intersection : print("Intersection : ", intersection)
        
    return intersection

def point2vec(point1, point2):
    x = point2[0]-point1[0]
    y = point2[1]-point1[1]
    return (x,y)

def produit_scalaire(u,v):
    return u[0] * v[0] + u[1] * v[1]

def angle_deviation_moyen(arc):
    """
    Calcule l'angle de déviation moyen en degres entre les segments d'une ligne.
    """
    liste = []
    for i in range(len(arc)-1) :
        if i == 0 :
            continue
        # i = 1
        pos_i = (arc.getObs(i).position.getX(), arc.getObs(i).position.getY())
        pos_i_moins1 = (arc.getObs(i-1).position.getX(), arc.getObs(i-1).position.getY())
        pos_i_plus1 = (arc.getObs(i+1).position.getX(), arc.getObs(i+1).position.getY())
        vec_u = point2vec(pos_i_moins1, pos_i)
        vec_v = point2vec(pos_i, pos_i_plus1)
        norme_u = np.linalg.norm(vec_u)
        norme_v = np.linalg.norm(vec_v)
        if norme_u == 0 or norme_v == 0: # Division par 0, deux points se superposent
            continue
        # Calcul de l'angle
        cos_theta = produit_scalaire(vec_u, vec_v) / (norme_u * norme_v)
        theta = np.arccos(np.clip(cos_theta, -1.0, 1.0)) # Protection en cas d'arrondi
        
        # if theta > np.pi / 4 : # Pénaliser les angles supérieurs à 90 degres.
        #     theta *= 10

        if theta < np.pi / 4 : # Pénaliser les angles supérieurs à 90 degres.
            theta = 0
        #print(round(theta, 3))
        liste.append(theta)

    return np.mean(liste)*180/np.pi
        
def carte_chaleur(gps_tracks,reseau,resolution=5):
    margin = 0
    resolution = (resolution,resolution) #5m par defaut
    raster_tracks = trk.Raster(bbox=gps_tracks.bbox() + reseau.bbox() #bbox contenant les deux bbox
                               , resolution=resolution, margin=margin,
                        align=trk.BBOX_ALIGN_CENTER)
    
    #compte les traces sur chaque pixel
    heatMap_tracks = raster_tracks.addAFMap("uid")
    heatMap_tracks.addCountDistinct()
    #ajout d'id sur les traces
    cpt = 1
    for trace in gps_tracks:
        trace.uid = cpt
        cpt += 1

    trk.summarize(gps_tracks, raster_tracks) #rasterise les gps_tracks
    #recupere les valeurs
    grille_tracks = heatMap_tracks['count_distinct'].getGrid().values
    #construcion de la grille des maximum locaux
    grille_max=np.zeros((len(grille_tracks),len(grille_tracks[0]))) 
    local_max = scipy.signal.argrelextrema(grille_tracks,np.greater)
    for i in range(len(local_max[0])):
        grille_max[local_max[0][i]][local_max[1][i]]=1
    
    ### on genere le raster du reseau pour comparer
    raster_reseau = trk.Raster(bbox=gps_tracks.bbox() + reseau.bbox() #on garde la meme bbox
                               , resolution=resolution, margin=margin,
                        align=trk.BBOX_ALIGN_CENTER)
    
    #compte les traces sur chaque pixel
    heatMap_reseau = raster_reseau.addAFMap("uid")
    heatMap_reseau.addCountDistinct()
    #ajout d'id sur les traces
    cpt = 1
    for trace in reseau:
        trace.uid = cpt
        cpt += 1

    trk.summarize(reseau, raster_reseau) #rasterise le reseau
    grille_reseau=heatMap_reseau['count_distinct'].getGrid().values
    
    #on compare le raster du reseau et les max locaux de la carte de chaleur
    resultat = np.count_nonzero((grille_reseau > 0) * grille_max)
    
    return -resultat #si on a des matchs le cout diminue

def objectif(gps_tracks, reseau, print_infos=False) :
    """
    distance de hausdorf entre chaque arc et sa trace la plus "proche".
    return : moyenne des couts de chaque arc
    """
    n = len(gps_tracks)
    m = len(reseau)
    # print("Nombre de comparaisons :", n*m)


    # Distance de Hausdorff
    H = []
    for i in range(n): # Pour chaque trace du réseau
        H_i = []
        trace_i = gps_tracks.getTrack(i)


        for j in range(m): # Distance avec chaque arc
            arc_j = reseau.getTrack(j)
            
            # Calcul de la distance de hausdorf
            H12_21 = distance_hausdorff(trace_i, arc_j)
            H_i.append(H12_21)

        # On garde la distance de Hausdorf min
        H_i_min = min(H_i)
        H.append(H_i_min)

    cout_H = np.mean(H)
    #cout_H = cost_haussdorf_2(gps_tracks, reseau)

    ### Distance moyenne 
    M = []
    for i in range(n): # Pour chaque trace
        trace_i = gps_tracks.getTrack(i)
        M_i = []

        for j in range(m): # Distance avec chaque arc
            arc_j = reseau.getTrack(j)

            # Calcul de la distance moyenne
            dM = distance_moyenne(trace_i, arc_j)
            M_i.append(dM)
        # On garde la distance de Hausdorf min : seulement la distance moyenne avec l'arc le plus proche
        M_i_min = min(M_i)
        M.append(M_i_min)
        
    cout_M = np.mean(M)

     
    ### Intersection
    couts_I = 0
    for j in range(m): # Pour chaque arc
        arc_j = reseau.getTrack(j)
        if autointersection(arc_j): # Autointersections
            couts_I += 10000000
        for k in range(j): # Si l'arc intersecte un des arcs précédemment traités :
            arc_k = reseau.getTrack(k)
            if tkl.util.intersects(arc_j, arc_k): # Intersections avec d'autres arcs
                couts_I += 10

    
    ### Déviation
    cout_D = 0
    for j in range(m): # Pour chaque arc
        arc_j = reseau.getTrack(j)
        D_j = angle_deviation_moyen(arc_j)
        cout_D += D_j
    
    
    cout = cout_H  + couts_I + cout_M + cout_D*0.5
    # A faire : faire des moyennes de moyennes et non des sommes de moyennes.

    # Pour débugger
    if print_infos :
        print("H: ",cout_H, "I: ", couts_I, "M: ", cout_M, "D: ", cout_D)
    
    return cout









if __name__ == "__main__" :

    # ----------------------------------------------------------
    # Generer les traces
    # ----------------------------------------------------------

    tkl.seed(110) #bloque l'aléatoire
    tracks = traces_random(nb=1, sinuosite=0.1)

    print("Result : ", angle_deviation_moyen(tracks[0]))


    # # ----------------------------------------------------------
    # # Bruitage 
    # # ----------------------------------------------------------

    # gps_tracks = bruitage(tracks, 1)


    # # ----------------------------------------------------------
    # # Generer le réseau
    # # ----------------------------------------------------------

    # # reseau = random_tirage_track(gps_tracks, nbre_arcs=2)
    # tkl.seed(2)
    # reseau = traces_random(nb=1, sinuosite=0.5)
    # # Sous échantillonage
    # reseau[0].resample(npts=15)

    # #angle_deviation_moyen(reseau[0])


    # # # Hausdorff prof :
    plt.figure(figsize=(8, 6))
    # # cost_haussdorf_2(gps_tracks, reseau)





    # ----------------------------------------------------------
    # Affichage
    # ----------------------------------------------------------

    

    # Affichage des traces
    
    for t in tracks:
        plt.plot(t.getX(), t.getY(), linewidth=1, color='black')
    
    # # Reseau par dessus
    # for t in reseau:
    #     plt.plot(t.getX(), t.getY(), linewidth=2, color='blue')

    
    # # # -----------------------------------------------------------
    # # # Fonction objectif
    # # # -----------------------------------------------------------
    
    # print("resultat obj ", objectif(reseau, gps_tracks))

    # plt.axis('equal')   # ajuste les limites pour avoir la même échelle
    plt.show()

