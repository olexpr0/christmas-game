"""Testy logiki gry (bez okna: SDL w trybie dummy). Uruchom: py -m pytest -q

pytest: https://docs.pytest.org/en/stable/
SDL_VIDEODRIVER=dummy (okno bez ekranu): https://wiki.libsdl.org/SDL2/FAQUsingSDL
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from nocny_lot.config import CHIMNEY_RADIUS, GRAVITY, THROW_UP
from nocny_lot.gameplay import throwing
from nocny_lot.gameplay.session import Session
from nocny_lot.gameplay.upgrades import UPGRADES, stats_for


@pytest.fixture(scope="module")
def art():
    pygame.init()
    pygame.display.set_mode((1280, 720))
    from nocny_lot.art.library import ArtLibrary

    return ArtLibrary()


def test_fall_time_matches_kinematics():
    t = throwing.fall_time(20.0, 10.0, THROW_UP)
    y = 20.0 + THROW_UP * t - 0.5 * GRAVITY * t * t
    assert y == pytest.approx(10.0, abs=1e-6)


def test_velocity_to_hits_target_within_range():
    origin = (0.0, 22.0, 0.0)
    vel = throwing.velocity_to(origin, 4.0, 40.0, 10.5, sleigh_speed=26.0)
    x, z, _ = throwing.predict(origin, vel, 10.5)
    assert (x, z) == pytest.approx((4.0, 40.0), abs=1e-6)


def test_combo_multiplier_and_reset():
    s = Session(target=5)
    points = [s.deliver(perfect=False) for _ in range(6)]
    assert s.multiplier == 3
    assert points[-1] > points[0]
    s.miss()
    assert s.combo == 0 and s.multiplier == 1


def test_rating_thresholds():
    s = Session(target=10)
    for _ in range(16):
        s.deliver(perfect=False)
    assert s.rating(won=True, boss=False) == 3
    assert s.rating(won=False, boss=False) == 0


def test_upgrades_increase_stats():
    base = stats_for({})
    maxed = stats_for({u.id: 4 for u in UPGRADES})
    assert maxed.max_hearts > base.max_hearts
    assert maxed.capacity > base.capacity
    assert maxed.assist_radius > base.assist_radius
    assert all(u.cost(4) is None for u in UPGRADES)


def test_generator_always_leaves_a_gap(art):
    from nocny_lot.world.generator import MIN_TOWER_GAP, TOWER_Z_WINDOW
    from nocny_lot.world.nights import NIGHTS
    from nocny_lot.world.world import World

    world = World(art, NIGHTS[3], stats_for({}), seed=11)
    world.generator.fill(world, 3000)
    towers = world.towers
    assert towers, "metropolia powinna mieć drapacze chmur"
    for i, a in enumerate(towers):
        for b in towers[i + 1 :]:
            if abs(a.z - b.z) < TOWER_Z_WINDOW:
                gap = abs(a.x - b.x) - a.info.width / 2 - b.info.width / 2
                assert gap >= MIN_TOWER_GAP - 1e-6


def test_assisted_throw_delivers(art):
    from nocny_lot.world.entities import House
    from nocny_lot.world.nights import NIGHTS
    from nocny_lot.world.world import Controls, World

    world = World(art, NIGHTS[0], stats_for({}), seed=5)
    p = world.player
    info = world.art.houses[0][1]
    # Dom ustawiony dokładnie tam, gdzie spadnie prezent rzucony z klawiatury.
    origin = (p.x, p.y - 0.3, p.z + 1.0)
    x, z, _ = throwing.predict(origin, throwing.keyboard_velocity(p.vx, p.speed), info.chimney_top)
    house = House(x - info.chimney_dx + CHIMNEY_RADIUS * 0.3, z, 0, 1, info, True, 0.0)
    world.add(house)
    world.update(1 / 60, Controls(throw=True))
    for _ in range(180):
        world.update(1 / 60, Controls())
    assert world.session.deliveries == 1
    assert not house.waiting


def test_skyscraper_blocks_throw(art):
    """Komina za wieżowcem nie da się namierzyć, a prezent rozbija się o ścianę."""
    from nocny_lot.world.entities import House, Tower
    from nocny_lot.world.nights import NIGHTS
    from nocny_lot.world.world import Controls, World

    world = World(art, NIGHTS[3], stats_for({}), seed=5)
    p = world.player
    info = world.art.houses[0][1]
    origin = (p.x, p.y - 0.3, p.z + 1.0)
    x, z, _ = throwing.predict(origin, throwing.keyboard_velocity(p.vx, p.speed), info.chimney_top)
    house = House(x - info.chimney_dx, z, 0, 1, info, True, 0.0)
    world.add(house)
    world.add(Tower((origin[0] + x) / 2, (origin[2] + z) / 2, "skyscraper", 0, world.art.towers["skyscraper"][0]))
    world.update(1 / 60, Controls(throw=True))
    assert world.aim is None or world.aim.target is not house
    for _ in range(180):
        world.update(1 / 60, Controls())
    assert world.session.deliveries == 0
    assert house.waiting


def test_locked_throws_never_miss(art):
    """Gracz, który rzuca tylko przy złotych klamrach (nawet "klepiąc" Spację), nie pudłuje."""
    from nocny_lot.world.nights import NIGHTS
    from nocny_lot.world.world import Controls, World

    world = World(art, NIGHTS[1], stats_for({}), seed=9)
    world.player.hearts = 99
    for i in range(60 * 25):
        p, aim = world.player, world.aim
        ax = 0.0
        if aim is not None and aim.hint is not None:
            ax = max(-1.0, min(1.0, (aim.hint.chimney_x - p.x) * 0.25 - p.vx * 0.08))
        world.update(1 / 60, Controls(ax=ax, throw=bool(aim and aim.target and i % 3 == 0)))
    assert world.session.deliveries >= 8
    assert world.session.misses == 0


def test_sprite_crop_keeps_anchor(art):
    """Obcięte przezroczyste brzegi nie mogą przesunąć sprite'a na ekranie."""
    from nocny_lot.core.sprites import SpriteBank

    surf = pygame.Surface((20, 10), pygame.SRCALPHA)
    surf.fill((255, 0, 0, 255), (5, 2, 5, 8))  # treść tylko w środku, zaczepienie w środku dolnej krawędzi
    bank = SpriteBank()
    bank.add("box", surf, ppm=56.0)
    assert bank.base("box").surface.get_size() == (5, 8)
    rect = bank.draw(pygame.Surface((200, 200)), "box", 100, 100, 56.0)
    assert rect == pygame.Rect(95, 92, 5, 8)


def test_world_smoke_all_nights(art):
    from nocny_lot.world.nights import ENDLESS, NIGHTS
    from nocny_lot.world.world import Controls, World

    surface = pygame.Surface((1280, 720))
    for night in (*NIGHTS, ENDLESS):
        world = World(art, night, stats_for({}), seed=2)
        for i in range(240):
            world.update(1 / 60, Controls(ax=math.sin(i / 30), throw=i % 25 == 0, snowball=i % 20 == 0))
        world.draw(surface)
        world.camera.first_person = True
        world.update(1 / 60, Controls())
        world.draw(surface)
        assert world.player.z > 100
