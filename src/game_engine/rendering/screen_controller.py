"""Pygame event loop, menus and score entry."""

import pygame

from ..config import DIR_DOWN, DIR_LEFT, DIR_RIGHT, DIR_UP, MAX_NAME_LENGTH
from ..game import Game, GameState, InputState
from .game_graphics import ACCENT, BACKGROUND, GOLD, MUTED, PANEL, SIZE, View

DIRECTIONS = {
    pygame.K_UP: DIR_UP, pygame.K_w: DIR_UP, pygame.K_z: DIR_UP,
    pygame.K_DOWN: DIR_DOWN, pygame.K_s: DIR_DOWN,
    pygame.K_LEFT: DIR_LEFT, pygame.K_a: DIR_LEFT, pygame.K_q: DIR_LEFT,
    pygame.K_RIGHT: DIR_RIGHT, pygame.K_d: DIR_RIGHT,
}
MAIN = ("Jouer", "Meilleurs scores", "Commandes", "Quitter")
PAUSE = ("Reprendre", "Retour au menu")
HELP = (
    "Flèches, ZQSD ou WASD pour te déplacer",
    "Échap pour mettre en pause ou reprendre",
    "Ramasse toutes les gommes avant la fin du temps.",
    "Une banane rend les fantômes entourés comestibles.",
    "Un contact dangereux ou le temps écoulé coûte une vie.",
    "Termine tous les niveaux pour gagner.",
    "Touches de test",
    "I   Invincibilité     /     F   Figer les fantômes",
    "L   Vie en plus     /     K   Passer le niveau",
    "+   Vitesse double     /     -   Vitesse normale",
)
ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)


class Interface:
    """Keep menu navigation separate from the engine's game states."""

    def __init__(self, game: Game, view: View) -> None:
        self.game = game
        self.view = view
        self.page = "Menu"
        self.selected = 0
        self.name = ""
        self.running = True
        self.inputs = InputState()

    def open_page(self, page: str) -> None:
        self.page = page
        self.selected = 0
        self.inputs = InputState()
        self.name = ""

    def navigate(self, key: int, paused: bool) -> None:
        count = len(PAUSE if paused else MAIN)
        if key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if key == pygame.K_DOWN else -1
            self.selected = (self.selected + step) % count
        elif key == pygame.K_ESCAPE:
            if paused:
                self.game.resume()
                self.selected = 0
            else:
                self.running = False
        elif key in ENTER or key == pygame.K_SPACE:
            if paused:
                if self.selected == 0:
                    self.game.resume()
                else:
                    self.open_page("Menu")
            elif self.selected == 0:
                self.game.start_game()
                self.open_page("Jeu")
            elif self.selected == 3:
                self.running = False
            else:
                self.open_page(MAIN[self.selected])

    def finish(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            self.open_page("Menu")
        elif event.key in ENTER:
            if self.game.highscore.is_top10(self.game.score):
                if not self.game.finalize_highscore(self.name):
                    return
                self.game.highscore.save()
            self.open_page("Menu")
        elif event.key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        else:
            char = event.unicode
            if char.isascii() and (char.isalnum() or char == " "):
                self.name = (self.name + char)[:MAX_NAME_LENGTH]

    def keydown(self, event: pygame.event.Event) -> None:
        key = event.key
        game = self.game
        if self.page == "Menu":
            self.navigate(key, False)
        elif self.page != "Jeu":
            if key in ENTER or key == pygame.K_ESCAPE:
                self.open_page("Menu")
        elif game.state == GameState.PAUSED:
            self.navigate(key, True)
        elif game.state in (GameState.GAME_OVER, GameState.VICTORY):
            self.finish(event)
        elif game.state == GameState.PLAYING:
            if key in DIRECTIONS:
                self.inputs.direction = DIRECTIONS[key]
            elif key == pygame.K_ESCAPE:
                game.pause()
            elif key == pygame.K_i:
                game.cheat_toggle_invincible()
            elif key == pygame.K_f:
                game.cheat_toggle_ghost_freeze()
            elif key == pygame.K_l:
                game.cheat_add_life()
            elif key == pygame.K_k:
                game.skip_level()
            elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                game.cheat_speed(2)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                game.cheat_speed(1)

    def draw(self) -> None:
        v = self.view
        v.screen.fill(BACKGROUND)
        snap = self.game.snapshot()
        if self.page == "Menu":
            v.menu("PAC-MAN", MAIN, self.selected, 222)
            v.sprite("right", (280, 125), 68)
            v.sprite("banana", (350, 125), 36)
            for i, key in enumerate(("blinky", "pinky", "inky", "clyde")):
                v.sprite(key, (410 + 44 * i, 125), 36)
            if snap.highscores:
                best = snap.highscores[0]
                v.text(f"Record    {best.name}    {best.score}", 610, 30,
                       ACCENT)
        elif self.page != "Jeu":
            v.text(self.page, 108, 56, GOLD)
            if self.page == "Commandes":
                for i, line in enumerate(HELP):
                    v.text(line, 205 + i * 49, 28)
            elif not snap.highscores:
                v.text("Aucun score pour le moment.", 400)
            for i, entry in enumerate(snap.highscores):
                if self.page == "Meilleurs scores":
                    y = 195 + i * 48
                    v.text(f"{i + 1:02}", y, 28, MUTED, 205)
                    v.text(entry.name, y)
                    v.text(str(entry.score), y, 30, ACCENT, 595)
            v.text("Entrée pour revenir au menu", 740, 26, ACCENT)
        elif snap.state in (GameState.VICTORY, GameState.GAME_OVER):
            won = snap.state == GameState.VICTORY
            v.text("Bravo, victoire !" if won else "Partie terminée",
                   225, 64, GOLD)
            v.text(f"Score final    {snap.score}", 312, 42)
            if self.game.highscore.is_top10(snap.score):
                v.text("Ton nom (10 caractères maximum)", 415, 28, MUTED)
                v.text(self.name + "_", 474, 44, ACCENT)
                v.text("Entrée pour enregistrer   ·   Échap pour passer", 620)
            else:
                v.text("Hors du top 10   ·   Entrée pour revenir", 520)
        else:
            cheats = self.game.cheats
            flags = ["Échap    Pause"]
            if cheats.invincible:
                flags.append("Invincible")
            if cheats.ghost_freeze:
                flags.append("Fantômes figés")
            if cheats.speed_multiplier > 1:
                flags.append("Vitesse x2")
            v.play(snap, "     ·     ".join(flags))
            if snap.state == GameState.PAUSED:
                v.screen.fill(BACKGROUND, (150, 236, 500, 300))
                v.screen.fill(BACKGROUND, (0, 732, SIZE, 68))
                v.menu("Pause", PAUSE, self.selected, 308)
            elif snap.state == GameState.LEVEL_COMPLETE:
                v.screen.fill(PANEL, (150, 352, 500, 96))
                v.text("Niveau terminé !", 400, 48, ACCENT)

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            dt = min(clock.tick(60) / 1000, .1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    self.keydown(event)
            if self.page == "Jeu":
                self.game.update(dt, self.inputs)
                self.inputs = InputState()
            self.draw()
            pygame.display.flip()


def run_game(game: Game) -> None:
    """Open the window and release SDL even on early exit."""
    try:
        pygame.display.init()
        pygame.font.init()
        screen = pygame.display.set_mode((SIZE, SIZE))
        pygame.display.set_caption("Pac-Man")
        Interface(game, View(screen)).run()
    except pygame.error as error:
        raise RuntimeError(f"Erreur graphique : {error}") from error
    finally:
        pygame.quit()
