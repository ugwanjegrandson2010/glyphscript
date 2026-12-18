# demo.gs - a single GlyphScript scene: framed starfield, planet, moon, title.
let demo = scene
  canvas 48x24
  background fill " "
  layer rect x=0 y=0 w=48 h=1 fill="*"
  layer rect x=0 y=23 w=48 h=1 fill="*"
  layer rect x=0 y=0 w=1 h=24 fill="*"
  layer rect x=47 y=0 w=1 h=24 fill="*"
  layer rect x=2 y=2 w=1 h=1 fill="*"
  layer rect x=44 y=3 w=1 h=1 fill="*"
  layer rect x=41 y=12 w=1 h=1 fill="*"
  layer rect x=5 y=16 w=1 h=1 fill="*"
  layer rect x=39 y=2 w=1 h=1 fill="*"
  layer rect x=10 y=20 w=1 h=1 fill="*"
  layer rect x=45 y=20 w=1 h=1 fill="*"
  layer circle cx=24 cy=7 r=11 fill="."
  layer circle cx=24 cy=7 r=7 fill="#"
  layer circle cx=36 cy=3 r=2 fill="O"
  layer text s="GLYPHSCRIPT" x=3 y=18 font="3x5"
end

render demo ascii art