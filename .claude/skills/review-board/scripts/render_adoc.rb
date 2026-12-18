# Render part of an AsciiDoc file to HTML blocks for the review board, remembering which source lines each block came from.
# Used by render_adoc.py; run with Asciidoctor's own Ruby. Reads a file, never executes anything from it
# (safe mode :secure: no include::, no scripts, no file access).
#   ruby render_adoc.rb <file.adoc> <from-line> <to-line> <max-chars>
require "asciidoctor"
require "json"

file, from, to, max = ARGV[0], ARGV[1].to_i, ARGV[2].to_i, (ARGV[3] || "60000").to_i
text = File.read(file, encoding: "UTF-8")
total = text.lines.size
doc = Asciidoctor.load(text, safe: :secure, sourcemap: true,
                       attributes: { "table-caption" => false, "figure-caption" => false, "icons" => nil, "sectnums" => false })

leaves = []
walk = lambda do |blocks|
  blocks.each do |b|
    if b.context == :section
      leaves << { l0: b.source_location&.lineno, html: "<h#{[b.level + 1, 6].min}>#{b.title}</h#{[b.level + 1, 6].min}>" }
      walk.call(b.blocks)
    elsif b.context == :table
      html = b.convert.to_s
      rows = b.rows.head + b.rows.foot + b.rows.body   # same order as the <tr> elements Asciidoctor writes
      starts = rows.map { |r| r.map { |c| c.source_location&.lineno }.compact.min }
      end_line = b.source_location ? b.source_location.lineno : 1
      if !rows.empty? && starts.none?(&:nil?) && html.scan("<tr>").size == rows.size   # no nested tables
        i = -1
        html = html.gsub("<tr>") do
          i += 1
          l1 = starts[i + 1] ? starts[i + 1] - 1 : nil
          "<tr data-l0=\"#{starts[i]}\"#{l1 ? " data-l1=\"#{l1}\"" : ""}>"
        end
      end
      leaves << { l0: b.source_location&.lineno, html: html }
    else
      leaves << { l0: b.source_location&.lineno, html: b.convert.to_s }
    end
  end
end
if doc.header? && doc.doctitle
  hl = text.lines.index { |l| l.start_with?("= ") }
  leaves << { l0: (hl ? hl + 1 : 1), html: "<h1>#{doc.doctitle}</h1>" }
end
walk.call(doc.blocks)

# A block without a line number (generated) rides with the block before it.
last = 1
leaves.each { |l| l[:l0] ||= last; last = l[:l0] }
leaves = leaves.each_with_index.sort_by { |l, i| [l[:l0], i] }.map(&:first)
leaves.each_with_index { |l, i| l[:l1] = (leaves[i + 1] ? [leaves[i + 1][:l0] - 1, l[:l0]].max : total) }

pick = leaves.select { |l| l[:l1] >= from && l[:l0] <= to }
used = 0
out = []
emitted = []
truncated = false
pick.each do |l|
  h = l[:html].gsub(/<img\b[^>]*>/) { |tag| alt = tag[/alt="([^"]*)"/, 1]; "<span class=\"imgph\">[picture#{alt && !alt.empty? ? ": #{alt}" : ""}]</span>" }
  next if h.gsub(%r{<[^>]+>}, "").strip.empty? && h !~ /imgph/
  if used + h.size > max
    truncated = true
    break
  end
  used += h.size
  emitted << l
  out << "<div class=\"blk\" data-l0=\"#{l[:l0]}\" data-l1=\"#{l[:l1]}\">#{h}</div>"
end
puts JSON.generate({ "html" => out.join("\n"), "l0" => emitted.first && emitted.first[:l0], "l1" => emitted.last && emitted.last[:l1],
                     "blocks" => out.size, "truncated" => truncated, "asciidoctor" => Asciidoctor::VERSION })
