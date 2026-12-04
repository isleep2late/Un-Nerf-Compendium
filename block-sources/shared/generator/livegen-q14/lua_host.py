#!/usr/bin/env python3
"""lua_host.py: runs livegen.lua in the stock Lua 5.4 runtime (the distribution's liblua5.4.so.0) through ctypes.
No `lua` executable is installed on this PC; the shared library is the unmodified Lua 5.4 interpreter.
run(table_path, mode, theme, partner, size, flags, level, seed0, count) -> bytes in lgrun's format."""
import ctypes
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_lib = None


def lib():
    global _lib
    if _lib is None:
        L = ctypes.CDLL("liblua5.4.so.0")
        L.luaL_newstate.restype = ctypes.c_void_p
        L.luaL_openlibs.argtypes = [ctypes.c_void_p]
        L.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        L.luaL_loadstring.restype = ctypes.c_int
        L.lua_pcallk.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p,
                                 ctypes.c_void_p]
        L.lua_pcallk.restype = ctypes.c_int
        L.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_size_t)]
        L.lua_tolstring.restype = ctypes.c_void_p
        L.lua_close.argtypes = [ctypes.c_void_p]
        _lib = L
    return _lib


CHUNK = r"""
package.path = "%s" .. "/?.lua;" .. package.path
local LG = require("livegen")
local f = assert(io.open("%s", "rb")); local T = f:read("a"); f:close()
local mode, theme, partner, size, flags, level, seed0, count = %d, %d, %d, %d, %d, %d, %d, %d
local req = string.char(mode, theme, partner, size, flags, level) .. string.rep("\0", 30)
local parts = {}
for i = 0, count - 1 do
  local s = (seed0 + i) & 0xFFFFFFFF
  local n, out = LG.generate(T, req, s)
  local nb = n < 0 and (0xF0 + (n & 15)) or n
  parts[#parts + 1] = string.char(nb) .. out .. string.rep("\238", 240 - #out)
end
return table.concat(parts), _VERSION
"""


def run(table_path, mode, theme, partner, size, flags, level, seed0, count):
    L = lib()
    st = L.luaL_newstate()
    try:
        L.luaL_openlibs(st)
        src = CHUNK % (HERE, table_path, mode, theme, partner, size, flags, level, seed0, count)
        if L.luaL_loadstring(st, src.encode()) != 0 or L.lua_pcallk(st, 0, 2, 0, None, None) != 0:
            n = ctypes.c_size_t()
            p = L.lua_tolstring(st, -1, ctypes.byref(n))
            raise RuntimeError(ctypes.string_at(p, n.value).decode(errors="replace"))
        n = ctypes.c_size_t()
        p = L.lua_tolstring(st, -2, ctypes.byref(n))
        data = ctypes.string_at(p, n.value)
        p2 = L.lua_tolstring(st, -1, ctypes.byref(n))
        run.version = ctypes.string_at(p2, n.value).decode()
        return data
    finally:
        L.lua_close(st)
