import json
import math
import time
import traceback
from pathlib import Path

import unreal


class CarriageVerification:
    def __init__(self):
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.results = []
        self.pending_inputs = []
        self.output = Path(unreal.Paths.project_saved_dir()) / "CarriagePrototype" / "runtime_report.json"
        self.callback = None
        self.next_time = 0.0
        self.sequence = self.run()

    def check(self, condition, description):
        self.results.append({"check": description, "passed": bool(condition)})
        if not condition:
            raise AssertionError(description)
        unreal.log("CARRIAGE_CHECK_PASS: " + description)

    def save(self, status, error=None):
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.output.write_text(json.dumps({"status": status, "checks": self.results, "error": error}, indent=2), encoding="utf-8")

    def tick(self, delta_seconds):
        if time.monotonic() < self.next_time:
            return
        try:
            self.next_time = time.monotonic() + next(self.sequence)
        except StopIteration:
            self.save("passed")
            unreal.unregister_slate_post_tick_callback(self.callback)
            self.callback = None
            self.release_runtime_references()
            unreal.log("CARRIAGE_RUNTIME_VERIFICATION_COMPLETE")
        except Exception:
            error = traceback.format_exc()
            self.save("failed", error)
            unreal.unregister_slate_post_tick_callback(self.callback)
            self.callback = None
            self.release_runtime_references()
            unreal.log_error(error)

    def release_runtime_references(self):
        self.pending_inputs.clear()
        self.world = None
        self.controller = None
        self.carriage = None
        self.driver = None
        self.inputs = None

    def press(self, keys, duration=0.0):
        entries = []
        for key_name in keys:
            key = unreal.Key()
            if not key.import_text(key_name) or key.export_text() != key_name:
                raise RuntimeError("Could not construct input key " + key_name)
            entries.append(unreal.InputToolsetEntry(key=key, value=unreal.Vector(1, 0, 0)))
        request = unreal.InputToolsetApplyInputRequest(world=self.world, entries=entries, duration_seconds=duration)
        result = self.inputs.apply_input(request)
        self.pending_inputs.append(result)
        return result

    def wait_input(self, result):
        deadline = time.monotonic() + 30.0
        while not result.get_editor_property("is_complete"):
            if time.monotonic() > deadline:
                raise RuntimeError("Input injection did not complete within 30 seconds")
            yield 0.05
        error = result.get_editor_property("error")
        if error:
            raise RuntimeError(str(error))
        yield 0.15

    @staticmethod
    def distance(first, second):
        return math.sqrt((first.x - second.x) ** 2 + (first.y - second.y) ** 2 + (first.z - second.z) ** 2)

    def blocker(self, side):
        transform = self.carriage.get_actor_transform()
        location = unreal.MathLibrary.transform_location(transform, unreal.Vector(0, side * 300, 20))
        spawn_transform = unreal.Transform(location=location)
        gameplay = unreal.get_default_object(unreal.GameplayStatics)
        actor = gameplay.call_method("BeginDeferredActorSpawnFromClass", args=(
            self.world, unreal.StaticMeshActor, spawn_transform,
            unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None,
            unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT,
        ))
        actor = gameplay.call_method("FinishSpawningActor", args=(
            actor, spawn_transform, unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT,
        ))
        actor.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        actor.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
        actor.set_actor_scale3d(unreal.Vector(2, 2, 5))
        actor.static_mesh_component.set_collision_profile_name("BlockAll")
        return actor

    def run(self):
        if self.levels.is_in_play_in_editor():
            raise RuntimeError("Stop the existing play session before running verification")
        if not self.levels.load_level("/Game/Frontier/Maps/Lvl_CarriagePrototype", unreal.LevelEditorUnsavedChangesPolicy.FAIL):
            raise RuntimeError("Could not load prototype map")
        self.levels.editor_request_begin_play()
        for attempt in range(240):
            yield 0.5
            self.world = self.editor.get_game_world()
            if self.world:
                self.controller = unreal.GameplayStatics.get_player_controller(self.world, 0)
                if self.controller and self.controller.get_editor_property("Initialized"):
                    break
        else:
            raise RuntimeError("Prototype did not initialize within two minutes")
        self.carriage = self.controller.get_editor_property("Carriage")
        self.driver = self.controller.get_editor_property("Driver")
        input_subsystems = [
            subsystem for subsystem in unreal.ObjectIterator(unreal.InputToolset)
            if isinstance(subsystem.get_outer(), unreal.LocalPlayer)
            and subsystem.get_world() == self.world
        ]
        if len(input_subsystems) != 1:
            raise RuntimeError("Expected exactly one local-player input subsystem in the prototype play world")
        self.inputs = input_subsystems[0]
        self.check(self.controller.get_controlled_pawn() == self.carriage, "Starts possessed in the carriage")
        self.check(len(unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.Character)) == 1, "Exactly one character exists")
        self.check(self.controller.get_view_target() == self.carriage, "Carriage is the active camera view target")
        before = self.carriage.get_actor_location()
        yield from self.wait_input(self.press(["W"], 0.4))
        self.check(self.distance(before, self.carriage.get_actor_location()) > 80, "W moves the carriage forward")
        yaw_before = self.carriage.get_actor_rotation().yaw
        yield from self.wait_input(self.press(["W", "D"], 0.35))
        self.check(abs(self.carriage.get_actor_rotation().yaw - yaw_before) > 5, "D steers while driving")
        before = self.carriage.get_actor_location()
        yield from self.wait_input(self.press(["W", "SpaceBar"], 0.3))
        self.check(self.distance(before, self.carriage.get_actor_location()) < 2, "Space brakes even with throttle held")
        yield from self.wait_input(self.press(["P"]))
        before = self.carriage.get_actor_location()
        yield from self.wait_input(self.press(["W"], 0.3))
        self.check(self.distance(before, self.carriage.get_actor_location()) < 2, "Park holds the carriage stationary")
        yield from self.wait_input(self.press(["E"]))
        self.check(self.controller.get_controlled_pawn() == self.driver, "E exits into the original third-person character")
        self.check(self.driver.get_actor_location().z > 80, "Exit capsule is placed above the floor")
        self.check(self.distance(self.driver.get_actor_location(), self.carriage.get_actor_location()) > 200, "Exit is beside the carriage")
        self.check(self.controller.get_view_target() == self.driver, "Character camera is restored on exit")
        before = self.carriage.get_actor_location()
        character_before = self.driver.get_actor_location()
        yield from self.wait_input(self.press(["W"], 0.25))
        self.check(self.distance(before, self.carriage.get_actor_location()) < 2, "Unoccupied carriage stays stationary")
        self.check(self.distance(character_before, self.driver.get_actor_location()) > 20, "Existing third-person movement works after exit")
        self.driver.set_actor_location(character_before, False, True)
        yield from self.wait_input(self.press(["E"]))
        self.check(self.controller.get_controlled_pawn() == self.carriage, "E re-enters the same carriage")
        self.check(self.carriage.get_editor_property("Parked"), "Re-entry keeps the carriage parked")
        for cycle in range(10):
            yield from self.wait_input(self.press(["E"]))
            self.check(self.controller.get_controlled_pawn() == self.driver, "Repeated exit " + str(cycle + 1))
            yield from self.wait_input(self.press(["E"]))
            self.check(self.controller.get_controlled_pawn() == self.carriage, "Repeated entry " + str(cycle + 1))
        right_blocker = self.blocker(1)
        left_blocker = self.blocker(-1)
        yield 0.2
        yield from self.wait_input(self.press(["E"]))
        self.check(self.controller.get_controlled_pawn() == self.carriage, "Both blocked exits leave the player seated")
        left_blocker.set_actor_enable_collision(False)
        yield from self.wait_input(self.press(["E"]))
        self.check(self.controller.get_controlled_pawn() == self.driver, "Blocked first side falls back to the other side")
        right_blocker.set_actor_enable_collision(False)
        self.driver.set_actor_location(unreal.Vector(2200, 2200, 100), False, True)
        yield from self.wait_input(self.press(["E"]))
        self.check(self.controller.get_controlled_pawn() == self.driver, "Distant entry is rejected")
        self.check(len(unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.Character)) == 1, "No duplicate characters after repeated transitions")
        right_blocker = None
        left_blocker = None
        input_subsystems.clear()
        self.release_runtime_references()
        self.levels.editor_request_end_play()
        yield 1.0
        self.levels.editor_request_begin_play()
        yield 2.0
        restart_world = self.editor.get_game_world()
        restart_controller = unreal.GameplayStatics.get_player_controller(restart_world, 0)
        self.check(restart_controller.get_editor_property("Driving"), "Restarting PIE starts in the carriage again")


unreal._frontier_verification = CarriageVerification()
unreal._frontier_verification.save("running")
unreal._frontier_verification.callback = unreal.register_slate_post_tick_callback(unreal._frontier_verification.tick)
