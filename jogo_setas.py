"""
SETAS - jogo de quebra-cabeça de setas (estilo "Arrows / Unblock").

Toque em uma seta: ela desliza na direção da ponta.
Se o caminho até a borda estiver livre, ela sai do tabuleiro.
Se bater em outra seta, você perde uma gota d'água (3 gotas por fase).
Remova todas as setas para formar a imagem e passar de fase!

Requisitos:  pip install pygame
Rodar:       python jogo_setas.py
"""

import json
import math
import os
import random
import sys

# ---------------------------------------------------------------------------
#  FORMAS (imagens das fases) - coordenadas normalizadas x,y em [-1, 1], y para cima
# ---------------------------------------------------------------------------

def in_poly(x, y, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def ellipse(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def rect(x, y, x0, y0, x1, y1):
    return x0 <= x <= x1 and y0 <= y <= y1


def shape_heart(x, y):
    X, Y = x * 1.25, y * 1.25 + 0.15
    return (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3 <= 0


def shape_diamond(x, y):
    return abs(x) / 0.85 + abs(y) <= 0.97


def _star_pts(cx, cy, ro, ri, n=5, rot=math.pi / 2):
    pts = []
    for k in range(2 * n):
        r = ro if k % 2 == 0 else ri
        a = rot + k * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


STAR = _star_pts(0, -0.08, 1.02, 0.45)


def shape_star(x, y):
    return in_poly(x, y, STAR)


def shape_house(x, y):
    roof = in_poly(x, y, [(-0.98, 0.1), (0, 0.95), (0.98, 0.1)])
    chimney = rect(x, y, 0.45, 0.3, 0.68, 0.85)
    body = rect(x, y, -0.75, -0.95, 0.75, 0.12)
    door = rect(x, y, -0.18, -0.95, 0.18, -0.35)
    window = rect(x, y, 0.32, -0.45, 0.58, -0.15) or rect(x, y, -0.58, -0.45, -0.32, -0.15)
    return (roof or chimney or body) and not door and not window


def shape_fish(x, y):
    body = ellipse(x, y, 0.15, 0, 0.78, 0.55)
    tail = in_poly(x, y, [(-0.55, 0), (-0.98, 0.55), (-0.85, 0), (-0.98, -0.55)])
    fin = in_poly(x, y, [(-0.1, 0.45), (0.2, 0.82), (0.35, 0.45)])
    eye = ellipse(x, y, 0.55, 0.15, 0.1, 0.1)
    return (body or tail or fin) and not eye


def shape_moon(x, y):
    return ellipse(x, y, 0, 0, 0.95, 0.95) and not ellipse(x, y, 0.42, 0.22, 0.78, 0.78)


def shape_tree(x, y):
    t1 = in_poly(x, y, [(-0.55, 0.35), (0, 0.98), (0.55, 0.35)])
    t2 = in_poly(x, y, [(-0.75, -0.15), (0, 0.6), (0.75, -0.15)])
    t3 = in_poly(x, y, [(-0.95, -0.62), (0, 0.15), (0.95, -0.62)])
    trunk = rect(x, y, -0.15, -0.98, 0.15, -0.6)
    return t1 or t2 or t3 or trunk


def shape_mushroom(x, y):
    cap = ellipse(x, y, 0, 0.05, 0.98, 0.85) and y >= 0.05
    stem = rect(x, y, -0.3, -0.95, 0.3, 0.05) or ellipse(x, y, 0, -0.92, 0.38, 0.1)
    spots = ellipse(x, y, -0.45, 0.4, 0.14, 0.14) or ellipse(x, y, 0.35, 0.55, 0.16, 0.16) \
        or ellipse(x, y, 0.05, 0.25, 0.12, 0.12)
    return (cap and not spots) or stem


def shape_cat(x, y):
    head = ellipse(x, y, 0, -0.15, 0.85, 0.72)
    ears = in_poly(x, y, [(-0.82, 0.2), (-0.7, 0.95), (-0.25, 0.48)]) or \
        in_poly(x, y, [(0.82, 0.2), (0.7, 0.95), (0.25, 0.48)])
    eyes = ellipse(x, y, -0.33, 0.0, 0.13, 0.17) or ellipse(x, y, 0.33, 0.0, 0.13, 0.17)
    nose = in_poly(x, y, [(-0.1, -0.25), (0.1, -0.25), (0, -0.38)])
    return (head or ears) and not eyes and not nose


def shape_trophy(x, y):
    cup = in_poly(x, y, [(-0.62, 0.95), (0.62, 0.95), (0.55, 0.35), (0.3, 0.05),
                         (-0.3, 0.05), (-0.55, 0.35)])
    handle_l = ellipse(x, y, -0.62, 0.6, 0.35, 0.32) and not ellipse(x, y, -0.62, 0.6, 0.18, 0.16) and x < -0.5
    handle_r = ellipse(x, y, 0.62, 0.6, 0.35, 0.32) and not ellipse(x, y, 0.62, 0.6, 0.18, 0.16) and x > 0.5
    stem = rect(x, y, -0.1, -0.35, 0.1, 0.06)
    base = in_poly(x, y, [(-0.25, -0.35), (0.25, -0.35), (0.6, -0.95), (-0.6, -0.95)])
    return cup or handle_l or handle_r or stem or base


def shape_hourglass(x, y):
    top = rect(x, y, -0.8, 0.82, 0.8, 0.98)
    bot = rect(x, y, -0.8, -0.98, 0.8, -0.82)
    glass = in_poly(x, y, [(-0.65, 0.82), (0.65, 0.82), (0.1, 0.0), (0.65, -0.82),
                           (-0.65, -0.82), (-0.1, 0.0)])
    return top or bot or glass


def shape_flower(x, y):
    petals = any(ellipse(x, y, 0.48 * math.cos(a), 0.25 + 0.48 * math.sin(a), 0.32, 0.32)
                 for a in [k * 2 * math.pi / 6 for k in range(6)])
    center = ellipse(x, y, 0, 0.25, 0.22, 0.22)
    stem = rect(x, y, -0.06, -0.98, 0.06, -0.1)
    leaf = ellipse(x, y, 0.28, -0.55, 0.25, 0.12)
    return (petals and not center) or stem or leaf or ellipse(x, y, 0, 0.25, 0.1, 0.1)


def shape_crown(x, y):
    top = in_poly(x, y, [(-0.95, -0.3), (-0.95, 0.75), (-0.5, 0.2), (0, 0.95),
                         (0.5, 0.2), (0.95, 0.75), (0.95, -0.3)])
    band = rect(x, y, -0.95, -0.85, 0.95, -0.3)
    gem = ellipse(x, y, 0, -0.57, 0.14, 0.14)
    return (top or band) and not gem


def shape_rocket(x, y):
    body = in_poly(x, y, [(0, 1.0), (0.32, 0.6), (0.35, -0.5), (-0.35, -0.5), (-0.32, 0.6)])
    fin_l = in_poly(x, y, [(-0.33, -0.05), (-0.8, -0.65), (-0.33, -0.5)])
    fin_r = in_poly(x, y, [(0.33, -0.05), (0.8, -0.65), (0.33, -0.5)])
    flame = in_poly(x, y, [(-0.22, -0.5), (0.22, -0.5), (0, -0.98)])
    window = ellipse(x, y, 0, 0.3, 0.15, 0.15)
    return (body or fin_l or fin_r or flame) and not window


def shape_anchor(x, y):
    ring = ellipse(x, y, 0, 0.78, 0.2, 0.2) and not ellipse(x, y, 0, 0.78, 0.1, 0.1)
    bar = rect(x, y, -0.45, 0.42, 0.45, 0.55)
    shaft = rect(x, y, -0.09, -0.85, 0.09, 0.6)
    arc = ellipse(x, y, 0, -0.25, 0.85, 0.7) and not ellipse(x, y, 0, -0.25, 0.68, 0.53) and y < -0.25
    tips = in_poly(x, y, [(-0.85, -0.25), (-1.0, 0.05), (-0.62, -0.18)]) or \
        in_poly(x, y, [(0.85, -0.25), (1.0, 0.05), (0.62, -0.18)])
    return ring or bar or shaft or arc or tips


# nome, função, tamanho da grade, comprimento mín/máx das setas, chance de curva, desordem
LEVELS = [
    ("Coração",    shape_heart,     9,  2, 3, 0.25, 0.5),
    ("Diamante",   shape_diamond,  11,  2, 4, 0.30, 0.8),
    ("Estrela",    shape_star,     13,  2, 4, 0.35, 1.2),
    ("Casa",       shape_house,    15,  2, 5, 0.35, 1.6),
    ("Peixe",      shape_fish,     17,  2, 6, 0.40, 2.0),
    ("Lua",        shape_moon,     18,  3, 6, 0.40, 2.5),
    ("Árvore",     shape_tree,     20,  3, 7, 0.45, 3.0),
    ("Cogumelo",   shape_mushroom, 22,  3, 8, 0.45, 3.5),
    ("Gato",       shape_cat,      24,  3, 9, 0.50, 4.0),
    ("Troféu",     shape_trophy,   26,  3, 10, 0.50, 5.0),
    ("Ampulheta",  shape_hourglass, 28, 3, 11, 0.55, 6.0),
    ("Flor",       shape_flower,   30,  3, 12, 0.55, 7.0),
    ("Coroa",      shape_crown,    32,  4, 13, 0.60, 8.0),
    ("Foguete",    shape_rocket,   34,  4, 14, 0.60, 9.0),
    ("Âncora",     shape_anchor,   36,  4, 16, 0.65, 10.0),
]

DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]

# ---------------------------------------------------------------------------
#  LÓGICA DO JOGO (sem pygame - pode ser testada sozinha)
# ---------------------------------------------------------------------------

def build_mask(fn, n):
    cells = set()
    for gy in range(n):
        for gx in range(n):
            x = (gx + 0.5) / n * 2 - 1
            y = 1 - (gy + 0.5) / n * 2       # linha 0 = topo
            if fn(x, y):
                cells.add((gx, gy))
    return cells


def ray_cells(head, d, n):
    x, y = head
    out = []
    while True:
        x += d[0]
        y += d[1]
        if not (0 <= x < n and 0 <= y < n):
            return out
        out.append((x, y))


def generate_level(idx):
    """Gera a fase. Garantia de solução: cada seta é colocada só se a saída dela
    estiver livre das setas colocadas ANTES; assim, remover na ordem inversa sempre funciona."""
    name, fn, n, lmin, lmax, turn, noise = LEVELS[idx]
    rng = random.Random(1000 + idx * 7919)
    mask = build_mask(fn, n)
    free = set(mask)
    occupied = set()
    arrows = []
    c = (n - 1) / 2
    order = sorted(mask, key=lambda p: math.hypot(p[0] - c, p[1] - c) + rng.uniform(0, noise))

    def walk(seed, target):
        path = [seed]
        used = {seed}
        d = rng.choice(DIRS)
        while len(path) < target:
            last = path[-1]
            opts = []
            if rng.random() > turn:
                opts.append(d)
            others = [k for k in DIRS if k != d and k != (-d[0], -d[1])]
            rng.shuffle(others)
            opts += others + [d]
            moved = False
            for k in opts:
                nxt = (last[0] + k[0], last[1] + k[1])
                if nxt in free and nxt not in used:
                    path.append(nxt)
                    used.add(nxt)
                    d = k
                    moved = True
                    break
            if not moved:
                break
        return path

    for min_len in (lmin, 2):          # 2ª passada preenche buracos com setas curtas
        for seed in order:
            if seed not in free:
                continue
            for _ in range(8):
                path = walk(seed, rng.randint(min_len, lmax))
                if len(path) < min_len:
                    continue
                cands = [path, path[::-1]]
                rng.shuffle(cands)
                ok = None
                for p in cands:
                    head, prev = p[-1], p[-2]
                    d = (head[0] - prev[0], head[1] - prev[1])
                    body = set(p)
                    if all(r not in occupied and r not in body for r in ray_cells(head, d, n)):
                        ok = (p, d)
                        break
                if ok:
                    p, d = ok
                    arrows.append({"cells": p, "dir": d})
                    for q in p:
                        occupied.add(q)
                        free.discard(q)
                    break
    return name, n, mask, arrows


class Board:
    def __init__(self, idx):
        self.idx = idx
        self.name, self.n, self.mask, arrows = generate_level(idx)
        self.arrows = arrows
        self.alive = list(range(len(arrows)))
        self.cell_owner = {}
        for i, a in enumerate(arrows):
            for q in a["cells"]:
                self.cell_owner[q] = i

    def blocked_steps(self, i):
        """Quantas casas livres a seta i anda antes de bater (None = sai livre)."""
        a = self.arrows[i]
        for k, r in enumerate(ray_cells(a["cells"][-1], a["dir"], self.n)):
            o = self.cell_owner.get(r)
            if o is not None and o != i:
                return k
        return None

    def remove(self, i):
        for q in self.arrows[i]["cells"]:
            if self.cell_owner.get(q) == i:
                del self.cell_owner[q]
        self.alive.remove(i)

    def hint(self):
        for i in self.alive:
            if self.blocked_steps(i) is None:
                return i
        return None

    def solvable(self):
        saved_owner, saved_alive = dict(self.cell_owner), list(self.alive)
        while self.alive:
            h = self.hint()
            if h is None:
                break
            self.remove(h)
        ok = not self.alive
        self.cell_owner, self.alive = saved_owner, saved_alive
        return ok


# ---------------------------------------------------------------------------
#  INTERFACE (pygame)
# ---------------------------------------------------------------------------

W, H = 480, 820
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "setas_progresso.json")

THEMES = [
    {"bg": (244, 236, 220), "line": (104, 78, 58), "title": (196, 140, 50), "panel": (255, 255, 255),
     "grid": (226, 214, 192), "bar": (214, 196, 164), "text": (90, 66, 46), "ok": (90, 150, 90)},
    {"bg": (30, 33, 42), "line": (222, 210, 186), "title": (240, 190, 90), "panel": (48, 52, 64),
     "grid": (46, 50, 62), "bar": (22, 24, 30), "text": (230, 220, 200), "ok": (120, 200, 130)},
    {"bg": (226, 240, 232), "line": (44, 96, 84), "title": (40, 130, 110), "panel": (255, 255, 255),
     "grid": (205, 226, 214), "bar": (180, 214, 198), "text": (36, 80, 70), "ok": (60, 150, 90)},
]
RED = (215, 70, 60)
WATER = (82, 170, 235)
HINT = (240, 170, 40)


def load_progress():
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d.get("unlocked", 1), d.get("theme", 0)
    except Exception:
        return 1, 0


def save_progress(unlocked, theme):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"unlocked": unlocked, "theme": theme}, f)
    except Exception:
        pass


