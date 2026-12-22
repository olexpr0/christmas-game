"""Flight scene: connects the world, controls, HUD, sound, tutorial, pause and the end of the night."""
from __future__ import annotations

import random

import pygame

from night_flight.config import CUTOUT_RED, FIR_GREEN, INK, MUTED, SCREEN_H, SCREEN_W, SNOW, STAR_GOLD
from night_flight.core.easing import clamp, ease_out_cubic
from night_flight.core.input import MOUSE_LEFT, MOUSE_RIGHT, Action
from night_flight.core.scene import Scene
from night_flight.ui.hud import Hud, draw_crosshair
from night_flight.ui.widgets import Menu, MenuItem, Toast
from night_flight.world.nights import NIGHTS, NightDef
from night_flight.world.world import Controls, Event, World

TUTORIAL = (
    (1.5, "Steer the sleigh with W A S D or the arrow keys"),
    (6.5, "Golden light above a chimney marks a house that is waiting. The arrow points to the nearest one"),
    (12.0, "When golden brackets lock onto a chimney, Space or the left mouse button drops a gift straight in"),
    (19.0, "Shift: reindeer boost. The bar refills on its own"),
    (25.0, "F or the right mouse button: snowballs for drones, crows and Krampus"),
)
ENDING_TIME = 1.7
OUTCOME_TEXT = {
    "dawn": "Dawn breaks",
    "boss_down": "Krampus defeated",
    "crashed": "Sleigh wrecked",
}


