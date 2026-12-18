# composition.gs
let base = scene
  canvas 24x8
  background fill " "
  layer rect x=2 y=2 w=8 h=4 fill="#"
  layer text s="HI" x=16 y=1 font="3x5"
end

let accent = scene
  canvas 8x8
  background fill " "
  layer circle cx=4 cy=4 r=3 fill="@"
end

let combined = overlay base accent 8 0
let tiled = tile combined 2 1
let cropped = crop tiled 0 0 12 8
let padded = pad cropped 32 12

render padded ascii art
