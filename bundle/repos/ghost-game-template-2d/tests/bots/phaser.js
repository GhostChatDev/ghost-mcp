// A simple playtest bot for phaser/ (Coin Catch): move the basket under the lowest coin, with the arrow keys.
export default function bot(game, key) {
  const lowest = game.coinList.reduce((a, c) => (!a || c.y > a.y ? c : a), null);
  const x = game.player.x, want = lowest ? lowest.x : game.size.w / 2;
  key("ArrowRight", want > x + 12);
  key("ArrowLeft", want < x - 12);
}
