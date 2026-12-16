# Images du jeu

Les neuf PNG sont chargés au démarrage par [View](../src/game_engine/rendering/game_graphics.py).
Pour remplacer une image, conserve son chemin, son nom et la transparence,
puis relance le jeu. Les dimensions ci-dessous sont celles des fichiers actuels.

| Utilisation | Fichiers dans `assets/` | Dimensions |
| --- | --- | --- |
| Dragon jaune | `pacman/right.png`, `pacman/left.png`, `pacman/up.png`, `pacman/down.png` | 128 × 128 |
| Blinky | `ghosts/fantome_rouge.png` | 16 × 16 |
| Pinky | `ghosts/fantome_rose.png` | 16 × 16 |
| Inky et fantômes comestibles | `ghosts/fantome_bleu.png` | 16 × 16 |
| Clyde | `ghosts/fantome_vert.png` | 16 × 16 |
| Super-pacgomme | `bananas/fruit_banana.png` | 285 × 250 |

Les petits points, les yeux des fantômes mangés et l’anneau turquoise
des fantômes comestibles sont dessinés directement par Pygame.
