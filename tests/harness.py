"""A small stand-in for Farming Simulator 25, enough to run the mod's real scripts offline.

tests/game.lua holds the engine stubs (vehicles, type manager, network streams, overlays, ...). `new_game()` loads it
into Lua 5.1 (the lupa package), then the scripts modDesc.xml lists, in its order, unchanged; the register script
adds the specialization, and the stub specialization manager loads scripts/ParkingBrake.lua from the file name it is
given, as the game does. The English texts and the input actions come from the real modDesc.xml.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = ROOT.as_posix() + "/"
MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()
SCRIPTS = [f.get("filename") for f in MODDESC.find("extraSourceFiles")]
SPEC_NAME = "FS25_ParkingBrake_ProEdition.parkingBrake"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-9):
    return a is not None and b is not None and abs(a - b) <= tol


def english_texts():
    return {t.get("name"): t.findtext("en") for t in MODDESC.find("l10n")}


class Game:
    def __init__(self, scripts=None):
        self.lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()
        g.MOD_DIR = MOD_DIR
        g.L10N = self.table(english_texts())
        g.INPUT_ACTIONS = self.table({a.get("name"): a.get("name") for a in MODDESC.find("actions")})
        self._load = self.lua.eval(
            "function(src, name) local f, err = loadstring(src, '@' .. name); if not f then error(err) end; f() end")
        self.sourced = []
        g.SOURCE = self.source
        self._load((ROOT / "tests" / "game.lua").read_text(encoding="utf-8"), "tests/game.lua")
        for rel in (SCRIPTS if scripts is None else scripts):
            self.source(MOD_DIR + rel)
        # the game initializes each specialization once all are added
        if self.ev("ParkingBrake ~= nil and ParkingBrake.initSpecialization ~= nil"):
            self.run("ParkingBrake.initSpecialization()")

    def source(self, path):
        path = str(path)
        self.sourced.append(path)
        text = pathlib.Path(path).read_text(encoding="utf-8")
        self._load(CONTINUE_RE.sub("do end", text), path[len(MOD_DIR):] if path.startswith(MOD_DIR) else path)

    def table(self, d):
        return self.lua.table_from(d)

    def run(self, code):
        self._load(code, "test")

    def ev(self, expr):
        return self.lua.eval(expr)

    def list(self, expr):
        t = self.ev(expr)
        return [t[i] for i in range(1, len(t) + 1)]


def new_game(scripts=None):
    return Game(scripts)
