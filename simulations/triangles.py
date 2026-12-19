import matplotlib.pyplot as plt
from data import SIM_DIR

def triangle(base, hauteur, titre=None, filename=None):
    x = [0, base, base, 0]
    y = [0, hauteur, 0, 0]

    plt.figure(figsize=(6, 6))
    plt.plot(x, y, marker="o")

    if titre:
        plt.title(titre)
    plt.xlabel("Puissance active (W)")
    plt.ylabel("Puissance réactive (var)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.gca().set_aspect("equal", adjustable="box")
    plt.tight_layout()
    out_name = filename if filename else f"{titre}.png"
    plt.savefig(SIM_DIR / out_name)
    plt.close()


def generate_all_triangles(res: dict):
    """Génère les triangles des puissances à partir des résultats calculés par main.py."""
    # Installation complète (avec câbles) : avant / après compensation
    triangle(
        res["total_p_with_cables"],
        res["total_q_with_cables"],
        "Installation complète avant compensation",
        "triangle_total_avant.png",
    )
    triangle(
        res["total_p_with_cables"],
        res["total_q_cables_comp"],
        "Installation complète après compensation",
        "triangle_total_apres.png",
    )
    # Atelier seul : avant / après compensation
    triangle(
        res["atelier_p_abs"],
        res["atelier_q"],
        "Atelier seul avant compensation",
        "triangle_atelier_avant.png",
    )
    triangle(
        res["atelier_p_abs"],
        res["atelier_q"] - res["atelier_qc"],
        "Atelier seul après compensation",
        "triangle_atelier_apres.png",
    )


if __name__ == "__main__":
    from main import compute_all_results
    generate_all_triangles(compute_all_results())