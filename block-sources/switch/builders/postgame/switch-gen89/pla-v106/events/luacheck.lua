local ok_n, bad_n, same_n = 0, 0, 0
for _, path in ipairs(arg) do
  local fh = assert(io.open(path, "rb"))
  local data = fh:read("a")
  fh:close()
  local fn, err = load(data, "=" .. path, "b")
  if fn then
    ok_n = ok_n + 1
    local strip = string.dump(fn, true)
    local full = string.dump(fn, false)
    local same = (strip == data) or (full == data)
    if same then same_n = same_n + 1 end
    print(string.format("LOADOK %s redump-identical=%s", path, tostring(same)))
  else
    bad_n = bad_n + 1
    print(string.format("LOADFAIL %s %s", path, tostring(err)))
  end
end
print(string.format("loaded %d failed %d redump-identical %d", ok_n, bad_n, same_n))
