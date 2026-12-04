-- A small stand-in for Farming Simulator 25, enough to load and run the mod's real scripts offline (tests/harness.py
-- loads this first, then the scripts in modDesc order). Everything the scripts do to the game is recorded in the
-- tables below so the Python tests can check it. MOD_DIR, L10N (English texts) and INPUT_ACTIONS come from Python.

g_currentModName = "FS25_ParkingBrake_ProEdition"
g_currentModDirectory = MOD_DIR
g_time = 0

LOG = {}
Logging = {
    info = function(fmt, ...) table.insert(LOG, string.format(fmt, ...)) end,
}

-- GIANTS' Utils helpers, as the game defines them
Utils = {
    getFilename = function(filename, baseDir) return baseDir .. filename end,
    prependedFunction = function(oldFunc, newFunc)
        return function(...) newFunc(...); return oldFunc(...) end
    end,
    appendedFunction = function(oldFunc, newFunc)
        return function(...) oldFunc(...); newFunc(...) end
    end,
    overwrittenFunction = function(oldFunc, newFunc)
        return function(self, ...) return newFunc(self, oldFunc, ...) end
    end,
}

-- Lua 5.1 has no bit32 (the game provides it)
bit32 = {
    band = function(a, b)
        local result, bitValue = 0, 1
        while a > 0 and b > 0 do
            if a % 2 == 1 and b % 2 == 1 then result = result + bitValue end
            a, b, bitValue = math.floor(a / 2), math.floor(b / 2), bitValue * 2
        end
        return result
    end,
}

