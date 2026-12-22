"""Game logic tests (no window: SDL runs in dummy mode). Run with: python -m pytest -q"""
from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from night_flight.config import CHIMNEY_RADIUS, GRAVITY, THROW_UP
from night_flight.gameplay import throwing
from night_flight.gameplay.session import Session
from night_flight.gameplay.upgrades import UPGRADES, stats_for


@pytest.fixture(scope="module")
def art():
    pygame.init()
    pygame.display.set_mode((1280, 720))
    from night_flight.art.library import ArtLibrary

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
    from night_flight.world.generator import MIN_TOWER_GAP, TOWER_Z_WINDOW
    from night_flight.world.nights import NIGHTS
    from night_flight.world.world import World

    world = World(art, NIGHTS[3], stats_for({}), seed=11)
    world.generator.fill(world, 3000)
    towers = world.towers
    assert towers, "the metropolis should have skyscrapers"
    for i, a in enumerate(towers):
        for b in towers[i + 1 :]:
            if abs(a.z - b.z) < TOWER_Z_WINDOW:
                gap = abs(a.x - b.x) - a.info.width / 2 - b.info.width / 2
                assert gap >= MIN_TOWER_GAP - 1e-6


def test_assisted_throw_delivers(art):
    from night_flight.world.entities import House
    from night_flight.world.nights import NIGHTS
    from night_flight.world.world import Controls, World

    world = World(art, NIGHTS[0], stats_for({}), seed=5)
    p = world.player
    info = world.art.houses[0][1]
    # A house placed exactly where a gift thrown from the keyboard will land.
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
    """A chimney behind a skyscraper cannot be locked and the gift smashes against the wall."""
    from night_flight.world.entities import House, Tower
    from night_flight.world.nights import NIGHTS
    from night_flight.world.world import Controls, World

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
    """A player who throws only when the golden brackets are visible (even mashing Space) never misses."""
    from night_flight.world.nights import NIGHTS
    from night_flight.world.world import Controls, World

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
    """Cropping transparent margins must not move the sprite on the screen."""
    from night_flight.core.sprites import SpriteBank

    surf = pygame.Surface((20, 10), pygame.SRCALPHA)
    surf.fill((255, 0, 0, 255), (5, 2, 5, 8))  # content only in the middle, anchored at the center of the bottom edge
    bank = SpriteBank()
    bank.add("box", surf, ppm=56.0)
    assert bank.base("box").surface.get_size() == (5, 8)
    rect = bank.draw(pygame.Surface((200, 200)), "box", 100, 100, 56.0)
    assert rect == pygame.Rect(95, 92, 5, 8)


def test_world_smoke_all_nights(art):
    from night_flight.world.nights import ENDLESS, NIGHTS
    from night_flight.world.world import Controls, World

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


@pytest.mark.parametrize("text", [
    "[]",
    "null",
    '{"ratings": 5}',
    '{"ratings": ["a"]}',
    '{"stars": "x"}',
    '{"stars": NaN}',
    '{"upgrades": []}',
    '{"settings": {"music_volume": "loud"}}',
])
def test_malformed_save_falls_back_to_defaults(tmp_path, monkeypatch, text):
    from night_flight.core import save

    monkeypatch.setattr(save, "SAVE_FILE", tmp_path / "save.json")
    save.SAVE_FILE.write_text(text, encoding="utf-8")
    assert save.SaveData.load() == save.SaveData()


def test_one_bad_value_does_not_lose_the_rest_of_the_save(tmp_path, monkeypatch):
    from night_flight.core import save

    monkeypatch.setattr(save, "SAVE_FILE", tmp_path / "save.json")
    save.SAVE_FILE.write_text(
        '{"stars": 12, "unlocked": 3, "ratings": "bad", "upgrades": {"sack": 2}, "settings": {"sfx_volume": 1, "fullscreen": "yes"}}',
        encoding="utf-8",
    )
    data = save.SaveData.load()
    assert (data.stars, data.unlocked, data.upgrades) == (12, 3, {"sack": 2})
    assert data.ratings == [0] * save.NIGHT_COUNT
    assert (data.settings.sfx_volume, data.settings.fullscreen) == (1, False)


@pytest.mark.parametrize("channels", [1, 2, 6])
def test_first_launch_renders_audio_for_any_speaker_layout(tmp_path, monkeypatch, channels):
    from night_flight.audio import compositions, manager

    monkeypatch.setattr(manager, "AUDIO_CACHE_DIR", tmp_path)
    pygame.mixer.quit()
    pygame.mixer.init(44100, -16, channels)
    try:
        audio = manager.AudioManager(1.0, 1.0)
        rendered = audio._load_or_render("star", compositions.SFX["star"])
        cached = audio._load_or_render("star", compositions.SFX["star"])
        assert rendered.get_length() > 0
        assert rendered.get_raw() == cached.get_raw()
    finally:
        pygame.mixer.quit()


def test_interrupted_cache_write_leaves_no_damaged_sound(tmp_path, monkeypatch):
    from night_flight.audio import compositions, manager

    def interrupted(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(manager, "AUDIO_CACHE_DIR", tmp_path)
    monkeypatch.setattr(os, "replace", interrupted)
    pygame.mixer.quit()
    pygame.mixer.init(44100, -16, 2)
    try:
        sound = manager.AudioManager(1.0, 1.0)._load_or_render("star", compositions.SFX["star"])
        assert sound.get_length() > 0
        assert not list(tmp_path.glob("*.wav"))
    finally:
        pygame.mixer.quit()
