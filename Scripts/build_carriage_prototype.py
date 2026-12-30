import json
from pathlib import Path

import unreal


ROOT = "/Game/Frontier"
BLUEPRINTS = ROOT + "/Blueprints"
CARRIAGE_PATH = BLUEPRINTS + "/BP_CarriagePawn"
CONTROLLER_PATH = BLUEPRINTS + "/BP_FrontierPlayerController"
MODE_PATH = BLUEPRINTS + "/BP_FrontierGameMode"
MAP_PATH = ROOT + "/Maps/Lvl_CarriagePrototype"
LIBRARY = unreal.BlueprintEditorLibrary
TOOLSET = unreal.get_default_object(unreal.BlueprintDslToolset)
SUBOBJECTS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
DATA = unreal.SubobjectDataBlueprintFunctionLibrary
OUTPUT = Path(unreal.Paths.project_saved_dir()) / "CarriagePrototype"
OUTPUT.mkdir(parents=True, exist_ok=True)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def variable(blueprint, name, value_type):
    require(LIBRARY.add_member_variable(blueprint, name, value_type), "Cannot add " + name)


def component(blueprint, parent, component_class, name):
    handle, reason = SUBOBJECTS.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=parent, new_class=component_class, blueprint_context=blueprint)
    )
    require(not str(reason), "Cannot add component: " + str(reason))
    require(SUBOBJECTS.rename_subobject(handle, name), "Cannot name component " + name)
    instance = DATA.get_object_for_blueprint(DATA.get_data(handle), blueprint)
    require(instance is not None, "Missing component template " + name)
    return handle, instance


def write_graph(blueprint, document):
    TOOLSET.call_method("Write", args=(blueprint.get_path_name(), document, ""))
    require(LIBRARY.compile_blueprint(blueprint), "Blueprint compilation failed: " + blueprint.get_name())
    canonical = TOOLSET.call_method("Read", args=(blueprint.get_path_name(), "", False)).dsl
    (OUTPUT / (blueprint.get_name() + ".dsl")).write_text(canonical, encoding="utf-8")


for asset_path in [CARRIAGE_PATH, CONTROLLER_PATH, MODE_PATH, MAP_PATH]:
    require(not unreal.EditorAssetLibrary.does_asset_exist(asset_path), "Preserving existing asset: " + asset_path)

carriage = LIBRARY.create_blueprint_asset_with_parent(CARRIAGE_PATH, unreal.Pawn)
variable(carriage, "Speed", LIBRARY.get_basic_type_by_name("double"))
variable(carriage, "Parked", LIBRARY.get_basic_type_by_name("bool"))
handles = SUBOBJECTS.k2_gather_subobject_data_for_blueprint(carriage)
actor_handle = handles[0]
collision_handle, collision = component(carriage, actor_handle, unreal.SphereComponent, "CarriageCollision")
require(SUBOBJECTS.make_new_scene_root(actor_handle, collision_handle, carriage), "Cannot set collision root")
collision.set_editor_property("sphere_radius", 170.0)
collision.set_collision_profile_name("Pawn")
collision.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
cylinder = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
body_handle, body = component(carriage, collision_handle, unreal.StaticMeshComponent, "CarriageBody")
body.set_static_mesh(cube)
body.set_editor_property("relative_location", unreal.Vector(0, 0, -65))
body.set_editor_property("relative_scale3d", unreal.Vector(2.6, 1.3, 0.6))
body.set_collision_profile_name("NoCollision")
for wheel_name, wheel_x, wheel_y in [
    ("WheelFrontLeft", 85, -85), ("WheelFrontRight", 85, 85),
    ("WheelRearLeft", -85, -85), ("WheelRearRight", -85, 85),
]:
    wheel_handle, wheel = component(carriage, collision_handle, unreal.StaticMeshComponent, wheel_name)
    wheel.set_static_mesh(cylinder)
    wheel.set_editor_property("relative_location", unreal.Vector(wheel_x, wheel_y, -120))
    wheel.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 90))
    wheel.set_editor_property("relative_scale3d", unreal.Vector(0.9, 0.9, 0.2))
    wheel.set_collision_profile_name("NoCollision")
