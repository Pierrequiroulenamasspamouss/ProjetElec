"""
fourier.py - Analyse harmonique (FFT) et filtrage du courant déformé

Petit rappel sur les fonctions numpy.fft utilisées ici (pour que tout le monde s'y retrouve) :

- np.fft.rfft(signal) :
    Fait la FFT sur un signal réel (r = real). Comme le signal est réel, le spectre
    est symétrique donc elle ne renvoie que les fréquences positives, sous forme de
    nombres complexes (amplitude + phase).

- np.fft.rfftfreq(N, d=1/fs) :
    Donne les fréquences (en Hz) qui correspondent à chaque valeur renvoyée par rfft,
    en fonction du nombre de points N et de la période d'échantillonnage d = 1/fs.
    Avec 200 points à fs = 10 000 Hz, on a 1 période de 20 ms -> pas de 50 Hz (rang 1 = 50 Hz,
    rang 5 = 250 Hz, rang 7 = 350 Hz, etc.).

- np.abs(rfft(...)) * (2 / N) :
    Le module donne la taille de chaque harmonique, mais numpy normalise pas par N.
    On multiplie donc par 2/N pour retrouver la vraie amplitude en ampères (et on divise
    par 2 pour le rang 0 / composante continue, et le dernier point si N est pair).

- np.fft.irfft(spectre, n=N) :
    La FFT inverse : après avoir mis les rangs qu'on veut filtrer (5 et 7) à 0 dans le
    tableau complexe de rfft, irfft reconstruit le signal temporel filtré.
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, Tuple

from data import SIM_DIR # SIM_DIR = Path(__file__).resolve().parent

"""
Différences entre les fourier transforms : 


"""

def analyze_harmonics(signal: np.ndarray, sampling_rate: float) -> Tuple[np.ndarray, np.ndarray]:
    
    """Code inspiré d'exemples sur Internet d'analyse d'harmonique et amplitudes"""
    
    """Calcule le spectre (fréquences et amplitudes) par FFT."""
    values = np.asarray(signal, dtype=float)
    frequencies = np.fft.rfftfreq(values.size, d=1.0 / sampling_rate) # LA FAST FOURIER TRANSFORM :)
    amplitudes = np.abs(np.fft.rfft(values)) * (2.0 / values.size)
    amplitudes[0] /= 2.0
    if values.size % 2 == 0:
        amplitudes[-1] /= 2.0

    return frequencies, amplitudes


def parse_csv(csv_path: Path) -> Dict[str, object]:
    """Lit un fichier CSV de mesures de courant et retourne les valeurs numériques. Fonction "générique" """
    vals = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line or "Current" in line:
                continue
            vals.append(float(line.replace(",", ".")))
    i_vals = np.array(vals, dtype=float)
    return {"valeurs": i_vals, "nombre de points": len(i_vals)}


def analyze_and_plot_current(csv_path: Path, plot: bool = True) -> Dict[str, float]:
    """Charge CurrentValues.csv, calcule Irms/Imax/Imin et trace le signal temporel."""


    data = parse_csv(csv_path)
    i_vals = data["valeurs"]
    n_points = data["nombre de points"]

    dt_ms = 0.1
    time_ms = np.arange(n_points) * dt_ms

    # Recherche et retourne les valeurs utiles du courant
    i_rms = float(np.sqrt(np.mean(i_vals**2))) # racine carrée de la moyenne , utile pour avoir une moyenne dans un cas symétrique comme un courant sinusoidal. 
    i_max = float(np.max(i_vals))
    i_min = float(np.min(i_vals))
    i_mean = float(np.mean(i_vals))

    # Plot des graphiques. 
    if plot:
        plt.figure()
        plt.plot(time_ms, i_vals)
        plt.xlabel("Temps (ms)")
        plt.ylabel("Courant (A)")
        plt.grid(True)
        plt.savefig(SIM_DIR / "courant_deforme.png")
        plt.close()

    return {
        "n_points": n_points,
        "dt_ms": dt_ms,
        "i_rms": i_rms,
        "i_max": i_max,
        "i_min": i_min,
        "i_mean": i_mean,

    }


def L_filtre(f0: float, C: float) -> float:
    """Inductance L d'un filtre LC série avec f0 (Hz) et un C donné"""
    return 1/((2 * np.pi * f0)**2 * C) 


def analyse_fourier(csv_path: Path, n_periode: int = 200, fs: float =10000.0, C_filtre: float =100e-6, rangs_filtre=(5,7)) -> Dict[str, object]:
    
    # Fourier pour une période 200 points
    une_periode = parse_csv(csv_path)["valeurs"][:n_periode]
    freqs, ampl = analyze_harmonics(une_periode, fs)
    
    # Calcul de THD = taux de distortion harmonique ; a quel point ca diverge du sinus qu'on connait tous
    thd = np.sqrt(np.sum(ampl[2:]**2))/ ampl[1]

    # On a THD assez haut +-43% on av donc filter/enlever les valeurs qui contribuent beacoup au changement
    #filtrage des signaux harmoniques (rang 5 et 7 car plus grande contribution)
    ampl_filtre = ampl.copy()
    for k in rangs_filtre:
        ampl_filtre[k] = 0
    thd_filtre = np.sqrt(np.sum(ampl_filtre[2:]**2))/ ampl_filtre[1] #tdh apres filtrage

    # Filtre de bobine + condensateur en serie
    
    # On choisit un Condensateur pour calculer le L correspondant
    L_filtres = {k: L_filtre(freqs[k], C_filtre) for k in rangs_filtre} # difference entre nom avec et sans s

    # Plot des signaux harmoniques utilisées et leurs contributions/amplitude
    plt.figure()
    plt.bar(freqs[:20], ampl[:20], width=30, color = "purple")
    plt.xlabel("Fréquence [Hz]")
    plt.ylabel("Amplitude [A]")
    plt.grid(True)
    plt.savefig(SIM_DIR / "spectre_harmonique.png", dpi=200)
    plt.close()

    # Plot du signal avatn + apres filtrage
    x = np.fft.rfft(une_periode)
    x_fond = np.zeros_like(x) #on garde le sinus fondamental pour le graphe
    x_fond[1] = x[1]
    i_fond = np.fft.irfft(x_fond, n=n_periode)
    phases = np.degrees(np.angle(x))
    for k in rangs_filtre:
        x[k]=0
    i_filtre = np.fft.irfft(x, n=n_periode)  
    t_ms = np.arange(n_periode)/fs * 1000

    plt.figure(figsize=(10, 5))
    plt.plot(t_ms, une_periode, label="Courant mesuré")
    plt.plot(t_ms, i_filtre, label="apres filtrage")
    plt.plot(t_ms, i_fond, "--", label="Fondamental 50 Hz")
    plt.xlabel("temps [ms]")
    plt.ylabel("Courant [A]")
    plt.grid(True)
    plt.legend()
    plt.savefig(SIM_DIR / "signale_filtre.png", dpi = 200)
    plt.close()


    return {"freqs" : freqs, "ampl" : ampl, "thd" : thd, "thd_filtre" : thd_filtre, "C_filtre": C_filtre ,"L_filtres" : L_filtres, "phases": phases}