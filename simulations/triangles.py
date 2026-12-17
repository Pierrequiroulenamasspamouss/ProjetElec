import matplotlib.pyplot as plt


def triangle(base, hauteur, titre=None):
  x = [0, base, base, 0]
  y = [0, hauteur, 0, 0]

  plt.figure(figsize=(6, 6))
  plt.plot(x, y, marker="o")

  if titre:
    plt.title(titre)
  plt.xlabel("Puissance active (W)")
  plt.ylabel("Puissance réactive (VAr)")
  plt.gca().set_aspect("equal", adjustable="box")
  plt.tight_layout()
  plt.savefig(titre+".png")
  #plt.show()


triangle(12007.0, 12624.7, "Avant compensation")
triangle(12007.0, 12624.7 - 8678.162775753324, "Après compensation")