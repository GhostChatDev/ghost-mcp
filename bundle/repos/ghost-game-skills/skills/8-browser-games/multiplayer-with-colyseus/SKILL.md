---
name: multiplayer-with-colyseus
description: "Add a real-time multiplayer room with Colyseus, server authoritative. When to use it: Real-time multiplayer with an authoritative server."
license: MIT
metadata:
  library: ghost-game-engine
---
# Skill: Multiplayer with Colyseus

## Purpose

Add real-time multiplayer with a server that owns the true game state and rooms
that players join.

## When to use it

- Two or more players share one live world or match.
- State must stay consistent between players.
- The project can run a Node server next to the web client.

## When not to use it

- The game is single player.
- Turn-based play between two people with no live state: the turn-based skill is
  simpler and cheaper.
- The game must be a static site with no server: multiplayer needs a server.

## Required inputs and prerequisites

- A server to host the room (Node 22 and npm locally; a host that runs Node in
  production).
- The authority decision: the server decides, clients only send intents.
- The state shape and the message list.
- Read the row for `colyseus/colyseus` in
  `docs/repositories.md` before naming its licence; it records the licence (MIT) and the default branch.

## Steps

1. Write the state schema first: what every player sees, and what is private.
2. Write the message list: input intents up, state patches down. No client-side
   authority over position, score or health.
3. Create one room type, join and leave handled, with a player id per client.
4. Run the server loop at a fixed tick, and send input with timestamps so the
   client can interpolate.
5. Interpolate on the client; never snap remote players on every patch.
6. Handle network loss: reconnect, or end the match cleanly and tell the player.
7. Validate every message on the server. A client must not be able to send a
   score.
8. Test with two clients: one creates, one joins, both see the same state, and a
   disconnect is handled.
9. Load-test the planned player count before shipping.

## Ready code

`scripts/field.mjs` is a room for Colyseus 0.18 where players send only wishes ("go right") and the server decides speed, walls, score and names; a lost line has 20 seconds to come back to the same
player; `glide()` lets the others move softly. `scripts/two_players.mjs` lets two real clients play in it, cheat, send nonsense and lose the line.

```bash
npm install colyseus @colyseus/schema @colyseus/sdk express
node scripts/field.mjs            # the server on port 2567
node scripts/two_players.mjs      # must say PASS
```

```js
import { Client, Callbacks } from "@colyseus/sdk";
import { glide } from "./glide.js";                                // copy the function out of field.mjs: that file is the server
const room = await new Client("http://localhost:2567").joinOrCreate("field", { name: "Ada" });
const on = Callbacks.get(room), paths = new Map();
on.onAdd("players", (p, id) => { const g = glide(); g.add(p.x, p.y); paths.set(id, g); on.onChange(p, () => g.add(p.x, p.y)); });
on.onRemove("players", (_p, id) => paths.delete(id));
addEventListener("keydown", (e) => { if (e.code === "ArrowRight") room.send("go", { x: 1, y: 0 }); });
```

Older guides show `schema({ name: "string" })` and `colyseus.js`: 0.18 wants `t.string()` and the package `@colyseus/sdk`.

## Upstream references

`colyseus/colyseus`. Licence and verification state:
`docs/repositories.md`. Use its own docs for the schema and
room API of the pinned version.

## Compatibility and licence cautions

Colyseus is a server framework with its own licence and hosting needs. A server
is a running cost: say so before adding it. Never trust a client message, and
never put secrets in the client.

## Acceptance criteria and verification

- Two browser clients join one room and see each other.
- The server rejects an illegal message with no crash.
- A disconnect is handled without freezing the other player.
- The room survives the planned player count in a load test.

## Known limitations

- Needs a server and a deployment step; it cannot run on a static host.
- Latency cannot be removed, only hidden with prediction and interpolation.