-- the game's text lookup: a missing key gives the game's "Missing '<key>' in l10n" text
g_i18n = {
    getText = function(self, key)
        local text = L10N[key]
        if text == nil then
            MISSING_TEXTS[#MISSING_TEXTS + 1] = key
            return "Missing '" .. key .. "' in l10n"
        end
        return text
    end,
}
MISSING_TEXTS = {}

InputAction = INPUT_ACTIONS
GS_PRIO_HIGH = 7

-- specializations ----------------------------------------------------------------------------------------------
Drivable = {name = "Drivable", CRUISECONTROL_STATE_OFF = 0, CRUISECONTROL_STATE_ACTIVE = 1, CRUISECONTROL_STATE_FULL = 2}
Rideable = {name = "Rideable"}
Motorized = {name = "Motorized"}
Placeable = {name = "Placeable"}

SpecializationUtil = {
    hasSpecialization = function(spec, list)
        for _, s in ipairs(list) do if s == spec then return true end end
        return false
    end,
    registerFunction = function(vt, name, fn) vt.functions[name] = fn end,
    registerOverwrittenFunction = function(vt, name, fn) vt.overwritten[name] = fn end,
    registerEventListener = function(vt, name, spec) table.insert(vt.listeners, {name = name, spec = spec}) end,
}

-- addSpecialization loads the class file, the way the game's specialization manager does
SPECS_ADDED = {}
g_specializationManager = {
    specializations = {},
    getSpecializationByName = function(self, name) return self.specializations[name] end,
    addSpecialization = function(self, name, className, filename, customEnvironment)
        table.insert(SPECS_ADDED, {name = name, className = className, filename = filename})
        SOURCE(filename)
        self.specializations[name] = {name = name, className = className, class = _G[className]}
    end,
}

-- the vehicle type manager: validateTypes is what the register script prepends
VALIDATED = {}
TypeManager = {}
function TypeManager.validateTypes(self)
    table.insert(VALIDATED, {typeName = self.typeName, addedBefore = #(self.added or {})})
end

function newTypeManager(typeName, types)
    local manager = {typeName = typeName, types = {}, added = {}}
    for name, specs in pairs(types) do
        local entry = {specializations = specs, specializationsByName = {}}
        for _, spec in ipairs(specs) do entry.specializationsByName[spec.name] = spec end
        manager.types[name] = entry
    end
    function manager:addSpecialization(typeName, specName)
        table.insert(self.added, typeName .. "=" .. specName)
        self.types[typeName].specializationsByName[specName] = {name = specName}
    end
    manager.validateTypes = function(self) return TypeManager.validateTypes(self) end
    return manager
end

-- savegame schema and XML files ---------------------------------------------------------------------------------
XMLValueType = {BOOL = "BOOL", INT = "INT", STRING = "STRING"}
SCHEMA = {}
Vehicle = {
    xmlSchemaSavegame = {
        register = function(self, valueType, path, description, default)
            table.insert(SCHEMA, {valueType = valueType, path = path, description = description, default = default})
        end,
    },
}

function newXMLFile(values)
    local xml = {values = values or {}, reads = {}, writes = {}}
    function xml:getValue(key, default)
        table.insert(self.reads, key)
        local value = self.values[key]
        if value == nil then return default end
        return value
    end
    function xml:setValue(key, value)
        table.insert(self.writes, key)
        self.values[key] = value
    end
    return xml
end

-- network: one typed queue per stream id, so a reader that reads in another order fails --------------------------
STREAMS = {}
local function push(streamId, kind, value)
    STREAMS[streamId] = STREAMS[streamId] or {}
    table.insert(STREAMS[streamId], {kind = kind, value = value})
end
local function pop(streamId, kind)
    local queue = STREAMS[streamId]
    if queue == nil or #queue == 0 then error("stream " .. tostring(streamId) .. ": read " .. kind .. " past the end") end
    local item = table.remove(queue, 1)
    if item.kind ~= kind then error("stream " .. tostring(streamId) .. ": read " .. kind .. " but " .. item.kind .. " was written") end
    return item.value
end
function streamWriteBool(streamId, value)
    if type(value) ~= "boolean" then error("streamWriteBool with a " .. type(value)) end
    push(streamId, "bool", value)
    return value
end
function streamReadBool(streamId) return pop(streamId, "bool") end
NetworkUtil = {
    writeNodeObject = function(streamId, object) push(streamId, "node", object) end,
    readNodeObject = function(streamId) return pop(streamId, "node") end,
}
function streamItems(streamId)
    local list = {}
    for i, item in ipairs(STREAMS[streamId] or {}) do list[i] = item.kind .. ":" .. tostring(item.value) end
    return list
end

-- events
EVENT_CLASSES = {}
Event = {}
function Event.new(mt) return setmetatable({}, mt) end
function Class(members, baseClass)
    local mt = {__index = members}
    if baseClass ~= nil then setmetatable(members, {__index = baseClass}) end
    return mt
end
function InitEventClass(classObject, className) EVENT_CLASSES[className] = classObject end

function newConnection(isServer)
    local connection = {isServer = isServer, sent = {}}
    function connection:getIsServer() return self.isServer end
    function connection:sendEvent(event) table.insert(self.sent, event) end
    return connection
end

BROADCASTS = {}
function newServer()
    return {
        broadcastEvent = function(self, event, sendLocal, ignoreConnection, object)
            table.insert(BROADCASTS, {event = event, sendLocal = sendLocal, ignoreConnection = ignoreConnection, object = object})
        end,
    }
end
SERVER_CONNECTION = newConnection(true)
function newClient()
    return {getServerConnection = function(self) return SERVER_CONNECTION end}
end
g_server = newServer()
g_client = newClient()

-- mission, input --------------------------------------------------------------------------------------------------
WARNINGS = {}
g_currentMission = {
    showBlinkingWarning = function(self, text, duration) table.insert(WARNINGS, {text = text, duration = duration}) end,
}

TEXTS = {}
PRIORITIES = {}
g_inputBinding = {
    setActionEventText = function(self, id, text) table.insert(TEXTS, {id = id, text = text}) end,
    setActionEventTextPriority = function(self, id, priority) table.insert(PRIORITIES, {id = id, priority = priority}) end,
}

-- the game's wheel physics, which the parking brake script prepends
WHEEL_CALLS = {}
WheelsUtil = {
    updateWheelsPhysics = function(vehicle, dt, currentSpeed, acceleration, doHandbrake, stopAndGoBraking)
        table.insert(WHEEL_CALLS, {vehicle = vehicle, dt = dt, currentSpeed = currentSpeed, acceleration = acceleration,
            doHandbrake = doHandbrake, stopAndGoBraking = stopAndGoBraking})
    end,
}

-- vehicles ------------------------------------------------------------------------------------------------------
SPEC_TABLE = "spec_" .. g_currentModName .. ".parkingBrake"

local function basePhysics(self, axisForward, axisSide, doHandbrake, dt)
    table.insert(self.physicsCalls, {axisForward = axisForward, axisSide = axisSide, doHandbrake = doHandbrake, dt = dt})
    return "physics result"
end

-- o: isServer, isClient (default both true), noGetIsEntered, savegame, noLoad
function newVehicle(o)
    o = o or {}
    local vt = {functions = {}, overwritten = {}, listeners = {}}
    ParkingBrake.registerFunctions(vt)
    ParkingBrake.registerOverwrittenFunctions(vt)
    ParkingBrake.registerEventListeners(vt)

    local v = {
        vt = vt,
        isServer = o.isServer ~= false,
        isClient = o.isClient ~= false,
        aiActive = false,
        entered = true,
        synchronized = true,
        cruiseState = Drivable.CRUISECONTROL_STATE_OFF,
        cruiseSets = {},
        dirtyRaised = {},
        nextDirtyFlag = 4,
        physicsCalls = {},
        actionEventsAdded = {},
        actionEventsCleared = 0,
        spec_drivable = {axisForward = 0},
    }
    v[SPEC_TABLE] = {}
    for name, fn in pairs(vt.functions) do v[name] = fn end
    v.updateVehiclePhysics = basePhysics
    for name, fn in pairs(vt.overwritten) do
        local superFunc = v[name]
        v[name] = function(self, ...) return fn(self, superFunc, ...) end
    end

    function v:getIsAIActive() return self.aiActive end
    function v:getCruiseControlState() return self.cruiseState end
    function v:setCruiseControlState(state)
        table.insert(self.cruiseSets, state)
        self.cruiseState = state
    end
    function v:getNextDirtyFlag()
        local flag = self.nextDirtyFlag
        self.nextDirtyFlag = flag * 2
        return flag
    end
    function v:raiseDirtyFlags(flag) table.insert(self.dirtyRaised, flag) end
    function v:clearActionEventsTable(t)
        self.actionEventsCleared = self.actionEventsCleared + 1
        for k in pairs(t) do t[k] = nil end
    end
    function v:addActionEvent(t, actionName, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState)
        if self.noActionEventId then
            -- the game could not add the action (e.g. the input is not available): no id
            table.insert(self.actionEventsAdded, {actionName = actionName})
            return false, nil
        end
        local id = "actionEvent" .. (#self.actionEventsAdded + 1)
        table.insert(self.actionEventsAdded, {id = id, actionName = actionName, target = target, callback = callback,
            triggerUp = triggerUp, triggerDown = triggerDown, triggerAlways = triggerAlways, startActive = startActive,
            callbackState = callbackState})
        t[actionName] = {actionEventId = id}
        return true, id
    end
    if not o.noGetIsEntered then
        function v:getIsEntered() return self.entered end
    end
    function v:getIsSynchronized() return self.synchronized end

    if not o.noLoad then fire(v, "onLoad", o.savegame) end
    return v
end

-- calls a vehicle event the way the game does: only if the specialization registered for it
function fire(v, eventName, ...)
    for _, listener in ipairs(v.vt.listeners) do
        if listener.name == eventName then
            local fn = listener.spec[eventName]
            return fn(v, ...)
        end
    end
    error("ParkingBrake does not listen to " .. eventName)
end

function spec(v) return v[SPEC_TABLE] end

-- the speedometer -------------------------------------------------------------------------------------------------
DRAWN = {}
OVERLAYS = {}
GAME_DRAWS = {}
GAME_DELETES = {}
SX, SY = 0.001, 0.002   -- screen units per pixel, different on each axis so a swap shows

Overlay = {}
function Overlay.new(filename, x, y, width, height)
    local overlay = {filename = filename, x = x, y = y, width = width, height = height, color = nil, deleted = false}
    function overlay:setDimension(width, height) self.width, self.height = width, height end
    function overlay:setColor(r, g, b, a) self.color = {r, g, b, a} end
    function overlay:setPosition(x, y) self.x, self.y = x, y end
    function overlay:render()
        table.insert(DRAWN, {filename = self.filename, x = self.x, y = self.y, width = self.width,
            height = self.height, r = self.color[1], g = self.color[2], b = self.color[3], a = self.color[4]})
    end
    function overlay:delete() self.deleted = true end
    table.insert(OVERLAYS, overlay)
    return overlay
end

SpeedMeterDisplay = {}
SpeedMeterDisplay.storeScaledValues = function(self)
    self.gameStoredValues = (self.gameStoredValues or 0) + 1
end
SpeedMeterDisplay.delete = function(self)
    table.insert(GAME_DELETES, {symbolLeft = self.parkingBrakeSymbol ~= nil})
end
SpeedMeterDisplay.draw = function(self)
    table.insert(GAME_DRAWS, {gearBarScaleWidth = self.gearBarScaleWidth, drawnBefore = #DRAWN})
end

function newDisplay(vehicle)
    local display = setmetatable({vehicle = vehicle, isVehicleDrawSafe = true, gearBarScaleWidth = 0.05,
        gearIcon = {x = 0.8, y = 0.1, width = 0.02, height = 0.04}}, {__index = SpeedMeterDisplay})
    function display:scalePixelValuesToScreenVector(x, y) return x * SX, y * SY end
    function display:scalePixelToScreenWidth(x) return x * SX end
    return display
end
