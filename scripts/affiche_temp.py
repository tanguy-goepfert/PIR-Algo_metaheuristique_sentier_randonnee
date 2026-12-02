import numpy as np
import matplotlib.pyplot as plt

import numpy as np
import matplotlib.pyplot as plt

def affiche_temperature(T0=44.8, alpha=1.08, pallier=100, N=10000):

    i = np.arange(0, N + 1)
    T = T0 / alpha ** (i // pallier)

    plt.plot(i, T)
    plt.xlabel("i")
    plt.ylabel("T(i)")
    plt.title(f"T0={T0}, alpha={alpha}, pallier={pallier}, arret={N}")
    plt.grid(True)
    plt.show()

if __name__ == "__main__":
    affiche_temperature()