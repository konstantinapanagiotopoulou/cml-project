-- Apply a grid and header-only shading to Pandoc's PDF tables.
function Table(tbl)
  -- Preserve explicit column proportions when serializing the processed table.
  local header = pandoc.utils.stringify(tbl.head)
  local is_results = #tbl.colspecs == 5 and header:match('Mean ATE') and header:match('RMSE')
  local notes = tbl.attributes['table-notes']
  local has_notes = notes and notes ~= ''
  notes = notes or ''
  -- Keep Greek text in attributes intact through Quarto, then typeset it as math.
  notes = notes:gsub('τ', function() return '$\\tau$' end)
  notes = notes:gsub('γ', function() return '$\\gamma$' end)
  local note_blocks = pandoc.read(notes, 'markdown').blocks
  local widths = tbl.attributes['tbl-colwidths']
  if is_results then
    widths = '7,46,17,15,15'
  elseif #tbl.colspecs == 3 and header:match('Mean paired difference') then
    widths = '12,46,42'
  elseif #tbl.colspecs == 2 and
      (tbl.identifier == 'tbl-notation' or header:match('Symbol') and header:match('Definition')) then
    widths = '18,82'
  elseif #tbl.colspecs == 2 and header:match('Assumption') and header:match('Statement') then
    widths = '25,75'
  end
  if widths then
    local values, total = {}, 0
    for value in tostring(widths):gmatch('[%d.]+') do
      values[#values + 1] = tonumber(value)
      total = total + tonumber(value)
    end
    if #values == #tbl.colspecs and total > 0 then
      for i, col in ipairs(tbl.colspecs) do
        tbl.colspecs[i] = {col[1], values[i] / total}
      end
    end
  end
  if FORMAT:match('html') then
    if is_results then
      local previous_gamma = nil
      for _, body in ipairs(tbl.bodies) do
        for _, row in ipairs(body.body) do
          local gamma = pandoc.utils.stringify(row.cells[1].contents)
          if previous_gamma and gamma ~= previous_gamma then
            for _, cell in ipairs(row.cells) do
              cell.attr.attributes['style'] = 'border-top: 2px solid #273444;'
            end
          end
          previous_gamma = gamma
        end
      end
    end
    if not has_notes then return tbl end
    local note_inlines = pandoc.Inlines({
      pandoc.Strong({pandoc.Str('Notes:')}), pandoc.Space()
    })
    note_inlines:extend(note_blocks[1].content)
    local notes = pandoc.Div({pandoc.Para(note_inlines)},
                            pandoc.Attr('', {'table-notes'}))
    return {tbl, notes}
  end
  if not FORMAT:match('latex') then return tbl end
  for _, row in ipairs(tbl.head.rows) do
    for _, cell in ipairs(row.cells) do
      cell.contents:insert(1, pandoc.RawBlock('latex', '\\cellcolor{boxTitle}\\sffamily\\bfseries\\upshape'))
    end
  end
  local tex = pandoc.write(pandoc.Pandoc({tbl}), 'latex')
  -- Replace the writer's column specification, retaining column proportions.
  local start, finish = tex:find('\\begin{longtable}')
  if not start then return nil end
  local pos = finish + 1
  if tex:sub(pos, pos) == '[' then
    pos = assert(tex:find(']', pos, true)) + 1
  end
  local first, last = tex:find('%b{}', pos)
  local columns = {'|'}
  for _, col in ipairs(tbl.colspecs) do
    local width = col[2]
    if not width or width == 0 then width = 1 / #tbl.colspecs end
    columns[#columns + 1] = string.format(
      '>{\\raggedright\\arraybackslash}p{\\dimexpr %.5f\\linewidth-2\\tabcolsep-\\arrayrulewidth\\relax}|', width)
  end
  tex = tex:sub(1, first) .. table.concat(columns) .. tex:sub(last)
  -- Ordinary rules meet the vertical borders without booktabs spacing.
  tex = tex:gsub('\\toprule[^\n]*', '\\hline')
  tex = tex:gsub('\\midrule[^\n]*', '')
  tex = tex:gsub('\\bottomrule[^\n]*', '')
  tex = tex:gsub('\\tabularnewline', '\\tabularnewline\\hline')
  tex = tex:gsub('\\\\\n', '\\\\\\hline\n')
  -- Preserve explicit math delimiters when Quarto serializes note fragments.
  local latex_notes = pandoc.Pandoc(note_blocks):walk({
    Math = function(math)
      return pandoc.RawInline('latex', '\\(' .. math.text .. '\\)')
    end
  })
  -- Notes follow the table body rather than appearing in its caption.
  if has_notes then
  tex = tex .. '\n\\par\\noindent{\\footnotesize\\notelabel ' ..
        pandoc.write(latex_notes, 'latex') .. '\\par}\n'
  end
  -- Keep results portrait and distinguish adjacent gamma groups.
  if is_results then
    local previous_gamma = nil
    tex = tex:gsub('\n([%d%.]+) &', function(gamma)
      local separator = '\n'
      if previous_gamma and gamma ~= previous_gamma then
        separator = '\n\\noalign{\\hrule height 1.1pt}\n'
      end
      previous_gamma = gamma
      return separator .. gamma .. ' &'
    end)
    tex = '\\begingroup\\small\n' .. tex .. '\\endgroup\n'
  end
  return pandoc.RawBlock('latex', tex)
end

-- A display at the start of a fresh paragraph creates an extra blank baseline.
-- Keep it in the preceding prose paragraph without changing its math or label.
local function compact_equation_paragraphs(blocks)
  if not FORMAT:match('latex') then return nil end
  local result = pandoc.List()
  for _, block in ipairs(blocks) do
    local first = block.t == 'Para' and block.content[1] or nil
    local display = first and (
      first.t == 'Math' and first.mathtype == 'DisplayMath' or
      first.t == 'RawInline' and first.format == 'latex' and
        first.text:match('^\\begin{equation'))
    local previous = result[#result]
    if display and previous and previous.t == 'Para' then
      previous.content:insert(pandoc.SoftBreak())
      previous.content:extend(block.content)
    else
      result:insert(block)
    end
  end
  return result
end

-- HTML display equations need their own block, not a justified prose paragraph.
local function contains_display(inline)
  if inline.t == 'Math' then return inline.mathtype == 'DisplayMath' end
  if inline.t == 'Span' then
    for _, child in ipairs(inline.content) do
      if contains_display(child) then return true end
    end
  end
  return false
end

local function display_source(inline)
  if inline.t == 'Math' and inline.mathtype == 'DisplayMath' then return inline.text end
  if inline.t == 'Span' then
    for _, child in ipairs(inline.content) do
      local source = display_source(child)
      if source then return source end
    end
  end
end

local function split_html_displays(block)
  if not FORMAT:match('html') then return nil end
  local found = false
  for _, inline in ipairs(block.content) do
    if contains_display(inline) then found = true; break end
  end
  if not found then return nil end
  local result, prose = pandoc.List(), pandoc.Inlines({})
  local function flush()
    while #prose > 0 and (prose[1].t == 'Space' or prose[1].t == 'SoftBreak') do prose:remove(1) end
    while #prose > 0 and (prose[#prose].t == 'Space' or prose[#prose].t == 'SoftBreak') do prose:remove(#prose) end
    if #prose > 0 then
      result:insert(block.t == 'Plain' and pandoc.Plain(prose) or pandoc.Para(prose))
    end
    prose = pandoc.Inlines({})
  end
  for _, inline in ipairs(block.content) do
    if contains_display(inline) then
      flush()
      result:insert(pandoc.Div({pandoc.Plain({inline})}, pandoc.Attr('', {'display-equation'}, {['data-latex'] = display_source(inline) or ''})))
    else prose:insert(inline) end
  end
  flush()
  return result
end

return {
  {Para = split_html_displays, Plain = split_html_displays},
  {Blocks = compact_equation_paragraphs},
  {Table = Table}
}
