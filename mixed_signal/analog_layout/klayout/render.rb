# Render a GDS to PNG, headless, with the PDK's own layer properties.
#
#   klayout -z -rd input=X.gds -rd out=X.png [-rd hide=21/0,...] -r render.rb
#
# -z, not -b: batch mode has no main window and LayoutView cannot be
# created without one. QT_QPA_PLATFORM=offscreen is what keeps -z from
# needing a display.
#
# hide: comma-separated layer/datatype pairs left out of the picture only
# (e.g. 21/0, the n-well, whose hatch covers the PMOS rows). The GDS is
# not touched.
#
# Every render: the PR boundary (PR_bndry 0/0) is a rectangle over the
# whole cell, and the PDK's .lyp gives it a yellow hatch that hides the
# wiring. It is drawn as a thin grey frame (outline only), as
# top_placement/analog_macro.py does for the macro. Grid and crosshair off.

mw = RBA::Application.instance.main_window
mw.load_layout($input, 0)
lv = mw.current_view

lyp = "/foss/pdks/gf180mcuD/libs.tech/klayout/tech/gf180mcu.lyp"
lv.load_layer_props(lyp) if File.exist?(lyp)

FRAME = ["0/0"]
hide = ($hide || "").split(",").map(&:strip).reject(&:empty?)
it = lv.begin_layers
until it.at_end?
  lp = it.current
  key = "#{lp.source_layer}/#{lp.source_datatype}"
  if hide.include?(key)
    n = lp.dup
    n.visible = false
    lv.set_layer_properties(it, n)
  elsif FRAME.include?(key)
    n = lp.dup
    n.dither_pattern = 1        # hollow: no fill, frame only
    n.frame_color = 0x909090
    n.width = 1
    lv.set_layer_properties(it, n)
  end
  it.next
end
lv.set_config("grid-visible", "false")
lv.set_config("crosshair-cursor-enabled", "false")
mw.set_config("crosshair-cursor-enabled", "false") rescue nil

lv.max_hier
lv.zoom_fit
lv.save_image($out, ($width || 1600).to_i, ($height || 1000).to_i)
puts "RENDERED #{$out}"
