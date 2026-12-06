"""Świat jednej nocy: aktualizacja obiektów, kolizje, doręczanie prezentów i rysowanie sceny 2.5D."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace

import pygame

from nocny_lot.art.characters import LANTERN_OFFSET, SLEIGH_ANCHOR
from nocny_lot.art.library import ArtLibrary
from nocny_lot.art.palette import PALETTES
from nocny_lot.config import (
    CENTER_X,
    CHIMNEY_RADIUS,
    HORIZON_Y,
    DRAW_DISTANCE,
    NEAR_PLANE,
    PERFECT_RADIUS,
    REFERENCE_CHIMNEY_Y,
    SLEIGH_PPM,
    SNOWBALL_SPEED,
    SNOW,
    STAR_GOLD,
)
from nocny_lot.core.camera import Camera
from nocny_lot.core.easing import lerp_color as mix_color
from nocny_lot.core.particles import ParticleSystem
from nocny_lot.gameplay import throwing
from nocny_lot.gameplay.session import BOSS_DOWN_POINTS, BOSS_HIT_POINTS, CROW_POINTS, DRONE_POINTS, Session
from nocny_lot.gameplay.sleigh import SNOWBALL_COOLDOWN, THROW_COOLDOWN, Sleigh
from nocny_lot.gameplay.upgrades import SleighStats
from nocny_lot.world.entities import (
    Coal,
    CrowFlock,
    Drone,
    Entity,
    Gift,
    House,
    Krampus,
    Pickup,
    RenderContext,
    Snowball,
    Star,
    StormCell,
    Strike,
    Tower,
)
from nocny_lot.world.generator import ENDLESS_RAMP, WorldGenerator
from nocny_lot.world.nights import NightDef
from nocny_lot.world.weather import Snowfall

PLAYER_RADIUS = 1.3
BOSS_SPAWN_Z = 260.0
THROW_BUFFER = 0.3       # ile sekund wciśnięty rzut czeka na namierzenie komina
LOCK_DEPTH_WEIGHT = 0.5  # błąd w głąb liczy się o połowę słabiej niż w bok
MOUSE_LOCK_PX = 72       # promień namierzania kursorem myszy [px]
SACK_GIFTS = 6
GOLD_SPARKS = ((255, 201, 74), (255, 236, 170), (255, 150, 60))
TRAIL_COLORS = ((255, 214, 120), (255, 190, 90))
BOOST_TRAIL = ((120, 230, 255), (200, 250, 255))


@dataclass(slots=True)
class Controls:
    ax: float = 0.0
    ay: float = 0.0
    boost: bool = False
    throw: bool = False
    snowball: bool = False
    aim_screen: tuple[float, float] | None = None


@dataclass(slots=True)
class Event:
    kind: str
    x: float
    y: float
    z: float
    value: int = 0
    flag: bool = False


@dataclass(slots=True)
class AimPreview:
    x: float
    z: float
    plane_y: float
    assist: bool                       # True: komin namierzony, prezent na pewno trafi
    path: list[tuple[float, float, float]]
    target: House | None = None
    hint: House | None = None          # najbliższy czekający dom (podpowiedź kierunku)


@dataclass(slots=True)
class Shockwave:
    """Złoty pierścień rozchodzący się od komina po doręczeniu."""

    x: float
    y: float
    z: float
    t: float = 0.0
    life: float = 0.7


class World:
    def __init__(self, lib: ArtLibrary, night: NightDef, stats: SleighStats, seed: int, demo: bool = False) -> None:
        if demo:
            night = replace(night, tower_rate=0.0, drone_rate=0.0, crow_rate=0.0, storm_rate=0.0, boss=False, length=float("inf"))
        self.lib = lib
        self.night = night
        self.demo = demo
        self.art = lib.use_palette(PALETTES[night.palette], night.roads)
        self.rng = random.Random(seed)
        self.camera = Camera()
        self.player = Sleigh(stats, night.speed)
        if night.boss:
            self.player.snow_regen_mult = 2.0
        self.camera.snap_to(self.player.x, self.player.y, self.player.z)
        self.session = Session(night.target)
        self.particles = ParticleSystem(lib.glows, self.rng)
        self.snow = Snowfall(night.snow, lib.glows, seed)
        self.generator = WorldGenerator(night, self.art, self.rng)

        self.entities: list[Entity] = []
        self.houses: list[House] = []
        self.towers: list[Tower] = []
        self.drones: list[Drone] = []
        self.flocks: list[CrowFlock] = []
        self.storms: list[StormCell] = []
        self.stars: list[Star] = []
        self.pickups: list[Pickup] = []
        self.gifts: list[Gift] = []
        self.snowballs: list[Snowball] = []
        self.coals: list[Coal] = []
        self._typed: dict[type, list] = {
            House: self.houses, Tower: self.towers, Drone: self.drones, CrowFlock: self.flocks,
            StormCell: self.storms, Star: self.stars, Pickup: self.pickups, Gift: self.gifts,
            Snowball: self.snowballs, Coal: self.coals,
        }
        self.krampus: Krampus | None = None
        self.boss_defeated = False
        self.throw_buffer = 0.0
        self.shockwaves: list[Shockwave] = []
        self._ghosts: dict[int, pygame.Surface] = {}  # półprzezroczyste klatki sań (cache)
        self.events: list[Event] = []
        self.t = 0.0
        self.wind = 0.0
        self.flash = 0.0
        self.outcome: str | None = None
        self.aim: AimPreview | None = None
        self.generator.fill(self, DRAW_DISTANCE + 40)

    # --- rejestr ------------------------------------------------------------------
    def add(self, entity: Entity) -> None:
        self.entities.append(entity)
        typed = self._typed.get(type(entity))
        if typed is not None:
            typed.append(entity)

    def emit(self, kind: str, x: float, y: float, z: float, value: int = 0, flag: bool = False) -> None:
        self.events.append(Event(kind, x, y, z, value, flag))

    def drain_events(self) -> list[Event]:
        events, self.events = self.events, []
        return events

    @property
    def base_speed(self) -> float:
        if self.night.endless:
            return self.night.speed + 14.0 * min(1.0, self.player.z / ENDLESS_RAMP)
        return self.night.speed

    @property
    def progress(self) -> float:
        if self.night.endless or self.demo:
            return 0.0
        return min(1.0, self.player.z / self.night.length)

    # --- aktualizacja ---------------------------------------------------------
    def update(self, dt: float, controls: Controls) -> None:
        self.t += dt
        p = self.player
        if self.demo:
            controls = self._autopilot()

        self.wind = self._wind()
        prev_cam = (self.camera.x, self.camera.y)
        p.update(dt, controls.ax, controls.ay, controls.boost, self.base_speed, self.wind)
        self.camera.follow(p.x, p.y, p.z, dt)
        self.session.distance = p.z
        self.session.time += dt
        self.generator.fill(self, p.z + DRAW_DISTANCE)

        if self.night.boss and self.krampus is None and not self.boss_defeated and p.z > BOSS_SPAWN_Z:
            self.krampus = Krampus(p.z, random.Random(self.rng.random()))
            self.add(self.krampus)

        self._handle_throw(dt, controls)
        if controls.snowball and p.can_snowball():
            self._throw_snowball(controls.aim_screen)

        for e in self.entities:
            e.update(dt, self)
        self._update_gifts(dt)
        self._update_snowballs(dt)
        self._collide()
        self._emit_trail()
        self.particles.update(dt)
        for wave in self.shockwaves:
            wave.t += dt
        self.shockwaves = [w for w in self.shockwaves if w.t < w.life]
        cam_vx = (self.camera.x - prev_cam[0]) / dt if dt > 0 else 0.0
        cam_vy = (self.camera.y - prev_cam[1]) / dt if dt > 0 else 0.0
        self.snow.update(dt, p.speed, cam_vx, cam_vy, self.wind)
        self._cull()
        self.aim = self._aim_preview(controls.aim_screen)
        self.flash = max(0.0, self.flash - dt * 3.0)
        self._check_outcome()

    def _autopilot(self) -> Controls:
        t = self.t
        throw = bool(self.aim and self.aim.assist and self.rng.random() < 0.08)
        self.player.gifts = max(self.player.gifts, 5)
        return Controls(ax=math.sin(t * 0.37) * 0.7 + math.sin(t * 1.1) * 0.2, ay=math.sin(t * 0.23) * 0.4, throw=throw)

    def _wind(self) -> float:
        wind = 0.0
        if self.night.wind:
            wind += math.sin(self.t * 0.33) * 8.0 + math.sin(self.t * 0.91) * 3.0
        p = self.player
        for storm in self.storms:
            if storm.contains(p.x, p.z):
                wind += storm.wind_dir * 11.0
        return wind

    def _check_outcome(self) -> None:
        if self.outcome or self.demo:
            return
        p = self.player
        if not p.alive:
            self.outcome = "crashed"
        elif self.boss_defeated:
            self.outcome = "boss_down"
        elif not self.night.endless and p.z >= self.night.length:
            self.outcome = "dawn"

    def _cull(self) -> None:
        """Usuwa obiekty zniszczone i te, które zostały za kamerą."""
        limit = self.camera.z - 6.0

        def keep(e: Entity) -> bool:
            if not e.alive:
                return False
            if isinstance(e, StormCell):
                return e.z + e.length > limit
            return isinstance(e, Krampus) or e.z > limit

        self.entities = [e for e in self.entities if keep(e)]
        for items in self._typed.values():
            items[:] = [e for e in items if keep(e)]

    # --- rzuty ------------------------------------------------------------------
    def _throw_origin(self) -> tuple[float, float, float]:
        p = self.player
        return p.x, p.y - 0.3, p.z + 1.0

    def _initial_velocity(self, aim_screen: tuple[float, float] | None) -> tuple[float, float, float]:
        p = self.player
        origin = self._throw_origin()
        if aim_screen is not None:
            hit = self.camera.ray_to_plane(aim_screen[0], aim_screen[1], REFERENCE_CHIMNEY_Y)
            if hit is not None:
                return throwing.velocity_to(origin, hit[0], hit[1], REFERENCE_CHIMNEY_Y, p.speed)
            return throwing.velocity_to(origin, p.x, p.z + 200, REFERENCE_CHIMNEY_Y, p.speed)
        return throwing.keyboard_velocity(p.vx, p.speed)

    def _in_throw_range(self, origin: tuple[float, float, float], vy: float, house: House) -> bool:
        """Czy komin da się trafić fizycznie wiarygodnym rzutem (bez "teleportu" prezentu)."""
        t = throwing.fall_time(origin[1], house.chimney_top, vy)
        if t <= 0:
            return False
        vz = (house.z - origin[2]) / t
        speed = self.player.speed
        if not (speed + throwing.MIN_FORWARD <= vz <= speed + throwing.MAX_FORWARD + 12 and abs(house.chimney_x - origin[0]) / t < 26):
            return False
        return not self._path_blocked(origin, self._steer(origin, (0.0, vy, 0.0), house), t)

    def _path_blocked(self, origin, vel, t_end: float) -> bool:
        """Czy tor prezentu przechodzi przez wieżę (komina za wieżowcem nie da się namierzyć)."""
        if not self.towers:
            return False
        return any(t.collides(x, y, z, 0.0) for x, y, z in throwing.trajectory(origin, vel, t_end, 24) for t in self.towers)

    def _lock_target(self, aim_screen: tuple[float, float] | None, origin, vel) -> tuple[House | None, float]:
        """Namierzanie komina. Zwraca dom i "surowy" błąd celowania w metrach (do oceny Idealnie!).

        Klawiatura: komin w promieniu przechwytu od przewidywanego miejsca lądowania; błąd w głąb
        liczymy słabiej, bo trafienie w moment rzutu jest trudniejsze niż ustawienie sań w bok.
        Mysz: komin najbliżej kursora na ekranie.
        """
        p = self.player
        capture = CHIMNEY_RADIUS + p.stats.assist_radius
        claimed = {g.target for g in self.gifts if g.alive and g.target is not None}
        best, best_score, best_raw = None, math.inf, math.inf
        for h in self.houses:
            if not h.waiting or h in claimed or not p.z + 6 < h.z < p.z + 130 or not self._in_throw_range(origin, vel[1], h):
                continue
            if aim_screen is not None:
                proj = self.camera.project(h.chimney_x, h.chimney_top, h.z)
                if proj is None:
                    continue
                dist_px = math.hypot(proj[0] - aim_screen[0], proj[1] - aim_screen[1])
                if dist_px < max(MOUSE_LOCK_PX, capture * proj[2]) and dist_px < best_score:
                    best, best_score, best_raw = h, dist_px, dist_px / proj[2]
            else:
                lx, lz, _ = throwing.predict(origin, vel, h.chimney_top)
                dx, dz = lx - h.chimney_x, lz - h.z
                score = math.hypot(dx, dz * LOCK_DEPTH_WEIGHT)
                if score < capture and score < best_score:
                    best, best_score, best_raw = h, score, math.hypot(dx, dz)
        return best, best_raw

    def _sticky_target(self, origin, vel) -> tuple[House | None, float]:
        """Komin namierzony w poprzedniej klatce: jeśli celownik go pokazał, rzut ma trafić,
        nawet gdy sanie właśnie lekko wyjechały poza promień przechwytu."""
        target = self.aim.target if self.aim is not None else None
        if target is None or not target.waiting or not self._in_throw_range(origin, vel[1], target):
            return None, math.inf
        if any(g.alive and g.target is target for g in self.gifts):
            return None, math.inf
        lx, lz, _ = throwing.predict(origin, vel, target.chimney_top)
        return target, math.hypot(lx - target.chimney_x, lz - target.z)

    @staticmethod
    def _steer(origin, vel, house: House) -> tuple[float, float, float]:
        t = throwing.fall_time(origin[1], house.chimney_top, vel[1])
        return (house.chimney_x - origin[0]) / t, vel[1], (house.z - origin[2]) / t

    def _hint_target(self, exclude: House | None) -> House | None:
        """Najbliższy czekający dom przed saniami: podpowiedź, dokąd skręcić."""
        p = self.player
        best, best_score = None, math.inf
        claimed = {g.target for g in self.gifts if g.alive}
        for h in self.houses:
            if h is exclude or h in claimed or not h.waiting or not p.z + 28 < h.z < p.z + 140:
                continue
            score = (h.z - p.z) + abs(h.chimney_x - p.x) * 1.4
            if score < best_score:
                best, best_score = h, score
        return best

    def _handle_throw(self, dt: float, controls: Controls) -> None:
        """Bufor rzutu: wciśnięcie chwilę za wcześnie czeka na namierzenie komina.

        Wciśnięcia w trakcie odnowienia rzutu nie są kolejkowane, inaczej szybkie
        "klepanie" Spacji wyrzucałoby prezenty w próżnię.
        """
        if controls.throw and self.player.throw_cd <= 0:
            self.throw_buffer = THROW_BUFFER
        if self.throw_buffer <= 0:
            return
        self.throw_buffer -= dt
        locked = self.aim is not None and self.aim.target is not None
        if self.player.can_throw() and (locked or self.throw_buffer <= 0):
            self.throw_buffer = 0.0
            self._throw(controls.aim_screen)

    def _throw(self, aim_screen: tuple[float, float] | None) -> None:
        p = self.player
        origin = self._throw_origin()
        vel = self._initial_velocity(aim_screen)
        house, raw = self._lock_target(aim_screen, origin, vel)
        if house is None:
            house, raw = self._sticky_target(origin, vel)
        if house is not None:
            vel = self._steer(origin, vel, house)
        p.gifts -= 1
        p.throw_cd = THROW_COOLDOWN
        self.add(Gift(origin, vel, self.rng.randrange(4), raw, house))
        self.emit("throw", *origin)

    def _aim_preview(self, aim_screen: tuple[float, float] | None) -> AimPreview | None:
        p = self.player
        if p.gifts <= 0 and not self.demo:
            return None
        origin = self._throw_origin()
        vel = self._initial_velocity(aim_screen)
        house, _raw = self._lock_target(aim_screen, origin, vel)
        if house is not None:
            vel = self._steer(origin, vel, house)
            plane = house.chimney_top
        else:
            plane = REFERENCE_CHIMNEY_Y
        x, z, t = throwing.predict(origin, vel, plane)
        return AimPreview(x, z, plane, house is not None, throwing.trajectory(origin, vel, t, 9), house, self._hint_target(house))

    def _update_gifts(self, dt: float) -> None:
        session = self.session
        for g in self.gifts:
            if not g.alive:
                continue
            # Prezent z namierzonym kominem leci "magicznym" torem: sprawdzamy tylko jego cel,
            # więc nie zahaczy o dach sąsiedniego domu w tym samym rzędzie.
            candidates = (g.target,) if g.target is not None else self.houses
            for h in candidates:
                if abs(h.z - g.z) > 4.5 or abs(h.chimney_x - g.x) > 3.5:
                    continue
                top = h.chimney_top
                if g.prev_y >= top > g.y:
                    k = (g.prev_y - top) / max(1e-6, g.prev_y - g.y)
                    cx = g.x - g.vx * dt * (1 - k)
                    cz = g.z - g.vz * dt * (1 - k)
                    dist = math.hypot(cx - h.chimney_x, cz - h.z)
                    if dist <= CHIMNEY_RADIUS:
                        g.alive = False
                        if h.waiting:
                            raw = g.raw_error if math.isfinite(g.raw_error) else dist
                            perfect = raw < PERFECT_RADIUS
                            h.mark_delivered()
                            points = session.deliver(perfect)
                            self.emit("delivered", h.chimney_x, top, h.z, points, perfect)
                            self.particles.burst(h.chimney_x, top + 0.6, h.z, 34 if perfect else 22, 9.0, GOLD_SPARKS, 0.35, 1.0, -4.0)
                            self.shockwaves.append(Shockwave(h.chimney_x, top, h.z, life=0.9 if perfect else 0.7))
                        else:
                            session.miss()
                            self.emit("miss", g.x, g.y, g.z)
                        break
                if g.y < h.info.roof_top and abs(g.x - h.x) < h.info.width / 2 + 0.3 and abs(g.z - h.z) < 2.2:
                    g.alive = False
                    session.miss()
                    self.emit("miss", g.x, g.y, g.z)
                    self.particles.burst(g.x, g.y, g.z, 10, 5.0, ((200, 210, 240),), 0.25, 0.6, -10.0)
                    break
            if g.alive and any(t.collides(g.x, g.y, g.z, 0.0) for t in self.towers):
                g.alive = False
                session.miss()
                self.emit("miss", g.x, g.y, g.z)
                self.particles.burst(g.x, g.y, g.z, 12, 5.0, ((210, 220, 250),), 0.3, 0.7, -10.0)
            if g.alive and g.y < 0.3:
                g.alive = False
                session.miss()
                self.emit("miss", g.x, 0.3, g.z)
                self.particles.burst(g.x, 0.4, g.z, 12, 5.0, ((210, 220, 250),), 0.3, 0.7, -10.0)

    # --- śnieżki ---------------------------------------------------------------
    def _targets(self):
        """Cele dla śnieżek: (obiekt, x, y, z, promień, dane ptaka, vx, vy, vz względem gracza)."""
        speed = self.player.speed
        for d in self.drones:
            yield d, d.x, d.y, d.z, d.radius + 0.6, None, d.vx, d.vy, -speed
        for flock in self.flocks:
            for bird, bx, by, bz in flock.bird_positions(self.t):
                yield flock, bx, by, bz, 1.2, bird, flock.vx, 0.0, -speed
        for c in self.coals:
            yield c, c.x, c.y, c.z, c.radius + 0.6, None, c.vx, c.vy, c.vz - speed
        if self.krampus is not None:
            k = self.krampus
            kx, ky, kz = k.center
            yield k, kx, ky, kz, Krampus.RADIUS, None, k.vx, k.vy, 0.0

    def _auto_aim(self) -> tuple[float, float, float]:
        """Najbliższy cel w stożku przed saniami, z wyprzedzeniem ruchu celu (lead)."""
        p = self.player
        aim = (p.x + p.vx * 0.4, p.y + 0.3, p.z + 60.0)
        best = math.inf
        for _obj, x, y, z, _r, _bird, vx, vy, vz_rel in self._targets():
            dz = z - p.z
            if not (4 < dz < 95 and abs(x - p.x) < 4 + dz * 0.3 and abs(y - p.y) < 3 + dz * 0.25):
                continue
            score = dz + abs(x - p.x) * 2
            if score < best:
                # Liczymy w układzie sań: śnieżka dostaje ich prędkość do przodu, więc
                # celujemy tam, gdzie cel będzie względem sań po czasie lotu.
                t = dz / max(10.0, SNOWBALL_SPEED - vz_rel)
                best, aim = score, (x + vx * t, y + vy * t, z + vz_rel * t)
        return aim

    def _throw_snowball(self, aim_screen: tuple[float, float] | None) -> None:
        p = self.player
        origin = (p.x, p.y + 0.6, p.z + 1.5)
        if aim_screen is not None:
            tx, ty, tz = self.camera.ray_point(aim_screen[0], aim_screen[1], 70.0)
        else:
            tx, ty, tz = self._auto_aim()
        dx, dy, dz = tx - origin[0], ty - origin[1], tz - origin[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        vel = (dx / length * SNOWBALL_SPEED, dy / length * SNOWBALL_SPEED, dz / length * SNOWBALL_SPEED + p.speed)
        self.add(Snowball(origin, vel))
        p.snow_charges -= 1.0
        p.snow_cd = SNOWBALL_COOLDOWN
        self.emit("snowball", *origin)

    def _update_snowballs(self, dt: float) -> None:
        for s in self.snowballs:
            if not s.alive:
                continue
            px, py, pz = s.x - s.vx * dt, s.y - s.vy * dt, s.z - s.vz * dt
            for obj, x, y, z, radius, bird, *_velocity in self._targets():
                if not obj.alive or _segment_distance((px, py, pz), (s.x, s.y, s.z), (x, y, z)) > radius:
                    continue
                s.alive = False
                self._snowball_hit(obj, x, y, z, bird)
                break

    def _snowball_hit(self, obj: Entity, x: float, y: float, z: float, bird) -> None:
        session = self.session
        self.particles.burst(x, y, z, 16, 7.0, ((230, 240, 255), (180, 210, 255)), 0.3, 0.7, -8.0)
        if isinstance(obj, Krampus):
            if obj.take_hit():
                obj.alive = False
                self.boss_defeated = True
                points = session.add_points(BOSS_DOWN_POINTS)
                self.emit("boss_down", x, y, z, points)
                self.particles.burst(x, y, z, 120, 22.0, GOLD_SPARKS + ((255, 80, 80),), 0.6, 1.8, -3.0)
                self.camera.add_trauma(0.8)
            else:
                self.emit("boss_hit", x, y, z, session.add_points(BOSS_HIT_POINTS))
        elif isinstance(obj, CrowFlock):
            bird[4] = False
            self.emit("knockdown", x, y, z, session.knockdown(CROW_POINTS))
        elif isinstance(obj, Drone):
            obj.alive = False
            self.emit("knockdown", x, y, z, session.knockdown(DRONE_POINTS))
            self.particles.burst(x, y, z, 20, 10.0, ((255, 90, 70), (255, 200, 120)), 0.35, 0.8, -12.0)
        elif isinstance(obj, Coal):
            obj.alive = False
            self.emit("knockdown", x, y, z, session.knockdown(20))

    def krampus_throw(self, krampus: Krampus, count: int) -> None:
        p = self.player
        flight = 1.25
        ox, oy, oz = krampus.center
        for i in range(count):
            spread = (i - (count - 1) / 2) * 3.6
            tx = p.x + p.vx * 0.45 + spread
            ty = p.y + self.rng.uniform(-1.2, 1.2)
            tz = p.z + p.speed * flight
            self.add(Coal((ox, oy, oz), ((tx - ox) / flight, (ty - oy) / flight, (tz - oz) / flight)))
        self.emit("coal_throw", ox, oy, oz)

    def summon_drones(self, count: int) -> None:
        p = self.player
        for i in range(count):
            self.add(Drone(self.rng.uniform(-20, 20), p.y + self.rng.uniform(-4, 4), p.z + 110 + i * 14, self.rng.uniform(6, 12), self.rng.uniform(0.8, 1.4), self.rng.uniform(0, math.tau)))

    def on_lightning(self, strike: Strike) -> None:
        self.flash = 0.75
        self.camera.add_trauma(0.18)
        self.emit("lightning", strike.x, 0.0, strike.z)

    # --- kolizje z saniami ----------------------------------------------------
    def _collide(self) -> None:
        p = self.player
        if self.demo:
            return
        hit_by: tuple[float, float, float] | None = None
        if p.invuln <= 0:
            for t in self.towers:
                if t.collides(p.x, p.y, p.z):
                    hit_by = (p.x, p.y, p.z)
                    break
            for d in self.drones:
                if _dist((d.x, d.y, d.z), (p.x, p.y, p.z)) < d.radius + PLAYER_RADIUS:
                    d.alive = False
                    hit_by = (d.x, d.y, d.z)
            for flock in self.flocks:
                for bird, bx, by, bz in flock.bird_positions(self.t):
                    if _dist((bx, by, bz), (p.x, p.y, p.z)) < 0.7 + PLAYER_RADIUS:
                        bird[4] = False
                        hit_by = (bx, by, bz)
            for c in self.coals:
                if _dist((c.x, c.y, c.z), (p.x, p.y, p.z)) < c.radius + PLAYER_RADIUS:
                    c.alive = False
                    hit_by = (c.x, c.y, c.z)
            for storm in self.storms:
                for s in storm.strikes:
                    if s.bolt > 0 and abs(p.z - s.z) < 2.8 and abs(p.x - s.x) < 2.6:
                        hit_by = (s.x, p.y, s.z)
        if hit_by is not None and p.take_hit():
            self.session.crash()
            self.camera.add_trauma(0.7)
            self.emit("hit", *hit_by, value=p.hearts)
            self.particles.burst(p.x, p.y, p.z + 1.0, 26, 10.0, ((255, 90, 100), (255, 255, 255), (255, 200, 120)), 0.35, 0.8, -10.0)

        for star in self.stars:
            if _dist((star.x, star.y, star.z), (p.x, p.y, p.z)) < 1.9:
                star.alive = False
                self.emit("star", star.x, star.y, star.z, self.session.collect_star())
                self.particles.burst(star.x, star.y, star.z, 8, 5.0, GOLD_SPARKS, 0.22, 0.5, 0.0, inherit_vz=p.speed * 0.8)
        for item in self.pickups:
            if _dist((item.x, item.y, item.z), (p.x, p.y, p.z)) < 2.1:
                item.alive = False
                if item.kind == "sack":
                    p.gifts += SACK_GIFTS
                    self.emit("sack", item.x, item.y, item.z, SACK_GIFTS)
                else:
                    healed = p.heal()
                    self.emit("heart", item.x, item.y, item.z, int(healed))

    def _emit_trail(self) -> None:
        p = self.player
        rnd = self.rng.uniform
        colors = BOOST_TRAIL if p.boosting else TRAIL_COLORS
        for _ in range(3 if p.boosting else 1):
            side = self.rng.choice((-1.3, 1.3))
            self.particles.emit(p.x + side + rnd(-0.2, 0.2), p.y - 1.0, p.z - 0.5, rnd(-0.5, 0.5), rnd(-1.5, -0.3), p.speed * 0.25, rnd(0.5, 0.9), rnd(0.12, 0.22), colors[self.rng.randrange(2)], 0.0, 1.0)

    # --- rysowanie --------------------------------------------------------------
    def draw(self, target: pygame.Surface) -> None:
        cam = self.camera
        bank = self.lib.bank
        ctx = RenderContext(cam, bank, self.lib.glows, self.t, self.art.palette.fog)
        self.art.sky.draw(target, cam, self.t)
        self.art.ground.draw(target, cam)

        near, far = cam.z + NEAR_PLANE, cam.z + DRAW_DISTANCE
        visible = [e for e in self.entities if near < e.z < far or isinstance(e, StormCell)]
        visible.sort(key=_depth_key, reverse=True)
        sleigh_drawn = False
        pz = self.player.z
        for e in visible:
            if not sleigh_drawn and e.z < pz:
                self._draw_sleigh(target)
                sleigh_drawn = True
            e.draw(target, ctx)
        if not sleigh_drawn:
            self._draw_sleigh(target)
        self.particles.draw(target, cam)
        self._draw_aim(target)
        self._draw_speed_lines(target)
        self.snow.draw(target, cam)
        target.blit(self.lib.vignette, (0, 0))
        if self.flash > 0:
            k = int(min(1.0, self.flash) * 90)
            target.fill((k, k, int(k * 1.15)), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_sleigh(self, target: pygame.Surface) -> None:
        p = self.player
        if self.camera.first_person or (p.invuln > 0 and int(p.invuln * 12) % 2 == 0):
            return
        proj = self.camera.project(p.x, p.y, p.z)
        if proj is None:
            return
        sx, sy, _ = proj
        sy += math.sin(self.t * 5.2) * 2.0
        surf = self.lib.sleigh.get(p.frame, p.bank)
        bw, bh = self.lib.sleigh.base_size
        angle = math.radians(p.bank)
        cos_a, sin_a = math.cos(angle), math.sin(angle)

        def rotate(dx: float, dy: float) -> tuple[float, float]:
            # Obrót przeciwny do wskazówek zegara w układzie ekranu (oś y w dół), jak w pygame.transform.rotate.
            return dx * cos_a + dy * sin_a, -dx * sin_a + dy * cos_a

        ox, oy = rotate(0.0, (0.5 - SLEIGH_ANCHOR[1]) * bh)
        # Magiczna poświata pod płozami (przy przyspieszeniu chłodniejsza i mocniejsza).
        aura = (110, 210, 255) if p.boosting else (255, 190, 110)
        self.lib.glows.draw(target, aura, sx, sy + 34, 110, 0.42 if p.boosting else 0.26)
        pos = (sx + ox - surf.get_width() / 2, sy + oy - surf.get_height() / 2)
        if self._aim_behind_sleigh(pygame.Rect(pos, surf.get_size()).inflate(-60, -50)):
            surf = self._ghost(surf)  # półprzezroczyste sanie nie zasłaniają celu
        target.blit(surf, pos)
        lx, ly = rotate(LANTERN_OFFSET[0] * SLEIGH_PPM, LANTERN_OFFSET[1] * SLEIGH_PPM)
        flicker = 0.8 + 0.2 * math.sin(self.t * 13.0) * math.sin(self.t * 7.0)
        self.lib.glows.draw(target, (255, 190, 100), sx + lx, sy + ly, 26, flicker)

    def _aim_behind_sleigh(self, rect: pygame.Rect) -> bool:
        aim = self.aim
        if aim is None or self.demo:
            return False
        proj = self.camera.project(aim.x, aim.plane_y, aim.z)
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
        p = self.player
        k = (p.speed / max(1.0, self.base_speed) - 1.08) / 0.4
        if k <= 0 or self.demo:
            return
        k = min(1.0, k)
        rng = random.Random(int(self.t * 24))  # nowy układ smug co kilka klatek: wrażenie pędu
        cx, cy = CENTER_X + self.camera.offset_x, HORIZON_Y + self.camera.offset_y
        color = mix_color(self.art.palette.fog, (235, 245, 255), 0.3 + 0.25 * k)
        for _ in range(int(8 + 10 * k)):
            a = rng.uniform(0, math.tau)
            r0 = rng.uniform(320, 560)
            r1 = r0 + rng.uniform(50, 140) * k
            pygame.draw.aaline(target, color, (cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.75), (cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.75))

    def _draw_shockwaves(self, target: pygame.Surface) -> None:
        for wave in self.shockwaves:
            proj = self.camera.project(wave.x, wave.y + 0.4, wave.z)
            if proj is None:
                continue
            sx, sy, ppm = proj
            k = wave.t / wave.life
            r = (1.2 + 5.5 * (1 - (1 - k) ** 3)) * ppm
            width = max(1, int((1 - k) * ppm * 0.5))
            color = (int(255 * (1 - k * 0.5)), int(206 * (1 - k * 0.6)), int(90 * (1 - k)))
            pygame.draw.ellipse(target, color, (sx - r, sy - r * 0.34, r * 2, r * 0.68), width)
            self.lib.glows.draw(target, (255, 200, 110), sx, sy - (k * 3.0) * ppm, max(4.0, ppm * 1.6 * (1 - k)), 1 - k)

    def _draw_aim(self, target: pygame.Surface) -> None:
        self._draw_shockwaves(target)
        aim = self.aim
        if aim is None or self.demo:
            return
        cam = self.camera
        glows = self.lib.glows
        pulse = 0.5 + 0.5 * math.sin(self.t * 8.0)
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
                a0 = self.t * 2.2 + i * math.pi / 2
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
        proj = self.camera.project(house.chimney_x, house.chimney_top + 4.5 + pulse * 0.8, house.z)
        if proj is None:
            return
        sx, sy, ppm = proj
        size = max(9.0, min(18.0, ppm * 0.9))
        self.lib.glows.draw(target, (255, 170, 60), sx, sy, size * 2.2, 0.5)
        pygame.draw.polygon(target, STAR_GOLD, [(sx - size, sy - size * 0.6), (sx + size, sy - size * 0.6), (sx, sy + size * 0.7)])
        pygame.draw.polygon(target, (255, 244, 210), [(sx - size * 0.45, sy - size * 0.35), (sx + size * 0.45, sy - size * 0.35), (sx, sy + size * 0.2)])


def _depth_key(e: Entity) -> float:
    return e.z


def _dist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _segment_distance(a, b, p) -> float:
    """Odległość punktu p od odcinka ab (szybkie pociski nie "przeskakują" celów)."""
    abx, aby, abz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    apx, apy, apz = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    denom = abx * abx + aby * aby + abz * abz
    t = 0.0 if denom == 0 else max(0.0, min(1.0, (apx * abx + apy * aby + apz * abz) / denom))
    cx, cy, cz = a[0] + abx * t, a[1] + aby * t, a[2] + abz * t
    return math.sqrt((p[0] - cx) ** 2 + (p[1] - cy) ** 2 + (p[2] - cz) ** 2)