class PlayScene(Scene):
    def __init__(self, app, night: NightDef) -> None:
        super().__init__(app)
        self.night = night
        self.world: World | None = None
        self.hud = Hud(app)
        self.toast = Toast(app)
        self.t = 0.0
        self.paused = False
        self.pause_menu = self._build_pause_menu()
        self.ending_t: float | None = None
        self.tutorial_step = 0
        self.tutorial = night.index == 0 and not app.save.tutorial_done
        self.was_boosting = False
        self.announced_empty = False
        self._veil = pygame.Surface((SCREEN_W, SCREEN_H))
        self._veil.fill(INK)
        self._dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self._dim.fill((*INK, 190))

    # --- life cycle ---------------------------------------------------------------
    def enter(self) -> None:
        if self.world is None:
            title = "Endless" if self.night.endless else f"Night {self.night.index + 1}: {self.night.name}"
            self.app.show_card(title, "Preparing the route")
            self.world = World(self.app.art, self.night, self.app.stats, seed=random.randrange(1 << 30))
            self._apply_camera_settings()
        self.app.audio.play_music(self.night.music)

    def _build_pause_menu(self) -> Menu:
        return Menu(self.app, [
            MenuItem("Resume flight", self._resume),
            MenuItem("Restart night", self._restart),
            MenuItem("Settings", self._settings),
            MenuItem("Leave the flight", self._leave),
        ], x=SCREEN_W // 2 - 150, y=300, size=30, spacing=50)

    def _apply_camera_settings(self) -> None:
        cam, st, p = self.world.camera, self.app.save.settings, self.world.player
        cam.shake_enabled = st.screen_shake
        if cam.first_person != st.first_person:
            cam.first_person = st.first_person
            cam.snap_to(p.x, p.y, p.z)

    def _resume(self) -> None:
        self.paused = False

    def _restart(self) -> None:
        self.app.scenes.switch(PlayScene(self.app, self.night))

    def _settings(self) -> None:
        from night_flight.scenes.settings import SettingsScene

        def back() -> Scene:
            self._apply_camera_settings()
            return self

        self.app.scenes.switch(SettingsScene(self.app, back))

    def _leave(self) -> None:
        from night_flight.scenes.map import MapScene
        from night_flight.scenes.title import TitleScene

        self.app.scenes.switch(TitleScene(self.app) if self.night.endless else MapScene(self.app))

    # --- loop -----------------------------------------------------------------
    def update(self, dt: float) -> None:
        inp = self.app.input
        if self.paused:
            if inp.pressed(Action.BACK):
                self.paused = False
            else:
                self.pause_menu.update(dt, inp)
            return
        if inp.pressed(Action.PAUSE) and self.ending_t is None:
            self.paused = True
            self.app.audio.play("ui_back")
            return

        if inp.pressed(Action.CAMERA):
            st = self.app.save.settings
            st.first_person = not st.first_person
            self._apply_camera_settings()
            self.app.save.save()
            self.app.audio.play("ui_select")

        self.t += dt
        world = self.world
        scale = 1.0
        if self.ending_t is not None:
            self.ending_t += dt
            scale = 0.3
            if self.ending_t >= ENDING_TIME:
                self._finish()
                return
        controls = self._read_controls() if self.ending_t is None else Controls()
        world.update(dt * scale, controls)
        for event in world.drain_events():
            self._on_event(event)
        self._boost_sound()
        self.hud.update(dt, world)
        self.toast.update(dt)
        self._run_tutorial()
        if world.outcome and self.ending_t is None:
            self.ending_t = 0.0
            self.app.audio.stop_music(1200)
            self.app.audio.play("fail" if world.outcome == "crashed" or not self._won() else "clear")

    def _read_controls(self) -> Controls:
        inp = self.app.input
        return Controls(
            ax=inp.axis_x(),
            ay=inp.axis_y(),
            boost=inp.held(Action.BOOST),
            throw=inp.pressed(Action.THROW) or inp.mouse_clicked(MOUSE_LEFT),
            snowball=inp.pressed(Action.SNOWBALL) or inp.mouse_clicked(MOUSE_RIGHT),
            aim_screen=inp.mouse_pos if inp.mouse_active else None,
        )

    def _boost_sound(self) -> None:
        boosting = self.world.player.boosting
        if boosting and not self.was_boosting:
            self.app.audio.play("boost", 0.7)
        self.was_boosting = boosting

    def _pan(self, event: Event) -> float:
        proj = self.world.camera.project(event.x, event.y, event.z)
        return 0.0 if proj is None else clamp((proj[0] - SCREEN_W / 2) / (SCREEN_W / 2), -1.0, 1.0) * 0.7

    def _on_event(self, e: Event) -> None:
        audio, hud = self.app.audio, self.hud
        pos = (e.x, e.y, e.z)
        session = self.world.session
        if e.kind == "delivered":
            audio.play("perfect" if e.flag else "deliver", 0.9, self._pan(e))
            hud.popup(f"+{e.value}", pos, STAR_GOLD, 32)
            if e.flag:
                hud.popup("Perfect!", (e.x, e.y + 2.5, e.z), SNOW, 24)
            if session.multiplier > hud.last_multiplier:
                audio.play(f"combo_{min(5, session.multiplier)}", 0.7)
            hud.last_multiplier = session.multiplier
            hud.bump_combo()
            if session.deliveries == session.target and not self.night.endless:
                self.toast.show("Goal reached. Every extra gift raises your rating")
        elif e.kind == "miss":
            audio.play("miss", 0.5, self._pan(e))
            hud.last_multiplier = 1
        elif e.kind == "throw":
            audio.play("throw", 0.45)
            if self.world.player.gifts == 0 and not self.announced_empty:
                self.announced_empty = True
                self.toast.show("The sack is empty. Look for red sacks along the route")
        elif e.kind == "snowball":
            audio.play("snowball", 0.55)
        elif e.kind == "knockdown":
            audio.play("knockdown", 0.7, self._pan(e))
            hud.popup(f"+{e.value}", pos, SNOW, 24)
        elif e.kind == "star":
            audio.play("star", 0.45, self._pan(e))
            hud.bump_star()
        elif e.kind == "hit":
            audio.play("crash", 1.0)
            hud.hurt()
            hud.last_multiplier = 1
        elif e.kind == "sack":
            audio.play("sack", 0.8)
            self.announced_empty = False
            hud.popup(f"+{e.value} gifts", pos, FIR_GREEN, 24)
        elif e.kind == "heart":
            audio.play("heart", 0.8)
            hud.popup("+1 heart" if e.value else "Hearts full", pos, CUTOUT_RED, 24)
        elif e.kind == "lightning_warn":
            audio.play("warn", 0.6)
        elif e.kind == "lightning":
            audio.play("lightning", 0.9, self._pan(e))
        elif e.kind == "boss_arrive":
            audio.play("laugh", 1.0)
            self.toast.show("Krampus! Hit him with snowballs: F or the right mouse button", 4.5)
        elif e.kind == "boss_summon":
            audio.play("laugh", 0.8)
            self.toast.show("Krampus is calling his drones")
        elif e.kind == "boss_hit":
            audio.play("boss_hit", 0.8)
            hud.popup(f"+{e.value}", pos, SNOW, 22)
        elif e.kind == "boss_down":
            audio.play("perfect", 1.0)
            hud.popup(f"+{e.value}", pos, STAR_GOLD, 40)
        elif e.kind == "coal_throw":
            audio.play("coal", 0.6, self._pan(e))

    def _run_tutorial(self) -> None:
        if not self.tutorial or self.tutorial_step >= len(TUTORIAL):
            return
        at, text = TUTORIAL[self.tutorial_step]
        if self.t >= at:
            self.toast.show(text, 5.0)
            self.tutorial_step += 1

    # --- end of the night -----------------------------------------------------------
    def _won(self) -> bool:
        w = self.world
        if self.night.endless:
            return False
        if w.outcome == "boss_down":
            return True
        return w.outcome == "dawn" and w.session.deliveries >= w.session.target and not self.night.boss

    def _finish(self) -> None:
        from night_flight.scenes.results import ResultsScene

        world = self.world
        save = self.app.save
        won = self._won()
        session = world.session
        record = False
        if self.night.endless:
            reward = session.stars
            record = session.score > save.endless_best
            save.endless_best = max(save.endless_best, session.score)
            save.endless_best_distance = max(save.endless_best_distance, int(session.distance))
        else:
            reward = session.reward(won, self.night.boss) if won else session.stars
            record = save.record_night(self.night.index, session.score, session.rating(won, self.night.boss), won)
            if self.tutorial:
                save.tutorial_done = True
        save.stars += reward
        save.save()
        snapshot = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
        world.draw(snapshot)  # a clean frame of the world (no text) as the results background
        self.app.scenes.switch(ResultsScene(self.app, self.night, session, world.outcome or "dawn", won, reward, record, snapshot))

    # --- drawing ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        world = self.world
        world.draw(surface)
        self.hud.draw(surface, world)
        self.toast.draw(surface, SCREEN_H - 150)
        inp = self.app.input
        if inp.mouse_active and not self.paused and self.ending_t is None:
            draw_crosshair(surface, inp.mouse_pos, STAR_GOLD if world.aim and world.aim.assist else SNOW)
        self._draw_intro(surface)
        if self.ending_t is not None:
            self._draw_ending(surface)
        if self.paused:
            self._draw_pause(surface)

    def _draw_intro(self, surface: pygame.Surface) -> None:
        if self.t > 3.0:
            return
        veil = 1.0 - ease_out_cubic(self.t / 0.7)
        if veil > 0:
            self._veil.set_alpha(int(255 * veil))
            surface.blit(self._veil, (0, 0))
        text_alpha = int(255 * clamp((3.0 - self.t) / 0.8, 0.0, 1.0))
        fonts = self.app.fonts
        cx = SCREEN_W // 2
        night = self.night
        if night.endless:
            heading, goal = "Endless", "Fly as far as you can. It gets harder with every kilometer"
        else:
            heading = night.name
            goal = "Defeat Krampus before dawn" if night.boss else f"Deliver {night.target} gifts before dawn"
            fonts.draw(surface, f"Night {night.index + 1} of {len(NIGHTS)}", 18, MUTED, (cx, 190), role="body", align="center", alpha=text_alpha)
        fonts.draw(surface, heading, 60, SNOW, (cx, 214), align="center", alpha=text_alpha)
        fonts.draw(surface, goal, 22, STAR_GOLD, (cx, 292), role="body", align="center", alpha=text_alpha)

    def _draw_ending(self, surface: pygame.Surface) -> None:
        k = ease_out_cubic(self.ending_t / 0.6)
        text = OUTCOME_TEXT.get(self.world.outcome or "", "")
        if self.world.outcome == "dawn" and not self._won() and not self.night.endless:
            text = "Dawn came too soon"
        color = CUTOUT_RED if self.world.outcome == "crashed" else STAR_GOLD
        self.app.fonts.draw(surface, text, 64, color, (SCREEN_W // 2, 260 - (1 - k) * 20), align="center", alpha=int(255 * k))

    def _draw_pause(self, surface: pygame.Surface) -> None:
        surface.blit(self._dim, (0, 0))
        self.app.fonts.draw(surface, "Paused", 52, SNOW, (SCREEN_W // 2 - 150, 210))
        self.pause_menu.draw(surface)
