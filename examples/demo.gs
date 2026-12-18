// demo.gs - a single GlyphScript scene: framed starfield, planet, moon, title.
canvas 48 24
background " "

rect 0 0 48 1 "*"
rect 0 23 48 1 "*"
rect 0 0 1 24 "*"
rect 47 0 1 24 "*"
rect 2 2 1 1 "*"
rect 44 3 1 1 "*"
rect 41 12 1 1 "*"
rect 5 16 1 1 "*"
rect 39 2 1 1 "*"
rect 10 20 1 1 "*"

circle 24 7 11 "."
circle 24 7 7 "#"
circle 36 3 2 "O"

text "GLYPHSCRIPT" 3 18 "3x5"

render ascii