seat_handle, seat = component(carriage, collision_handle, unreal.StaticMeshComponent, "DriverBench")
seat.set_static_mesh(cube)
seat.set_editor_property("relative_location", unreal.Vector(65, 0, -15))
seat.set_editor_property("relative_scale3d", unreal.Vector(0.45, 1.1, 0.35))
seat.set_collision_profile_name("NoCollision")
boom_handle, boom = component(carriage, collision_handle, unreal.SpringArmComponent, "CameraBoom")
boom.set_editor_property("target_arm_length", 650.0)
boom.set_editor_property("relative_location", unreal.Vector(0, 0, 120))
boom.set_editor_property("relative_rotation", unreal.Rotator(-18, 0, 0))
boom.set_editor_property("do_collision_test", True)
boom.set_editor_property("enable_camera_lag", True)
boom.set_editor_property("camera_lag_speed", 8.0)
camera_handle, camera = component(carriage, boom_handle, unreal.CameraComponent, "FollowCamera")
camera.set_editor_property("field_of_view", 85.0)

CARRIAGE_DSL = r'''
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (if (and (`self.IsPlayerControlled`) (not (`self.Parked`)))
    (bind player (`GameplayStatics.GetPlayerController` 0))
    (set `self.Speed`
      (select `bool` (`PlayerController.IsInputKeyDown` player (struct :`KeyName` "SpaceBar"))
        :`true` 0.0
        :`false` (select `bool` (`PlayerController.IsInputKeyDown` player (struct :`KeyName` "W"))
          :`true` 450.0
          :`false` (select `bool` (`PlayerController.IsInputKeyDown` player (struct :`KeyName` "S"))
            :`true` -220.0 :`false` 0.0))))
    (bind steering (-
      (select `bool` (`PlayerController.IsInputKeyDown` player (struct :`KeyName` "D")) :`true` 1.0 :`false` 0.0)
      (select `bool` (`PlayerController.IsInputKeyDown` player (struct :`KeyName` "A")) :`true` 1.0 :`false` 0.0)))
    (if (!= (`self.Speed`) 0.0)
      (`self.K2_AddActorLocalRotation`
        (`KismetMathLibrary.MakeRotator` 0.0 0.0
          (* steering 65.0 DeltaSeconds (select `bool` (< (`self.Speed`) 0.0) :`true` -1.0 :`false` 1.0)))
        false false)
      (`self.K2_AddActorLocalOffset` (`KismetMathLibrary.MakeVector` (* (`self.Speed`) DeltaSeconds) 0.0 0.0) true false))
    (else (set `self.Speed` 0.0))))
'''
write_graph(carriage, CARRIAGE_DSL)

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
controller = asset_tools.duplicate_asset(
    "BP_FrontierPlayerController", BLUEPRINTS,
    unreal.load_asset("/Game/ThirdPerson/Blueprints/BP_ThirdPersonPlayerController")
)
variable(controller, "Carriage", LIBRARY.get_object_reference_type(carriage.generated_class()))
variable(controller, "Driver", LIBRARY.get_object_reference_type(unreal.Character))
variable(controller, "Initialized", LIBRARY.get_basic_type_by_name("bool"))
variable(controller, "Driving", LIBRARY.get_basic_type_by_name("bool"))
for function_name in ["EnterCarriage", "TryExitSide", "Interact"]:
    require(LIBRARY.add_function_graph(controller, function_name), "Cannot add " + function_name)
require(LIBRARY.compile_blueprint(controller), "Controller skeleton failed")

