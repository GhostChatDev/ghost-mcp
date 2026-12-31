# Fair cards: 10, 11, 12, 14, 15, 16

Code: `scripts/tricks_fair.gd` (card 12 is in `tricks_hit.gd`). A step is 1/60 second.
More: [combat-design](../../../3-ideas-places-and-release/combat-design/SKILL.md).

## 10. Invincibility frames

- **Idea:** a short safe time after being hit.
- **Build:** ignore damage while `in_iframes(steps_since_hit)` (60 steps). Blink the hero.
- **Example:** spikes cost one heart, not three.
- **Common mistake:** safe with no blink, so the player cannot tell.
- **Numbers:** 60 steps: raise if one hit still becomes two; lower if players walk through danger.
- **Check:** two hits 10 steps apart cost one.

## 11. Bullet magnetism

- **Idea:** a near miss gets a small correction.
- **Build:** `assist_aim(aim, target_angle)` in radians. Only within 20 degrees, never more than 6.
- **Example:** a shot bends a little onto a flying foe.
- **Common mistake:** so strong that the game aims for you.
- **Numbers:** 20 degrees: raise if near misses still miss; lower if wild shots hit. 6 degrees: raise if the help is too weak to matter; lower if the bend is visible.
- **Check:** aim 45 degrees off. It must miss.

## 12. Last-chance health

- **Idea:** a killing blow leaves 1 HP, once per fight.
- **Build:** `hp = mercy_hp(hp, damage, mercy_used)`. Set `mercy_used` when it saved you; clear it each fight.
- **Example:** the screen flashes, the heart holds at 1.
- **Common mistake:** saving every time, so nobody can lose.
- **Numbers:** 1 HP, once per fight: raise the count only in an easy mode; lower to none if nobody ever loses.
- **Check:** the second killing blow ends it.

## 14. Attack slots

- **Idea:** 2 foes attack, the rest circle and wait.
- **Build:** `attackers = claim_attack_slot(attackers, foe_id)`. Attack only if the id is in the list. Remove it after.
- **Example:** six around you, two swinging.
- **Common mistake:** never freeing the slot of a beaten foe.
- **Numbers:** 2 attackers: raise if the crowd feels harmless; lower to 1 if hits come from all sides at once.
- **Check:** kill an attacker. Another steps in.

## 15. Offscreen attacks

- **Idea:** what you cannot see waits.
- **Build:** start an attack only if `may_attack(foe.global_position, view_rect)`.
- **Example:** an archer walks into view, then draws.
- **Common mistake:** freezing shots already flying.
- **Numbers:** View edge margin: raise it (allow only well inside the view) if shots still surprise; lower it if foes at the edge stand idle.
- **Check:** stand with a foe just outside the view.

## 16. Pickup magnetism

- **Idea:** near coins fly to you.
- **Build:** each step `coin = pull_coin(coin, hero)`: radius 64 px, 6 px a step.
- **Example:** run past and the row curves in.
- **Common mistake:** slower than the hero, so coins trail forever.
- **Numbers:** Radius 64 px: raise if players go back for coins; lower if coins leave before the player chose them. Speed 6 px a step: raise if coins trail behind; lower if they vanish before being seen.
- **Check:** run past at full speed. All inside the radius arrive.
