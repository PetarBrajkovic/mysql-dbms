-- Turn Obsidian callouts ("> [!type] Title" + body) into
-- <div class="callout callout-type"><div class="callout-title">Title</div>...</div>
-- and translate the session-log titles to Serbian.

local titles = {
  { "^PI$", "Tutor (pi)" },
  { "^YOU$", "Student" },
  { "^Quiz — correct ✓$", "Kviz — tačno ✓" },
  { "^Quiz — incorrect ✗$", "Kviz — netačno ✗" },
  { "^Quiz — I don.-t know$", "Kviz — ne znam" },
  { "^Quiz — cancelled$", "Kviz — prekinut" },
  { "^Quiz$", "Kviz" },
  { "^Answer$", "Odgovor" },
  { "^Question — ", "Pitanje — " },
  { "^Question$", "Pitanje" },
  { "^SKILL loaded: ", "Učitana veština: " },
}

local function translate(t)
  for _, p in ipairs(titles) do
    local r, n = t:gsub(p[1], p[2])
    if n > 0 then return r end
  end
  return t
end

function BlockQuote(el)
  local first = el.content[1]
  if not first or (first.t ~= "Para" and first.t ~= "Plain") then return nil end
  local head = first.content[1]
  if not head or head.t ~= "Str" then return nil end
  local kind, rest = head.text:match("^%[!(%a+)%][-+]?(.*)$")
  if not kind then return nil end

  -- title = inlines up to the first line break; body = the remainder
  local title, body = pandoc.List(), pandoc.List()
  if rest ~= "" then title:insert(pandoc.Str(rest)) end
  local in_title = true
  for i = 2, #first.content do
    local x = first.content[i]
    if in_title and (x.t == "SoftBreak" or x.t == "LineBreak") then
      in_title = false
    elseif in_title then
      title:insert(x)
    else
      body:insert(x)
    end
  end

  local blocks = pandoc.List()
  local ttext = translate(pandoc.utils.stringify(title):gsub("^%s+", ""))
  blocks:insert(pandoc.Div({ pandoc.Plain({ pandoc.Str(ttext) }) }, { class = "callout-title" }))
  if #body > 0 then blocks:insert(pandoc.Para(body)) end
  for i = 2, #el.content do blocks:insert(el.content[i]) end
  local attr = { class = "callout callout-" .. kind:lower() }
  if #blocks == 1 then attr["data-turn"] = "1" end  -- header only: content follows outside
  return pandoc.Div(blocks, attr)
end

-- md-log writes a turn as a header-only callout followed by plain blocks.
-- Pull those blocks into the header's div, up to the next callout.
function Pandoc(doc)
  local out, cur = pandoc.List(), nil
  for _, b in ipairs(doc.blocks) do
    local is_callout = b.t == "Div" and b.classes:includes("callout")
    if is_callout then
      cur = (b.attributes["data-turn"] == "1") and b or nil
      b.attributes["data-turn"] = nil
      out:insert(b)
    elseif cur then
      cur.content:insert(b)
    else
      out:insert(b)
    end
  end
  doc.blocks = out
  return doc
end