CONTROLLER_DSL = r'''
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (if (not (`self.Initialized`))
    (bind character (`GameplayStatics.GetPlayerCharacter` 0))
    (bind found (`GameplayStatics.GetActorOfClass` "/Game/Frontier/Blueprints/BP_CarriagePawn.BP_CarriagePawn_C"))
    (if (and (`KismetSystemLibrary.IsValid` character) (`KismetSystemLibrary.IsValid` found))
      (bind carriage (cast `/Game/Frontier/Blueprints/BP_CarriagePawn` found))
      (set `self.Carriage` carriage)
      (set `self.Driver` character)
      (set `self.Initialized` true)
      (`self.EnterCarriage`)
      (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Parked` (`self.Carriage`) false)
      (`KismetSystemLibrary.PrintString` "WASD drive | Space brake | P park | E exit/enter" :`Duration` 12.0))))

(event `Key|E`
  (:`Pressed` (`self.Interact`)))

(event `Key|P`
  (:`Pressed`
    (if (and (`self.Initialized`) (`self.Driving`))
      (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Parked` (`self.Carriage`)
        (not (`/Game/Frontier/Blueprints/BP_CarriagePawn.Parked` (`self.Carriage`))))
      (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Speed` (`self.Carriage`) 0.0))))

(fn `EnterCarriage`
  (`MovementComponent.StopMovementImmediately` (`Character.CharacterMovement` (`self.Driver`)))
  (`CharacterMovementComponent.SetMovementMode` (`Character.CharacterMovement` (`self.Driver`)) "MOVE_None" 0)
  (`Actor.SetActorEnableCollision` (`self.Driver`) false)
  (`Actor.SetActorHiddenInGame` (`self.Driver`) true)
  (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Speed` (`self.Carriage`) 0.0)
  (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Parked` (`self.Carriage`) true)
  (`self.Possess` (`self.Carriage`))
  (set `self.Driving` true))

(fn `Interact`
  (if (and (`self.Initialized`)
           (`KismetSystemLibrary.IsValid` (`self.Driver`))
           (`KismetSystemLibrary.IsValid` (`self.Carriage`)))
    (if (`self.Driving`)
      (if (== (`/Game/Frontier/Blueprints/BP_CarriagePawn.Speed` (`self.Carriage`)) 0.0)
        (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Parked` (`self.Carriage`) true)
        (`self.TryExitSide` 1.0)
        (if (`self.Driving`) (`self.TryExitSide` -1.0))
        (if (`self.Driving`) (`KismetSystemLibrary.PrintString` "Exit blocked on both sides."))
        (else (`KismetSystemLibrary.PrintString` "Stop before exiting: release WASD or press Space.")))
      (else
        (if (< (`Actor.GetDistanceTo` (`self.Driver`) (`self.Carriage`)) 400.0)
          (`self.EnterCarriage`)
          (`KismetSystemLibrary.PrintString` "Seated. Press P to unpark.")
          (else (`KismetSystemLibrary.PrintString` "Move closer to the carriage to enter.")))))))

(fn `TryExitSide`
  (params (Side :type "Float (double-precision)"))
  (bind sidePoint (`KismetMathLibrary.TransformLocation` (`Actor.GetTransform` (`self.Carriage`))
    (`KismetMathLibrary.MakeVector` 0.0 (* Side 300.0) 0.0)))
  (bind ignored (`|MakeArray` (`self.Driver`) :!type "Actor Object Reference"))
  (bind (groundHit groundFound) (`KismetSystemLibrary.LineTraceSingle`
    :`Start` (+ sidePoint (0.0 0.0 150.0)) :`End` (- sidePoint (0.0 0.0 450.0))
    :`TraceChannel` "TraceTypeQuery1" :`bTraceComplex` false :`ActorsToIgnore` ignored
    :`DrawDebugType` "None" :`bIgnoreSelf` true))
  (if groundFound
    (bind (blocking initial time distance location impact normal impactNormal)
      (`GameplayStatics.BreakHitResult` groundHit))
    (if (> (.z impactNormal) 0.7)
      (bind capsule (`Character.CapsuleComponent` (`self.Driver`)))
      (bind halfHeight (`CapsuleComponent.GetScaledCapsuleHalfHeight` capsule))
      (bind radius (`CapsuleComponent.GetScaledCapsuleRadius` capsule))
      (bind destination (+ impact (`KismetMathLibrary.MakeVector` 0.0 0.0 (+ halfHeight 5.0))))
      (bind (clearanceHit obstructed) (`KismetSystemLibrary.CapsuleTraceSingleByProfile`
        :`Start` destination :`End` (+ destination (0.0 0.0 1.0))
        :`Radius` (+ radius 2.0) :`HalfHeight` (+ halfHeight 2.0) :`ProfileName` "Pawn"
        :`bTraceComplex` false :`ActorsToIgnore` ignored :`DrawDebugType` "None" :`bIgnoreSelf` true))
      (if (not obstructed)
        (`Actor.K2_SetActorLocation` (`self.Driver`) destination false true)
        (`Actor.SetActorEnableCollision` (`self.Driver`) true)
        (`Actor.SetActorHiddenInGame` (`self.Driver`) false)
        (`CharacterMovementComponent.SetMovementMode` (`Character.CharacterMovement` (`self.Driver`)) "MOVE_Walking" 0)
        (`self.Possess` (`self.Driver`))
        (`self.SetControlRotation` (`Actor.K2_GetActorRotation` (`self.Carriage`)))
        (set `/Game/Frontier/Blueprints/BP_CarriagePawn.Speed` (`self.Carriage`) 0.0)
        (set `self.Driving` false)))))
'''
write_graph(controller, CONTROLLER_DSL)

