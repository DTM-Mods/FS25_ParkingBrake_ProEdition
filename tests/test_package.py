"""Mod package (docs/specs/package.md, PKG): modDesc, shipped files, key and texts, the vehicle types."""
import re
import struct

from harness import MOD_DIR, MODDESC, ROOT, SPEC_NAME, check, english_texts, new_game, test

REGISTER = "scripts/ParkingBrakeRegister.lua"
HUD = "scripts/ParkingBrakeHud.lua"
SPEC_SCRIPT = "scripts/ParkingBrake.lua"


@test
def moddesc_basics():
    check(MODDESC.get("descVersion") == "116", "PKG-001 descVersion 116")
    check(MODDESC.findtext("title/en") == "Parking Brake Pro Edition", "PKG-001 the English title")
    check(MODDESC.findtext("author") == "DTM Mods, PropaineX", "PKG-001 the author")
    check(MODDESC.findtext("iconFilename") == "icon_ParkingBrake.dds", "PKG-001 the icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")


@test
def scripts_and_load_order():
    files = [f.get("filename") for f in MODDESC.find("extraSourceFiles")]
    check(files == [REGISTER, HUD], f"PKG-002 modDesc loads the register script, then the HUD: {files}")
    g = new_game()
    check(g.sourced == [MOD_DIR + REGISTER, MOD_DIR + SPEC_SCRIPT, MOD_DIR + HUD],
          "PKG-002 the specialization's script is loaded by the specialization manager, from the register script")


@test
def every_loaded_file_ships():
    g = new_game()
    g.run("d = newDisplay(newVehicle()); d:draw()")
    textures = [g.ev("DRAWN[1].filename"), g.ev("DRAWN[2].filename")]
    loaded = [p[len(MOD_DIR):] for p in g.sourced + textures] + [MODDESC.findtext("iconFilename")]
    check(len(loaded) == 6, "PKG-003 three scripts, two textures and the icon")
    for rel in loaded:
        check((ROOT / rel).is_file(), f"PKG-003 {rel} ships with the mod")
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    check(".dds" not in ignored and ".lua" not in ignored, "PKG-003 none of them is left out of git (and the zip)")


@test
def changelog_matches_patch_notes():
    version = MODDESC.findtext("version")
    notes = (ROOT / "PATCH_NOTES.md").read_text(encoding="utf-8")
    m = re.search(r"^## (\S+)\n+((?:- .*\n?)+)", notes, re.M)
    check(m and m.group(1) == version, f"PKG-004 the top entry of PATCH_NOTES.md is the current version {version}")
    top_lines = [line.strip() for line in m.group(2).strip().splitlines()]
    en = MODDESC.findtext("description/en").strip()
    check(en.endswith(f"Changelog {version}:\n" + "\n".join(top_lines)),
          "PKG-004 the English description ends with the changelog of the current version, as in PATCH_NOTES.md")
    for lang, name in (("de", "German"), ("fr", "French")):
        text = (MODDESC.findtext(f"description/{lang}") or "").strip()
        tail = text.rsplit("\n\n", 1)[-1].splitlines()
        check(tail[0] == f"Changelog {version}:" and len(tail) - 1 == len(top_lines)
              and all(t.startswith("- ") for t in tail[1:]),
              f"PKG-004 the {name} description ends with the changelog of the current version, one line per entry")


def dds_header(rel):
    header = (ROOT / rel).read_bytes()[:128]
    height, width = struct.unpack("<II", header[12:20])
    return header[:4], width, height, header[84:88]


@test
def icon_and_texture_formats():
    check(dds_header("icon_ParkingBrake.dds") == (b"DDS ", 512, 512, b"DXT1"),
          f"PKG-005 the icon is a 512 x 512 DDS in DXT1: {dds_header('icon_ParkingBrake.dds')}")
    for rel in ("textures/parkingBrake_symbol.dds", "textures/parkingBrake_text.dds"):
        check(dds_header(rel) == (b"DDS ", 144, 160, b"DXT5"), f"PKG-005 {rel} is a 144 x 160 DDS in DXT5: {dds_header(rel)}")


@test
def modhub_notes_give_the_version():
    version = MODDESC.findtext("version")
    notes = (ROOT / "modhub" / "README.md").read_text(encoding="utf-8")
    m = re.search(r"^\| Version \| (.+?) \|$", notes, re.M)
    shown = m and ".".join(re.findall(r"`(\d+)`", m.group(1)))
    check(shown == version, f"PKG-006 modhub/README.md gives the current version {version}: {shown}")