def main():
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Setas - Quebra-cabeça")
    clock = pygame.time.Clock()
    font_big = pygame.font.SysFont("arialrounded,arial,dejavusans", 30, bold=True)
    font_mid = pygame.font.SysFont("arialrounded,arial,dejavusans", 22, bold=True)
    font_small = pygame.font.SysFont("arial,dejavusans", 16)

    unlocked, theme_i = load_progress()
    state = {"screen": "menu", "board": None, "lives": 3, "anims": [], "hint": None,
             "show_grid": False, "end_t": 0, "flash": 0, "menu_page": 0}

    BOARD_RECT = pygame.Rect(20, 120, W - 40, W - 40)
    BTN_BACK = pygame.Rect(10, 18, 46, 46)
    BTN_THEME = pygame.Rect(W - 110, 18, 46, 46)
    BTN_RESTART = pygame.Rect(W - 58, 18, 46, 46)
    BTN_GRID = pygame.Rect(W // 2 - 110, 640, 76, 76)
    BTN_HINT = pygame.Rect(W // 2 + 34, 640, 76, 76)

    def T():
        return THEMES[theme_i]

    def geom():
        b = state["board"]
        cs = BOARD_RECT.w / b.n
        return cs, BOARD_RECT.x, BOARD_RECT.y

    def cell_center(q, cs, ox, oy):
        return ox + (q[0] + 0.5) * cs, oy + (q[1] + 0.5) * cs

    def start_level(i):
        state["board"] = Board(i)
        state["lives"] = 3
        state["anims"] = []
        state["hint"] = None
        state["screen"] = "game"

    def extended_path(a, n):
        pts = list(a["cells"])
        x, y = pts[-1]
        for _ in range(n + len(pts) + 4):
            x += a["dir"][0]
            y += a["dir"][1]
            pts.append((x, y))
        return pts

    def point_on(path, t):
        """Ponto (em coordenadas de célula) na posição contínua t ao longo do caminho."""
        t = max(0.0, min(t, len(path) - 1.0))
        i = int(t)
        f = t - i
        if i >= len(path) - 1:
            return path[-1]
        a, b = path[i], path[i + 1]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def draw_arrow(a, offset, color, cs, ox, oy, width):
        L = len(a["cells"])
        path = a.get("_ext") or a["cells"]
        pts = [point_on(path, offset)]
        k = math.floor(offset) + 1
        while k < offset + L - 1 and k < len(path):
            pts.append(path[k])
            k += 1
        pts.append(point_on(path, offset + L - 1))
        scr = [(ox + (p[0] + 0.5) * cs, oy + (p[1] + 0.5) * cs) for p in pts]
        if len(scr) >= 2:
            pygame.draw.lines(screen, color, False, scr, width)
            for p in scr[1:-1]:
                pygame.draw.circle(screen, color, (int(p[0]), int(p[1])), max(1, width // 2))
        hx, hy = scr[-1]
        dx, dy = a["dir"]
        s = max(4.0, cs * 0.42)
        tip = (hx + dx * s * 0.55, hy + dy * s * 0.55)
        back = (hx - dx * s * 0.45, hy - dy * s * 0.45)
        px, py = -dy, dx
        pygame.draw.polygon(screen, color, [tip, (back[0] + px * s * 0.5, back[1] + py * s * 0.5),
                                            (back[0] - px * s * 0.5, back[1] - py * s * 0.5)])

    def draw_drop(cx, cy, r, filled):
        col = WATER if filled else T()["grid"]
        pygame.draw.circle(screen, col, (cx, cy + r // 3), r)
        pygame.draw.polygon(screen, col, [(cx, cy - r * 1.4), (cx - r * 0.93, cy + r // 3 - r * 0.35),
                                          (cx + r * 0.93, cy + r // 3 - r * 0.35)])

    def draw_round_btn(r, icon):
        pygame.draw.circle(screen, T()["panel"], r.center, r.w // 2)
        cx, cy = r.center
        c = T()["line"]
        if icon == "grid":
            g = 30
            x0, y0 = cx - g // 2, cy - g // 2
            pygame.draw.rect(screen, c, (x0, y0, g, g), 3, border_radius=4)
            for k in (1, 2):
                pygame.draw.line(screen, c, (x0 + k * g // 3, y0), (x0 + k * g // 3, y0 + g), 2)
                pygame.draw.line(screen, c, (x0, y0 + k * g // 3), (x0 + g, y0 + k * g // 3), 2)
        elif icon == "hint":
            pygame.draw.circle(screen, c, (cx, cy - 5), 13, 3)
            pygame.draw.rect(screen, c, (cx - 7, cy + 9, 14, 4))
            pygame.draw.rect(screen, c, (cx - 5, cy + 15, 10, 3))

    def draw_icon_back(r):
        c = T()["line"]
        cx, cy = r.center
        pygame.draw.line(screen, c, (cx - 12, cy), (cx + 12, cy), 3)
        pygame.draw.line(screen, c, (cx - 12, cy), (cx - 2, cy - 10), 3)
        pygame.draw.line(screen, c, (cx - 12, cy), (cx - 2, cy + 10), 3)

    def draw_icon_theme(r):
        cx, cy = r.center
        pygame.draw.circle(screen, T()["line"], (cx, cy), 15, 3)
        for k, col in enumerate([(230, 90, 80), (90, 170, 230), (240, 190, 70)]):
            a = -math.pi / 2 + k * 2 * math.pi / 3
            pygame.draw.circle(screen, col, (int(cx + 7 * math.cos(a)), int(cy + 7 * math.sin(a))), 4)

    def draw_icon_restart(r):
        cx, cy = r.center
        c = T()["line"]
        pygame.draw.arc(screen, c, (cx - 13, cy - 13, 26, 26), 0.6, 5.6, 3)
        pygame.draw.polygon(screen, c, [(cx + 13, cy - 12), (cx + 14, cy - 1), (cx + 4, cy - 5)])

    def draw_bottom_bar(text):
        pygame.draw.rect(screen, T()["bar"], (0, H - 90, W, 90))
        pygame.draw.line(screen, T()["line"], (0, H - 90), (W, H - 90), 2)
        s = font_big.render(text, True, T()["text"])
        screen.blit(s, s.get_rect(center=(W // 2, H - 45)))

    # ---------- menu ----------
    PER_ROW = 3

    def menu_buttons():
        btns = []
        size, gap = 120, 22
        x0 = (W - (PER_ROW * size + (PER_ROW - 1) * gap)) // 2
        for i in range(len(LEVELS)):
            r, c = divmod(i, PER_ROW)
            btns.append(pygame.Rect(x0 + c * (size + gap), 130 + r * (size // 1.5 + gap), size, int(size / 1.5)))
        return btns

    def draw_menu():
        screen.fill(T()["bg"])
        s = font_big.render("SETAS", True, T()["title"])
        screen.blit(s, s.get_rect(center=(W // 2, 50)))
        s = font_small.render("Escolha uma fase", True, T()["text"])
        screen.blit(s, s.get_rect(center=(W // 2, 88)))
        draw_icon_theme(BTN_THEME)
        for i, r in enumerate(menu_buttons()):
            locked = i + 1 > unlocked
            pygame.draw.rect(screen, T()["panel"] if not locked else T()["grid"], r, border_radius=14)
            pygame.draw.rect(screen, T()["line"], r, 2, border_radius=14)
            s = font_mid.render(f"Nível {i + 1}" if not locked else "Bloqueado", True,
                                T()["text"] if not locked else T()["line"])
            screen.blit(s, s.get_rect(center=(r.centerx, r.centery - 10)))
            diff = ["Fácil", "Fácil", "Fácil", "Médio", "Médio", "Médio", "Médio",
                    "Difícil", "Difícil", "Difícil", "Difícil", "Hard", "Hard", "Hard", "Hard"][i]
            s = font_small.render(LEVELS[i][0] + " · " + diff if not locked else "", True, T()["text"])
            screen.blit(s, s.get_rect(center=(r.centerx, r.centery + 16)))
        draw_bottom_bar("CONFORTO VISUAL")

    # ---------- jogo ----------
    def draw_game(now):
        b = state["board"]
        screen.fill(T()["bg"])
        draw_icon_back(BTN_BACK)
        draw_icon_theme(BTN_THEME)
        draw_icon_restart(BTN_RESTART)
        s = font_big.render(f"NÍVEL {b.idx + 1}", True, T()["title"])
        screen.blit(s, s.get_rect(center=(W // 2, 42)))
        pygame.draw.line(screen, T()["grid"], (0, 75), (W, 75), 2)
        for k in range(3):
            draw_drop(36 + k * 34, 100, 10, k < state["lives"])
        s = font_small.render(f"{b.name}  ·  setas restantes: {len(b.alive)}", True, T()["text"])
        screen.blit(s, s.get_rect(midright=(W - 20, 100)))

        cs, ox, oy = geom()
        if state["show_grid"]:
            for q in b.mask:
                x, y = ox + q[0] * cs, oy + q[1] * cs
                pygame.draw.rect(screen, T()["grid"], (x + 1, y + 1, cs - 2, cs - 2), 1)

        width = max(2, int(cs * 0.16))
        animating = {a["i"] for a in state["anims"]}
        for i in b.alive:
            if i in animating:
                continue
            col = HINT if state["hint"] == i and (now // 250) % 2 == 0 else T()["line"]
            draw_arrow(b.arrows[i], 0, col, cs, ox, oy, width)

        clip = screen.get_clip()
        screen.set_clip(pygame.Rect(0, 76, W, 640 - 76 - 8))
        for an in state["anims"]:
            col = RED if an["kind"] == "bump" else T()["line"]
            draw_arrow(b.arrows[an["i"]], an["t"], col, cs, ox, oy, width)
        screen.set_clip(clip)

        draw_round_btn(BTN_GRID, "grid")
        draw_round_btn(BTN_HINT, "hint")

        if state["flash"] > now:
            surf = pygame.Surface((W, H), pygame.SRCALPHA)
            surf.fill((215, 70, 60, 40))
            screen.blit(surf, (0, 0))

        if state["screen"] in ("win", "lose"):
            surf = pygame.Surface((W, H), pygame.SRCALPHA)
            surf.fill((0, 0, 0, 110))
            screen.blit(surf, (0, 0))
            box = pygame.Rect(50, 260, W - 100, 230)
            pygame.draw.rect(screen, T()["panel"], box, border_radius=20)
            if state["screen"] == "win":
                last = b.idx == len(LEVELS) - 1
                msg = "Você zerou o jogo!" if last else "Fase concluída!"
                sub = f"Imagem: {b.name}"
                btn = "Menu" if last else "Próxima fase"
                col = T()["ok"]
            else:
                msg, sub, btn, col = "Acabou a água!", "Tente de novo", "Recomeçar", RED
            s = font_big.render(msg, True, col)
            screen.blit(s, s.get_rect(center=(W // 2, 310)))
            s = font_small.render(sub, True, T()["text"])
            screen.blit(s, s.get_rect(center=(W // 2, 352)))
            r = pygame.Rect(W // 2 - 100, 400, 200, 56)
            pygame.draw.rect(screen, col, r, border_radius=28)
            s = font_mid.render(btn, True, (255, 255, 255))
            screen.blit(s, s.get_rect(center=r.center))
            state["overlay_btn"] = r

        draw_bottom_bar("CONFORTO VISUAL")

    def arrow_at(pos):
        b = state["board"]
        cs, ox, oy = geom()
        gx = (pos[0] - ox) / cs
        gy = (pos[1] - oy) / cs
        best, bd = None, 0.75
        for q, i in b.cell_owner.items():
            if any(an["i"] == i for an in state["anims"]):
                continue
            d = math.hypot(q[0] + 0.5 - gx, q[1] + 0.5 - gy)
            if d < bd:
                best, bd = i, d
        return best

    def tap(i, now):
        b = state["board"]
        a = b.arrows[i]
        a["_ext"] = extended_path(a, b.n)
        steps = b.blocked_steps(i)
        if state["hint"] == i:
            state["hint"] = None
        if steps is None:
            b.remove(i)
            state["anims"].append({"i": i, "kind": "exit", "t": 0.0,
                                   "end": len(a["_ext"]) - len(a["cells"])})
        else:
            state["anims"].append({"i": i, "kind": "bump", "t": 0.0, "peak": steps + 0.35,
                                   "back": False})
            state["lives"] -= 1
            state["flash"] = now + 180

    def update(dt):
        speed = 22.0
        keep = []
        for an in state["anims"]:
            if an["kind"] == "exit":
                an["t"] += speed * dt
                if an["t"] < an["end"]:
                    keep.append(an)
            else:
                if not an["back"]:
                    an["t"] += speed * dt
                    if an["t"] >= an["peak"]:
                        an["t"] = an["peak"]
                        an["back"] = True
                    keep.append(an)
                else:
                    an["t"] -= speed * 0.6 * dt
                    if an["t"] > 0:
                        keep.append(an)
        state["anims"] = keep
        b = state["board"]
        if state["screen"] == "game" and not state["anims"]:
            if not b.alive:
                state["screen"] = "win"
            elif state["lives"] <= 0:
                state["screen"] = "lose"

    # ---------- loop ----------
    nonlocal_unlocked = [unlocked]
    while True:
        dt = clock.tick(60) / 1000.0
        now = pygame.time.get_ticks()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                state["screen"] = "menu"
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                p = ev.pos
                if BTN_THEME.collidepoint(p):
                    theme_i = (theme_i + 1) % len(THEMES)
                    save_progress(nonlocal_unlocked[0], theme_i)
                elif state["screen"] == "menu":
                    for i, r in enumerate(menu_buttons()):
                        if r.collidepoint(p) and i + 1 <= nonlocal_unlocked[0]:
                            start_level(i)
                elif state["screen"] in ("win", "lose"):
                    if state.get("overlay_btn") and state["overlay_btn"].collidepoint(p):
                        b = state["board"]
                        if state["screen"] == "win":
                            if b.idx + 1 < len(LEVELS):
                                start_level(b.idx + 1)
                            else:
                                state["screen"] = "menu"
                        else:
                            start_level(b.idx)
                elif state["screen"] == "game":
                    if BTN_BACK.collidepoint(p):
                        state["screen"] = "menu"
                    elif BTN_RESTART.collidepoint(p):
                        start_level(state["board"].idx)
                    elif BTN_GRID.collidepoint(p):
                        state["show_grid"] = not state["show_grid"]
                    elif BTN_HINT.collidepoint(p):
                        state["hint"] = state["board"].hint()
                    elif state["lives"] > 0:
                        i = arrow_at(p)
                        if i is not None:
                            tap(i, now)

        if state["screen"] in ("game", "win", "lose"):
            if state["screen"] == "game":
                update(dt)
                if state["screen"] == "win":
                    nxt = state["board"].idx + 2
                    if nxt > nonlocal_unlocked[0]:
                        nonlocal_unlocked[0] = min(nxt, len(LEVELS))
                        unlocked = nonlocal_unlocked[0]
                        save_progress(unlocked, theme_i)
            draw_game(now)
        else:
            unlocked = nonlocal_unlocked[0]
            draw_menu()
        pygame.display.flip()


if __name__ == "__main__":
    if "--testar" in sys.argv:
        for i in range(len(LEVELS)):
            b = Board(i)
            cov = sum(len(a["cells"]) for a in b.arrows) / max(1, len(b.mask))
            print(f"{i + 1:2d} {b.name:10s} grade {b.n}x{b.n}  setas {len(b.arrows):4d}  "
                  f"cobertura {cov:.0%}  solucionável={b.solvable()}")
    else:
        main()