mode = asset_tools.duplicate_asset(
    "BP_FrontierGameMode", BLUEPRINTS,
    unreal.load_asset("/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode")
)
require(LIBRARY.compile_blueprint(mode), "Game mode compilation failed")
mode_defaults = unreal.get_default_object(mode.generated_class())
mode_defaults.set_editor_property("player_controller_class", controller.generated_class())
mode_defaults.set_editor_property("default_pawn_class", unreal.load_class(None, "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C"))
for blueprint in [carriage, controller, mode]:
    require(LIBRARY.compile_blueprint(blueprint), "Compilation failed before save")
    require(unreal.EditorAssetLibrary.save_loaded_asset(blueprint), "Cannot save " + blueprint.get_name())

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
require(levels.new_level(MAP_PATH), "Cannot create prototype map")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property("default_game_mode", mode.generated_class())


def box(label, position, scale):
    actor = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*position))
    actor.set_actor_label(label)
    actor.static_mesh_component.set_static_mesh(cube)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    actor.static_mesh_component.set_collision_profile_name("BlockAll")
    return actor


box("PrototypeGround", (0, 0, -50), (60, 60, 1))
box("CollisionTestBlock", (900, 300, 100), (2, 2, 2))
box("CollisionTestWall", (-900, 600, 150), (1, 10, 3))
actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-400, 0, 100))
carriage_actor = actors.spawn_actor_from_class(carriage.generated_class(), unreal.Vector(0, 0, 180))
carriage_actor.set_actor_label("PrototypeCarriage")
sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), unreal.Rotator(-45, -30, 0))
sun.light_component.set_editor_property("intensity", 5.0)
sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
sky.light_component.set_editor_property("intensity", 1.0)
actors.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
require(levels.save_current_level(), "Cannot save prototype map")
(OUTPUT / "build_report.json").write_text(json.dumps({
    "compiled_blueprints": [CARRIAGE_PATH, CONTROLLER_PATH, MODE_PATH],
    "map": MAP_PATH,
    "runtime_tests": "pending",
    "original_template_assets": "unchanged",
}, indent=2), encoding="utf-8")
unreal.log("CARRIAGE_PROTOTYPE_BUILD_COMPLETE")
