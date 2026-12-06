"""Obiekty świata. Każdy zna swoją pozycję w metrach i umie się narysować przez kamerę.

Logika kolizji i zdarzeń jest w World. Tutaj są tylko stan, ruch i rysowanie.
pygame.draw.ellipse: https://pyga.me/docs/ref/draw.html#pygame.draw.ellipse
Flagi mieszania (BLEND_RGB_ADD): https://pyga.me/docs/ref/special_flags_list.html
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame

from nocny_lot.art.characters import KRAMPUS_EYES
from nocny_lot.art.items import GIFT_TUMBLE_FRAMES, STAR_SPIN_FRAMES
from nocny_lot.art.library import HouseInfo, TowerInfo
from nocny_lot.art.paint import mix
from nocny_lot.config import CHIMNEY_RADIUS, GRAVITY, SCREEN_W, STAR_GOLD
from nocny_lot.core.camera import Camera
from nocny_lot.core.glow import GlowCache, soft_column
from nocny_lot.core.sprites import SpriteBank, fog_amount

if TYPE_CHECKING:
    from nocny_lot.world.world import World

Color = tuple[int, int, int]
CULL_MARGIN = 120


@dataclass(slots=True)
class RenderContext:
    camera: Camera
    bank: SpriteBank
    glows: GlowCache
    t: float
    fog: Color


_COLUMN_CACHE: dict[tuple[int, int, int], pygame.Surface] = {}


def _light_column(width: float, height: float, brightness: float) -> pygame.Surface:
    # Kwantyzacja rozmiaru (co 4 px / 16 px) i jasności (4 poziomy) trzyma cache w ryzach.
    key = (max(4, int(width / 4) * 4), max(16, int(height / 16) * 16), max(1, round(brightness * 4)))
    surf = _COLUMN_CACHE.get(key)
    if surf is None:
        k = key[2] / 4
        surf = soft_column(key[0], key[1], (int(255 * k), int(190 * k), int(80 * k)))
        _COLUMN_CACHE[key] = surf
    return surf


def _on_screen(sx: float, half_width_px: float) -> bool:
    return -half_width_px - CULL_MARGIN < sx < SCREEN_W + half_width_px + CULL_MARGIN


class Entity:
    __slots__ = ("alive", "x", "y", "z")

    def __init__(self, x: float, y: float, z: float) -> None:
        self.x, self.y, self.z = x, y, z
        self.alive = True

    def update(self, dt: float, world: World) -> None:
        pass

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        pass

    def _blit(self, target: pygame.Surface, ctx: RenderContext, key: str, glow_key: str | None = None) -> tuple[float, float, float] | None:
        proj = ctx.camera.project(self.x, self.y, self.z)
        if proj is None:
            return None
        sx, sy, ppm = proj
        if not _on_screen(sx, ppm * 4):
            return None
        ctx.bank.draw(target, key, sx, sy, ppm)
        if glow_key:
            ctx.bank.draw(target, glow_key, sx, sy, ppm)
        return proj


# --- Zabudowa --------------------------------------------------------------------

class House(Entity):
    __slots__ = ("delivered_t", "info", "key", "phase", "side", "variant", "waiting")

    def __init__(self, x: float, z: float, variant: int, side: int, info: HouseInfo, waiting: bool, phase: float) -> None:
        super().__init__(x, 0.0, z)
        self.variant, self.side, self.info = variant, side, info
        self.waiting = waiting
        self.delivered_t = 0.0
        self.key = f"house_{variant}_{side}"
        self.phase = phase

    @property
    def chimney_x(self) -> float:
        return self.x + self.info.chimney_dx

    @property
    def chimney_top(self) -> float:
        return self.info.chimney_top

    def mark_delivered(self) -> None:
        self.waiting = False
        self.delivered_t = 2.5

    def update(self, dt: float, world: World) -> None:
        if self.delivered_t > 0:
            self.delivered_t = max(0.0, self.delivered_t - dt)

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        proj = ctx.camera.project(self.x, 0.0, self.z)
        if proj is None:
            return
        sx, sy, ppm = proj
        if not _on_screen(sx, ppm * 6):
            return
        bank = ctx.bank
        bank.draw(target, self.key, sx, sy, ppm)
        lit = self.waiting or self.delivered_t > 0
        bank.draw(target, f"{self.key}_glow" if lit else f"{self.key}_dim", sx, sy, ppm)

        cx = sx + self.info.chimney_dx * ppm
        cy = sy - self.info.chimney_top * ppm
        dist = self.z - ctx.camera.z
        fog = fog_amount(dist)
        if self.waiting:
            pulse = 0.5 + 0.5 * math.sin(ctx.t * 4.0 + self.phase)
            brightness = max(0.35, 1.0 - fog) * (0.7 + 0.3 * pulse)
            # Smuga gaśnie, gdy dom jest już pod saniami (tam i tak nie da się trafić).
            near_fade = min(1.0, max(0.0, (dist - 22.0) / 30.0))
            if near_fade > 0.05:
                col = _light_column(max(3.0, 1.7 * ppm), max(10.0, min(16.0 * ppm, 420.0)), brightness * near_fade)
                target.blit(col, (cx - col.get_width() / 2, cy - col.get_height()), special_flags=pygame.BLEND_RGB_ADD)
            r = (CHIMNEY_RADIUS + 0.35 * pulse) * ppm
            if r > 2:
                ring_col = mix(STAR_GOLD, ctx.fog, fog * 0.6)
                pygame.draw.ellipse(target, ring_col, (cx - r, cy - r * 0.32, r * 2, r * 0.64), max(1, int(ppm * 0.14)))
            ctx.glows.draw(target, (255, 170, 60), cx, cy, max(3.0, ppm * 1.4), brightness)
        else:
            if self.delivered_t > 0:
                k = self.delivered_t / 2.5
                ctx.glows.draw(target, (255, 210, 120), cx, cy - ppm * (1.0 - k) * 3, max(3.0, ppm * 2.2 * k), k)
            if 25 < dist < 170:
                # Dym z kominów domów, które już śpią: kołysze się na wietrze.
                sway = math.sin(ctx.t * 0.9 + self.phase) * 0.25 * ppm
                ctx.bank.draw(target, f"smoke_{int(self.phase * 7) % 3}", cx + sway, cy - ppm * 0.1, ppm)


class Tree(Entity):
    __slots__ = ("glow_key", "key")

    def __init__(self, x: float, z: float, variant: int, has_glow: bool) -> None:
        super().__init__(x, 0.0, z)
        self.key = f"tree_{variant}"
        self.glow_key = f"{self.key}_glow" if has_glow else None

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        self._blit(target, ctx, self.key, self.glow_key)


class Tower(Entity):
    __slots__ = ("glow_key", "info", "key")

    def __init__(self, x: float, z: float, kind: str, variant: int, info: TowerInfo) -> None:
        super().__init__(x, 0.0, z)
        self.key = f"tower_{kind}_{variant}"
        self.glow_key = f"{self.key}_glow" if info.has_glow else None
        self.info = info

    def collides(self, px: float, py: float, pz: float, margin: float = 1.0) -> bool:
        """Czy punkt jest w bryle wieży; margin=1 dla sań, 0 dla prezentów."""
        half_depth = min(self.info.width, 6.0) / 2 + 0.8 * margin
        return abs(pz - self.z) < half_depth and abs(px - self.x) < self.info.width / 2 + 1.1 * margin and py < self.info.height + 0.4 * margin

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        proj = ctx.camera.project(self.x, 0.0, self.z)
        if proj is None:
            return
        sx, sy, ppm = proj
        if not _on_screen(sx, ppm * self.info.width):
            return
        ctx.bank.draw(target, self.key, sx, sy, ppm)
        if self.glow_key:
            ctx.bank.draw(target, self.glow_key, sx, sy, ppm)


# --- Zagrożenia w powietrzu -----------------------------------------------------

class Drone(Entity):
    __slots__ = ("amp", "freq", "phase", "radius", "vx", "vy", "x0")

    def __init__(self, x: float, y: float, z: float, amp: float, freq: float, phase: float) -> None:
        super().__init__(x, y, z)
        self.x0, self.amp, self.freq, self.phase = x, amp, freq, phase
        self.radius = 1.5
        self.vx = self.vy = 0.0

    def update(self, dt: float, world: World) -> None:
        t = world.t
        self.vx = math.cos(t * self.freq + self.phase) * self.amp * self.freq
        self.vy = math.cos(t * 2.3 + self.phase) * 0.8
        self.x = self.x0 + math.sin(t * self.freq + self.phase) * self.amp
        self.y += self.vy * dt

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        proj = self._blit(target, ctx, f"drone_{int(ctx.t * 24) % 2}")
        if proj is None:
            return
        sx, sy, ppm = proj
        blink = 0.6 + 0.4 * math.sin(ctx.t * 9.0 + self.phase)
        fog = fog_amount(self.z - ctx.camera.z)
        ctx.glows.draw(target, (255, 50, 50), sx, sy + ppm * 0.22, max(4.0, ppm * 0.9), blink * (1.0 - fog * 0.6))


class CrowFlock(Entity):
    """Stado wron leci w poprzek trasy. Każdy ptak to osobny cel do trafienia śnieżką."""

    __slots__ = ("birds", "vx")

    def __init__(self, x: float, y: float, z: float, vx: float, count: int, rng: random.Random) -> None:
        super().__init__(x, y, z)
        self.vx = vx
        self.birds = [[rng.uniform(-3, 3), rng.uniform(-1.5, 1.5), rng.uniform(-2.5, 2.5), rng.uniform(0, math.tau), True] for _ in range(count)]

    def bird_positions(self, t: float):
        for bird in self.birds:
            if bird[4]:
                dx, dy, dz, phase, _ = bird
                yield bird, self.x + dx, self.y + dy + math.sin(t * 3.0 + phase) * 0.4, self.z + dz

    def update(self, dt: float, world: World) -> None:
        self.x += self.vx * dt
        if abs(self.x) > 60 or not any(b[4] for b in self.birds):
            self.alive = False

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        cam = ctx.camera
        for bird, bx, by, bz in self.bird_positions(ctx.t):
            proj = cam.project(bx, by, bz)
            if proj is None:
                continue
            sx, sy, ppm = proj
            frame = int((ctx.t * 6.0 + bird[3]) % 2)
            ctx.bank.draw(target, f"crow_{frame}", sx, sy, ppm)


class Strike:
    __slots__ = ("bolt", "variant", "warn", "x", "z")

    def __init__(self, x: float, z: float, variant: int) -> None:
        self.x, self.z = x, z
        self.warn = 1.05
        self.bolt = 0.0
        self.variant = variant


class StormCell(Entity):
    CLOUD_Y = 40.0

    __slots__ = ("clouds", "length", "rng", "strikes", "timer", "width", "wind_dir")

    def __init__(self, x: float, z: float, width: float, length: float, rng: random.Random) -> None:
        super().__init__(x, self.CLOUD_Y, z)
        self.width, self.length = width, length
        self.wind_dir = rng.choice((-1.0, 1.0))
        self.strikes: list[Strike] = []
        self.timer = 0.6
        self.rng = rng
        self.clouds = [(rng.uniform(-width / 2, width / 2), rng.uniform(0, length), rng.randrange(3)) for _ in range(5)]

    def contains(self, px: float, pz: float) -> bool:
        return self.z - 30 < pz < self.z + self.length and abs(px - self.x) < self.width / 2 + 10

    def update(self, dt: float, world: World) -> None:
        p = world.player
        for s in self.strikes:
            if s.warn > 0:
                s.warn -= dt
                if s.warn <= 0:
                    s.bolt = 0.32
                    world.on_lightning(s)
            else:
                s.bolt -= dt
        self.strikes = [s for s in self.strikes if s.warn > 0 or s.bolt > 0]
        if self.contains(p.x, p.z) and p.z < self.z + self.length - 40:
            self.timer -= dt
            if self.timer <= 0:
                self.timer = self.rng.uniform(1.1, 1.8)
                lead = p.x + p.vx * 0.5 + self.rng.uniform(-2.5, 2.5)
                self.strikes.append(Strike(lead, p.z + p.speed * 1.12, self.rng.randrange(3)))
                world.emit("lightning_warn", lead, p.y, p.z)

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        cam = ctx.camera
        for dx, dz, variant in self.clouds:
            proj = cam.project(self.x + dx, self.CLOUD_Y, self.z + dz)
            if proj:
                ctx.bank.draw(target, f"cloud_{variant}", proj[0], proj[1], proj[2])
        for s in self.strikes:
            if s.warn > 0:
                ground = cam.project(s.x, 0.0, s.z)
                top = cam.project(s.x, self.CLOUD_Y, s.z)
                if ground and top:
                    pulse = 0.5 + 0.5 * math.sin(s.warn * 30)
                    r = 2.6 * ground[2]
                    pygame.draw.ellipse(target, (255, 90, 90), (ground[0] - r, ground[1] - r * 0.3, r * 2, r * 0.6), max(1, int(ground[2] * 0.2)))
                    ctx.glows.draw(target, (120, 140, 255), top[0], top[1], max(6.0, top[2] * 4), 0.4 + pulse * 0.4)
            elif s.bolt > 0:
                proj = cam.project(s.x, self.CLOUD_Y, s.z)
                if proj:
                    surf = ctx.bank.get(f"bolt_{s.variant}", proj[2])
                    target.blit(surf, (proj[0] - surf.get_width() / 2, proj[1]), special_flags=pygame.BLEND_RGB_ADD)


# --- Przedmioty ----------------------------------------------------------------------

class Star(Entity):
    __slots__ = ("base_y", "phase")

    def __init__(self, x: float, y: float, z: float, phase: float) -> None:
        super().__init__(x, y, z)
        self.phase = phase
        self.base_y = y

    def update(self, dt: float, world: World) -> None:
        p = world.player
        dx, dy, dz = p.x - self.x, p.y - self.y, p.z + 1.5 - self.z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist < p.stats.magnet_radius:
            pull = min(1.0, dt * 9.0)
            self.x += dx * pull
            self.y += dy * pull
            self.z += dz * pull
        else:
            self.y = self.base_y + math.sin(world.t * 2.2 + self.phase) * 0.35

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        frame = int((ctx.t * 1.3 + self.phase) * STAR_SPIN_FRAMES) % STAR_SPIN_FRAMES
        self._blit(target, ctx, f"star_{frame}", f"star_{frame}_glow")


class Pickup(Entity):
    __slots__ = ("base_y", "kind", "phase")

    def __init__(self, kind: str, x: float, y: float, z: float, phase: float) -> None:
        super().__init__(x, y, z)
        self.kind, self.phase, self.base_y = kind, phase, y

    def update(self, dt: float, world: World) -> None:
        self.y = self.base_y + math.sin(world.t * 2.0 + self.phase) * 0.5

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        self._blit(target, ctx, self.kind, f"{self.kind}_glow")


# --- Pociski ------------------------------------------------------------------

class Gift(Entity):
    __slots__ = ("age", "color", "prev_y", "raw_error", "spin", "target", "vx", "vy", "vz")

    def __init__(self, pos, vel, color: int, raw_error: float, target: House | None = None) -> None:
        super().__init__(*pos)
        self.vx, self.vy, self.vz = vel
        self.color = color
        self.target = target  # komin "zarezerwowany" dla tego prezentu
        self.spin = random.random() * GIFT_TUMBLE_FRAMES
        self.raw_error = raw_error
        self.prev_y = self.y
        self.age = 0.0

    def update(self, dt: float, world: World) -> None:
        self.prev_y = self.y
        self.vy -= GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.spin += dt * 14.0
        self.age += dt

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        self._blit(target, ctx, f"gift_{self.color}_{int(self.spin) % GIFT_TUMBLE_FRAMES}")


class Snowball(Entity):
    __slots__ = ("life", "vx", "vy", "vz")

    def __init__(self, pos, vel) -> None:
        super().__init__(*pos)
        self.vx, self.vy, self.vz = vel
        self.life = 1.3

    def update(self, dt: float, world: World) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.life -= dt
        if self.life <= 0 or self.y < 0:
            self.alive = False

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        self._blit(target, ctx, "snowball", "snowball_glow")


class Coal(Entity):
    __slots__ = ("radius", "vx", "vy", "vz")

    def __init__(self, pos, vel) -> None:
        super().__init__(*pos)
        self.vx, self.vy, self.vz = vel
        self.radius = 1.0

    def update(self, dt: float, world: World) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        if self.z < world.player.z - 2.0:
            self.alive = False  # minął sanie: znika, zamiast przelatywać przez kamerę

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        self._blit(target, ctx, "coal", "coal_glow")


class Krampus(Entity):
    MAX_HP = 20
    RADIUS = 3.2

    __slots__ = ("attack_t", "entering", "flash", "hp", "rel_z", "rng", "summoned", "t0", "throw_pose", "vx", "vy")

    def __init__(self, player_z: float, rng: random.Random) -> None:
        super().__init__(0.0, 26.0, player_z + 170.0)
        self.hp = self.MAX_HP
        self.rel_z = 170.0
        self.attack_t = 3.0
        self.throw_pose = 0.0
        self.flash = 0.0
        self.summoned = False
        self.entering = True
        self.t0 = 0.0
        self.rng = rng
        self.vx = self.vy = 0.0

    @property
    def phase(self) -> int:
        ratio = self.hp / self.MAX_HP
        return 1 if ratio > 0.6 else 2 if ratio > 0.3 else 3

    @property
    def center(self) -> tuple[float, float, float]:
        return self.x, self.y + 3.2, self.z

    def update(self, dt: float, world: World) -> None:
        p = world.player
        self.t0 += dt
        target_rel = 48.0 + math.sin(self.t0 * 0.6) * 5.0
        self.rel_z += (target_rel - self.rel_z) * min(1.0, dt * (0.8 if self.entering else 2.0))
        if self.entering and self.rel_z < 60:
            self.entering = False
            world.emit("boss_arrive", self.x, self.y, self.z)
        speed_k = 1.0 + (self.phase - 1) * 0.35
        old_x, old_y = self.x, self.y
        self.x = math.sin(self.t0 * 0.55 * speed_k) * 15.0 + math.sin(self.t0 * 1.7) * 3.0
        self.y = 22.0 + math.sin(self.t0 * 0.9 * speed_k) * 5.0
        if dt > 0:
            self.vx, self.vy = (self.x - old_x) / dt, (self.y - old_y) / dt
        self.z = p.z + self.rel_z
        self.flash = max(0.0, self.flash - dt)
        self.throw_pose = max(0.0, self.throw_pose - dt)
        if self.entering:
            return
        self.attack_t -= dt
        if self.attack_t <= 0:
            self.attack_t = (2.3, 1.7, 1.15)[self.phase - 1] + self.rng.uniform(-0.2, 0.3)
            self.throw_pose = 0.35
            world.krampus_throw(self, (1, 3, 5)[self.phase - 1])
        if self.phase >= 2 and not self.summoned:
            self.summoned = True
            world.summon_drones(4)
            world.emit("boss_summon", self.x, self.y, self.z)

    def take_hit(self) -> bool:
        self.hp -= 1
        self.flash = 0.12
        return self.hp <= 0

    def draw(self, target: pygame.Surface, ctx: RenderContext) -> None:
        frame = 1 if self.throw_pose > 0 else 0
        proj = self._blit(target, ctx, f"krampus_{frame}")
        if proj is None:
            return
        sx, sy, ppm = proj
        if self.flash > 0:
            ctx.bank.draw(target, f"krampus_{frame}_flash", sx, sy, ppm)
        pulse = 0.75 + 0.25 * math.sin(ctx.t * 7.0)
        for ex, ey in KRAMPUS_EYES:
            ctx.glows.draw(target, (255, 40, 30), sx + ex * ppm, sy + ey * ppm * 0.98, max(3.0, ppm * 0.55), pulse)