@test
def key_binding():
    actions = MODDESC.findall("actions/action")
    check([(a.get("name"), a.get("category")) for a in actions] == [("PARKING_BRAKE_TOGGLE", "VEHICLE")],
          "PKG-010 one vehicle action PARKING_BRAKE_TOGGLE")
    bindings = [(b.get("device"), b.get("input")) for b in MODDESC.findall("inputBinding/actionBinding/binding")]
    check(MODDESC.find("inputBinding/actionBinding").get("action") == "PARKING_BRAKE_TOGGLE",
          "PKG-010 the binding is for PARKING_BRAKE_TOGGLE")
    check(bindings == [("KB_MOUSE_DEFAULT", "KEY_backslash")],
          f"PKG-010 backslash on keyboard and mouse, no controller binding: {bindings}")
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true)")
    check(g.ev("v.actionEventsAdded[1].actionName") == "PARKING_BRAKE_TOGGLE", "PKG-010 the script uses this action")


@test
def docs_name_the_key():
    binding = MODDESC.find("inputBinding/actionBinding/binding").get("input")
    check(binding == "KEY_backslash", "PKG-011 the binding is backslash")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check("Press backslash (`\\`)" in readme, "PKG-011 the README names backslash")
    en = MODDESC.findtext("description/en")
    check("Hotkeys: Backslash (\\)" in en and "Controller: none by default" in en,
          "PKG-011 the English description names backslash and no controller binding")
    de = MODDESC.findtext("description/de")
    check("Backslash (\\)" in de and "Controller: standardmäßig keine Belegung" in de,
          "PKG-011 the German description names backslash and no controller binding")


@test
def english_texts_and_keys():
    texts = english_texts()
    expected = {
        "input_PARKING_BRAKE_TOGGLE": "Parking brake on/off",
        "action_parkingBrakeApply": "Apply parking brake",
        "action_parkingBrakeRelease": "Release parking brake",
        "warning_parkingBrakeOn": "Parking brake is on",
    }
    check(texts == expected, f"PKG-012 the English texts: {texts}")
    for a in MODDESC.findall("actions/action"):
        check("input_" + a.get("name") in texts, f"PKG-012 the controls menu has a text for {a.get('name')}")
    used = set()
    for rel in (REGISTER, SPEC_SCRIPT, HUD):
        used |= set(re.findall(r'getText\("([^"]+)"\)', (ROOT / rel).read_text(encoding="utf-8")))
    check(used and used <= set(texts), f"PKG-012 every text key the scripts use is defined: {sorted(used - set(texts))}")
    g = new_game()
    g.run("v = newVehicle(); fire(v, 'onRegisterActionEvents', true, true); v:setParkingBrake(true); "
          "v.spec_drivable.axisForward = 1; fire(v, 'onUpdate', 16, true, true, false)")
    check(g.ev("#MISSING_TEXTS") == 0, "PKG-012 no text is missing in use")


@test
def german_and_french_texts():
    expected = {
        "de": {
            "input_PARKING_BRAKE_TOGGLE": "Feststellbremse an/aus",
            "action_parkingBrakeApply": "Feststellbremse anziehen",
            "action_parkingBrakeRelease": "Feststellbremse lösen",
            "warning_parkingBrakeOn": "Feststellbremse ist angezogen",
        },
        "fr": {
            "input_PARKING_BRAKE_TOGGLE": "Frein de stationnement serrer/desserrer",
            "action_parkingBrakeApply": "Serrer le frein de stationnement",
            "action_parkingBrakeRelease": "Desserrer le frein de stationnement",
            "warning_parkingBrakeOn": "Le frein de stationnement est serré",
        },
    }
    for lang, want in expected.items():
        texts = {t.get("name"): t.findtext(lang) for t in MODDESC.find("l10n")}
        check(texts == want, f"PKG-013 the {lang} texts: {texts}")
    check(MODDESC.findtext("title/de") == "Feststellbremse Pro Edition", "PKG-013 the German title")
    check(MODDESC.find("title/fr") is None, "PKG-013 no French title in modDesc (TestRunner: every title word capitalized)")
    notes = (ROOT / "modhub" / "README.md").read_text(encoding="utf-8")
    check("| Title German | Feststellbremse Pro Edition |" in notes, "PKG-013 the German title matches the ModHub page")
    page_fr = re.search(r"## Description French\n```text\n(.*?)\n```", notes, re.S).group(1).strip()
    fr = MODDESC.findtext("description/fr").strip()
    check(fr.startswith(page_fr + "\n\nChangelog "), "PKG-013 the French description is the ModHub page's, then its changelog")


