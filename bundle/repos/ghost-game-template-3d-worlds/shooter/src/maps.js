// The maps, as text: one character per 2 m cell, north at the top. The player starts facing north.
//   #  wall (3.2 m)          c  crate (1.2 m: blocks walking, people can see and shoot over it)
//   .  floor                 D  door (opens by itself when someone is near)   L  locked door (opens after the switch)
//   K  Kestrel spawn (your team, rounds)        X  Ashen spawn (rounds)        O  the data core (rounds)
//   P  your start (mission, range)  e  Ashen guard (mission)  s  switch  E  exit  h  health  a  ammo  t  target (range)
// Every map is closed by walls, and tests/genre.check.mjs checks that every marker can be reached.
export const CELL = 2;

export const MAPS = {
  // Rounds: two teams of three, first to 3 rounds. Win a round by taking out the other team or holding the core.
  rounds: [
    "#######################",
    "#....#....XXX....#....#",
    "#....#....XXX....#.cc.#",
    "#..c.#...........#....#",
    "#..c....##.####.......#",
    "#........#...#....c...#",
    "####..c..#...#....#####",
    "#......c.........c....#",
    "#.cc.....#.O.#.....cc.#",
    "#....c.........c......#",
    "#####....#...#..c..####",
    "#...c....#...#........#",
    "#.......####.##....c..#",
    "#....#...........#.c..#",
    "#.cc.#....KKK....#....#",
    "#....#....KKK....#....#",
    "#######################",
  ],
  // Mission: reach the exit. The way on is locked: find the switch first. Guards wake when they see or hear you.
  mission: [
    "##########################",
    "#.......#........#......E#",
    "#.......D...e....L.......#",
    "#.....e.#..c..c..#...e...#",
    "#..s....#........#..c....#",
    "#.......#...e....#.....e.#",
    "####.####........###.#####",
    "#.......####D#####...c...#",
    "#..a....#.......h#.......#",
    "#.......D...e....#..e....#",
    "#....P..#........#.....a.#",
    "##########################",
  ],
  // Range: targets pop up for a moment; hit as many as you can. The wall straight ahead is there on purpose.
  range: [
    "#####################",
    "#...................#",
    "#..t....t...t....t..#",
    "#...................#",
    "#.......c...c.......#",
    "#.........#.........#",
    "#...t.....#.....t...#",
    "#...................#",
    "#...................#",
    "#.........P.........#",
    "#####################",
  ],
};
