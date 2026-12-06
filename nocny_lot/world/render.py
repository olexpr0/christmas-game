"""Rysowanie świata nocy: scena 2.5D, sanie i nakładki celowania.

Logika (ruch, rzuty, kolizje) jest w World; tutaj tylko czytamy jego stan i rysujemy.
Obiekty sortujemy od najdalszego (algorytm malarza), sanie wstawiamy we właściwą głębię.
Algorytm malarza: https://en.wikipedia.org/wiki/Painter%27s_algorithm
Surface.set_alpha: https://pyga.me/docs/ref/surface.html#pygame.Surface.set_alpha
"""
from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame

from nocny_lot.art.characters import LANTERN_OFFSET, SLEIGH_ANCHOR
from nocny_lot.config import CENTER_X, CHIMNEY_RADIUS, DRAW_DISTANCE, HORIZON_Y, NEAR_PLANE, SLEIGH_PPM, SNOW, STAR_GOLD
from nocny_lot.core.easing import lerp_color as mix_color
from nocny_lot.world.entities import Entity, House, RenderContext, StormCell

if TYPE_CHECKING:
    from nocny_lot.world.world import World


class WorldRenderer:
    def __init__(self, world: World) -> None:
        self.world = world
        self._ghosts: dict[int, pygame.Surface] = {}  # półprzezroczyste klatki sań (cache)

    def draw(self, target: pygame.Surface) -> None:
        """Niebo, ziemia, obiekty od najdalszego, sanie we właściwej głębi, a na wierzchu nakładki."""
        w = self.world
        cam = w.camera
        bank = w.lib.bank
        ctx = RenderContext(cam, bank, w.lib.glows, w.t, w.art.palette.fog)
        w.art.sky.draw(target, cam, w.t)
        w.art.ground.draw(target, cam)

        near, far = cam.z + NEAR_PLANE, cam.z + DRAW_DISTANCE
        visible = [e for e in w.entities if near < e.z < far or isinstance(e, StormCell)]
        visible.sort(key=_depth_key, reverse=True)
        sleigh_drawn = False
        pz = w.player.z
        for e in visible:
            if not sleigh_drawn and e.z < pz:
                self._draw_sleigh(target)
                sleigh_drawn = True
            e.draw(target, ctx)
        if not sleigh_drawn:
            self._draw_sleigh(target)
        w.particles.draw(target, cam)
        self._draw_aim(target)
        self._draw_speed_lines(target)
        w.snow.draw(target, cam)
        target.blit(w.lib.vignette, (0, 0))
        if w.flash > 0:
            k = int(min(1.0, w.flash) * 90)
            target.fill((k, k, int(k * 1.15)), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_sleigh(self, target: pygame.Surface) -> None:
        w = self.world
        p = w.player
        if w.camera.first_person or (p.invuln > 0 and int(p.invuln * 12) % 2 == 0):
            return
        proj = w.camera.project(p.x, p.y, p.z)
        if proj is None:
            return
        sx, sy, _ = proj
        sy += math.sin(w.t * 5.2) * 2.0
        surf = w.lib.sleigh.get(p.frame, p.bank)
        bh = w.lib.sleigh.base_size[1]
        angle = math.radians(p.bank)
        cos_a, sin_a = math.cos(angle), math.sin(angle)

        def rotate(dx: float, dy: float) -> tuple[float, float]:
            # Obrót przeciwny do wskazówek zegara w układzie ekranu (oś y w dół), jak w pygame.transform.rotate.
            return dx * cos_a + dy * sin_a, -dx * sin_a + dy * cos_a

        ox, oy = rotate(0.0, (0.5 - SLEIGH_ANCHOR[1]) * bh)
        # Magiczna poświata pod płozami (przy przyspieszeniu chłodniejsza i mocniejsza).
        aura = (110, 210, 255) if p.boosting else (255, 190, 110)
        w.lib.glows.draw(target, aura, sx, sy + 34, 110, 0.42 if p.boosting else 0.26)
        pos = (sx + ox - surf.get_width() / 2, sy + oy - surf.get_height() / 2)
        if self._aim_behind_sleigh(pygame.Rect(pos, surf.get_size()).inflate(-60, -50)):
            surf = self._ghost(surf)  # półprzezroczyste sanie nie zasłaniają celu
        target.blit(surf, pos)
        lx, ly = rotate(LANTERN_OFFSET[0] * SLEIGH_PPM, LANTERN_OFFSET[1] * SLEIGH_PPM)
        flicker = 0.8 + 0.2 * math.sin(w.t * 13.0) * math.sin(w.t * 7.0)
        w.lib.glows.draw(target, (255, 190, 100), sx + lx, sy + ly, 26, flicker)

    def _aim_behind_sleigh(self, rect: pygame.Rect) -> bool:
        w = self.world
        aim = w.aim
        if aim is None or w.demo:
            return False
        proj = w.camera.project(aim.x, aim.plane_y, aim.z)
        return proj is not None and rect.collidepoint(proj[0], proj[1])

    def _ghost(self, surf: pygame.Surface) -> pygame.Surface:
        ghost = self._ghosts.get(id(surf))
        if ghost is None:
            ghost = surf.copy()
            ghost.set_alpha(140)
            self._ghosts[id(surf)] = ghost
        return ghost

    def _draw_speed_lines(self, target: pygame.Surface) -> None:
        """Smugi prędkości rozchodzące się od punktu zbiegu, gdy renifery przyspieszają."""
        w = self.world
        p = w.player
        k = (p.speed / max(1.0, w.base_speed) - 1.08) / 0.4
        if k <= 0 or w.demo:
            return
        k = min(1.0, k)
        rng = random.Random(int(w.t * 24))  # nowy układ smug co kilka klatek: wrażenie pędu
        cx, cy = CENTER_X + w.camera.offset_x, HORIZON_Y + w.camera.offset_y
        color = mix_color(w.art.palette.fog, (235, 245, 255), 0.3 + 0.25 * k)
        for _ in range(int(8 + 10 * k)):
            a = rng.uniform(0, math.tau)
            r0 = rng.uniform(320, 560)
            r1 = r0 + rng.uniform(50, 140) * k
            pygame.draw.aaline(target, color, (cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.75), (cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.75))

    def _draw_shockwaves(self, target: pygame.Surface) -> None:
        w = self.world
        for wave in w.shockwaves:
            proj = w.camera.project(wave.x, wave.y + 0.4, wave.z)
            if proj is None:
                continue
            sx, sy, ppm = proj
            k = wave.t / wave.life
            r = (1.2 + 5.5 * (1 - (1 - k) ** 3)) * ppm
            width = max(1, int((1 - k) * ppm * 0.5))
            color = (int(255 * (1 - k * 0.5)), int(206 * (1 - k * 0.6)), int(90 * (1 - k)))
            pygame.draw.ellipse(target, color, (sx - r, sy - r * 0.34, r * 2, r * 0.68), width)
            w.lib.glows.draw(target, (255, 200, 110), sx, sy - (k * 3.0) * ppm, max(4.0, ppm * 1.6 * (1 - k)), 1 - k)

    def _draw_aim(self, target: pygame.Surface) -> None:
        w = self.world
        self._draw_shockwaves(target)
        aim = w.aim
        if aim is None or w.demo:
            return
        cam = w.camera
        glows = w.lib.glows
        pulse = 0.5 + 0.5 * math.sin(w.t * 8.0)
        color = STAR_GOLD if aim.assist else SNOW
        # Tor lotu: kropki gęstnieją i jaśnieją ku miejscu lądowania.
        for i, (x, y, z) in enumerate(aim.path[1:-1]):
            proj = cam.project(x, y, z)
            if proj:
                glows.draw(target, color, proj[0], proj[1], max(2.5, proj[2] * 0.26), 0.3 + i * 0.08)
        if aim.target is None and aim.hint is not None:
            self._draw_hint(target, aim.hint, pulse)
        proj = cam.project(aim.x, aim.plane_y, aim.z)
        if proj is None:
            return
        sx, sy, ppm = proj
        squash = 0.36
        if aim.target is not None:
            # Namierzony komin: złote klamry kręcą się wokół wylotu.
            r = max(24.0, (CHIMNEY_RADIUS + 1.2) * ppm)
            glows.draw(target, (255, 180, 70), sx, sy, r * 1.5, 0.6 + 0.3 * pulse)
            for i in range(4):
                a0 = w.t * 2.2 + i * math.pi / 2
                pts = [(sx + math.cos(a0 + j * 0.16) * r, sy + math.sin(a0 + j * 0.16) * r * squash) for j in range(6)]
                pygame.draw.lines(target, STAR_GOLD, False, pts, 4)
            # Strzałka "tu wpadnie" nad namierzonym kominem.
            ay = sy - r * squash - 10 - pulse * 4
            pygame.draw.polygon(target, STAR_GOLD, [(sx - 9, ay - 10), (sx + 9, ay - 10), (sx, ay)])
            inner = r * 0.38
            pygame.draw.ellipse(target, (255, 240, 200), (sx - inner, sy - inner * squash, inner * 2, inner * 2 * squash), 2)
        else:
            r = max(12.0, CHIMNEY_RADIUS * ppm)
            glows.draw(target, (110, 120, 170), sx, sy, r * 1.2, 0.35 + 0.2 * pulse)
            pygame.draw.ellipse(target, color, (sx - r, sy - r * squash, r * 2, r * 2 * squash), 2)
            pygame.draw.circle(target, color, (sx, sy), 2)

    def _draw_hint(self, target: pygame.Surface, house: House, pulse: float) -> None:
        """Złota strzałka nad najbliższym czekającym domem: tam warto skręcić."""
        w = self.world
        proj = w.camera.project(house.chimney_x, house.chimney_top + 4.5 + pulse * 0.8, house.z)
        if proj is None:
            return
        sx, sy, ppm = proj
        size = max(9.0, min(18.0, ppm * 0.9))
        w.lib.glows.draw(target, (255, 170, 60), sx, sy, size * 2.2, 0.5)
        pygame.draw.polygon(target, STAR_GOLD, [(sx - size, sy - size * 0.6), (sx + size, sy - size * 0.6), (sx, sy + size * 0.7)])
        pygame.draw.polygon(target, (255, 244, 210), [(sx - size * 0.45, sy - size * 0.35), (sx + size * 0.45, sy - size * 0.35), (sx, sy + size * 0.2)])


def _depth_key(e: Entity) -> float:
    return e.z