@test
def specialization_is_added():
    g = new_game()
    check(g.ev("#SPECS_ADDED") == 1, "PKG-020 the specialization is added once")
    added = g.ev("SPECS_ADDED[1]")
    check(added.name == "parkingBrake" and added.className == "ParkingBrake"
          and added.filename == MOD_DIR + SPEC_SCRIPT, "PKG-020 parkingBrake, class ParkingBrake, scripts/ParkingBrake.lua")
    g = new_game(scripts=[])
    g.run("g_specializationManager.specializations.parkingBrake = {name = 'parkingBrake'}")
    g.source(MOD_DIR + REGISTER)
    check(g.ev("#SPECS_ADDED") == 0, "PKG-020 not added again when one of that name is already there")


def vehicle_types(g, extra=""):
    g.run("tm = newTypeManager('vehicle', {"
          "tractor = {Drivable, Motorized}, truck = {Motorized, Drivable}, horse = {Drivable, Rideable}, "
          "trailer = {Motorized}, already = {Drivable, {name = '" + SPEC_NAME + "'}}" + extra + "})")
    g.run("tm:validateTypes()")
    return sorted(g.list("tm.added"))


@test
def drivable_types_get_it():
    g = new_game()
    added = vehicle_types(g)
    check(added == ["tractor=" + SPEC_NAME, "truck=" + SPEC_NAME],
          f"PKG-021 every drivable type gets the parking brake once, not the one that has it: {added}")
    check(g.list("LOG") == ["[ParkingBrake] Added parking brake to 2 vehicle types"], f"PKG-021 the log line: {g.list('LOG')}")
    check(g.ev("#VALIDATED == 1 and VALIDATED[1].typeName == 'vehicle' and VALIDATED[1].addedBefore == 2"),
          "PKG-021 the game's own check runs afterwards")


@test
def horses_and_other_managers():
    g = new_game()
    added = vehicle_types(g)
    check(not any(a.startswith(("horse=", "trailer=")) for a in added),
          "PKG-022 horses and types without Drivable don't get it")
    g = new_game()
    g.run("Rideable = nil")
    added = vehicle_types(g)
    check("horse=" + SPEC_NAME in added and len(added) == 3, "PKG-022 without Rideable every drivable type gets it")
    g = new_game()
    g.run("pm = newTypeManager('placeable', {shed = {Drivable, Placeable}}); pm:validateTypes()")
    g.run("hm = newTypeManager('handTool', {chainsaw = {Drivable}}); hm:validateTypes()")
    check(g.ev("#pm.added") == 0 and g.ev("#hm.added") == 0 and g.ev("#LOG") == 0,
          "PKG-022 other type managers (placeables, hand tools) are left alone and log nothing")
    check(g.ev("#VALIDATED == 2 and VALIDATED[1].typeName == 'placeable' and VALIDATED[2].typeName == 'handTool'"),
          "PKG-022 their own check still runs")


@test
def prerequisites():
    g = new_game()
    check(g.ev("ParkingBrake.prerequisitesPresent({Motorized, Drivable})") is True, "PKG-023 met with Drivable")
    check(g.ev("ParkingBrake.prerequisitesPresent({Motorized})") is False, "PKG-023 not met without Drivable")
    check(g.ev("ParkingBrake.prerequisitesPresent({})") is False, "PKG-023 not met with nothing")


@test
def functions_and_listeners():
    g = new_game()
    g.run("vt = {functions = {}, overwritten = {}, listeners = {}}; ParkingBrake.registerFunctions(vt); "
          "ParkingBrake.registerOverwrittenFunctions(vt); ParkingBrake.registerEventListeners(vt)")
    functions = sorted(g.ev("vt.functions").keys())
    check(functions == ["getIsParkingBrakeLightOn", "getIsParkingBrakeOn", "setParkingBrake"],
          f"PKG-024 the vehicle functions: {functions}")
    check(g.ev("vt.functions.setParkingBrake == ParkingBrake.setParkingBrake "
               "and vt.functions.getIsParkingBrakeOn == ParkingBrake.getIsParkingBrakeOn "
               "and vt.functions.getIsParkingBrakeLightOn == ParkingBrake.getIsParkingBrakeLightOn"),
          "PKG-024 each function is the specialization's own")
    overwritten = sorted(g.ev("vt.overwritten").keys())
    check(overwritten == ["updateVehiclePhysics"] and g.ev("vt.overwritten.updateVehiclePhysics == ParkingBrake.updateVehiclePhysics"),
          "PKG-024 updateVehiclePhysics is taken over")
    listeners = sorted(g.ev("vt.listeners[%d].name" % i) for i in range(1, g.ev("#vt.listeners") + 1))
    check(listeners == sorted(["onLoad", "onReadStream", "onWriteStream", "onReadUpdateStream", "onWriteUpdateStream",
                               "onUpdate", "onRegisterActionEvents"]), f"PKG-024 the event listeners: {listeners}")
    check(all(g.ev("vt.listeners[%d].spec == ParkingBrake" % i) for i in range(1, 8)), "PKG-024 all for ParkingBrake")
