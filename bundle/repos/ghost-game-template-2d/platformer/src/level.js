// The level, one character per 32 px tile. Edit it as text; the checks (tests/genre.check.mjs) prove a bot can still
// finish it, so a jump that became impossible fails the check instead of reaching a player.
//   #  solid ground          ^  spikes (lose a life)     o  coin
//   P  start                 C  checkpoint                F  goal flag
//   e  walker enemy (stomp it from above, touching its side costs a life)
// Reach: a jump clears 3 tiles up or 5 tiles across. Keep every row the same length and the outer walls solid.
export const TILE = 32;
export const LEVEL = [
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                                                                              #",
  "#                                     oooo                                   oooooo            #",
  "#           oo    ooo                 ####          oooo                                       #",
  "#     ooo                                      ##                           #######            #",
  "#           ##                ooooo            ##                          ########            #",
  "# P         ##          ^^      e           C  ##           ^^^     e e   #########        F   #",
  "##################   ###############################    ##############################  ########",
  "##################   ###############################    ##############################  ########",
];
