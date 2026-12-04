import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, Tuple

from data import SIM_DIR


def plot_signal(signal: np.ndarray, sampling_rate: float) -> None:
    """Trace un signal temporel échantillonné."""
    values = np.asarray(signal, dtype=float)
    time = np.arange(values.size) / sampling_rate
    plt.figure()
    plt.plot(time, values)
    plt.xlabel("Temps (s)")
    plt.ylabel("Amplitude")
    plt.grid(True)
    plt.show()


def analyze_harmonics(
    signal: np.ndarray, sampling_rate: float
) -> Tuple[np.ndarray, np.ndarray]:
    """Calcule le spectre unilatéral (fréquences et amplitudes) par FFT."""
    values = np.asarray(signal, dtype=float)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("Le signal doit être un tableau 1D non vide.")
    if not np.isfinite(sampling_rate) or sampling_rate <= 0:
        raise ValueError("La fréquence d'échantillonnage doit être positive et finie.")

    frequencies = np.fft.rfftfreq(values.size, d=1.0 / sampling_rate)
    amplitudes = np.abs(np.fft.rfft(values)) * (2.0 / values.size)
    amplitudes[0] /= 2.0
    if values.size % 2 == 0:
        amplitudes[-1] /= 2.0

    return frequencies, amplitudes


def plot_harmonics(
    frequencies: np.ndarray,
    amplitudes: np.ndarray,
    max_frequency: float = 1000.0,
) -> None:
    """Trace le spectre d'amplitude des harmoniques en fonction de la fréquence."""
    frequencies = np.asarray(frequencies, dtype=float)
    amplitudes = np.asarray(amplitudes, dtype=float)
    if frequencies.ndim != 1 or amplitudes.ndim != 1:
        raise ValueError("Les fréquences et amplitudes doivent être des tableaux 1D.")
    if frequencies.size != amplitudes.size or frequencies.size == 0:
        raise ValueError("Les tableaux fréquences et amplitudes doivent avoir la même taille non nulle.")
    if not np.isfinite(max_frequency) or max_frequency <= 0:
        raise ValueError("La fréquence maximale doit être positive et finie.")

    bin_width = frequencies[1] - frequencies[0] if frequencies.size > 1 else 0.51
    plt.figure(dpi=200)
    plt.bar(frequencies, amplitudes, width=bin_width * 0.8, color="maroon")
    plt.grid(True)
    plt.xlim(0, max_frequency)
    plt.xlabel("Fréquence (Hz)")
    plt.ylabel("Amplitude (A)")
    plt.show()


def parse_csv(csv_path: Path) -> Dict[str, object]:
    """Lit un fichier CSV de mesures de courant et retourne les valeurs numériques."""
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

    i_rms = float(np.sqrt(np.mean(i_vals**2)))
    i_max = float(np.max(i_vals))
    i_min = float(np.min(i_vals))
    i_mean = float(np.mean(i_vals))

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
