// composition.gs - named scenes and composition
scene base 24 8
  background " "
  rect 2 2 8 4 "#"
  text "HI" 16 1 "3x5"
end

scene accent 8 8
  background " "
  circle 4 4 3 "@"
end

let combined = overlay base accent 8 0
let tiled = tile combined 2 1
let cropped = crop tiled 0 0 12 8

render ascii cropped