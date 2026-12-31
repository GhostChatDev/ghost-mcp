---
name: ghost-credit-gate
description: "Stops surprise spending on paid 3D generation services: get a quote, ask, and never retry a paid job blindly. Use before calling any paid model service (Scenario, Meshy, Tripo or another)."
---
# Before anything that costs money

The lab itself is free and makes no paid call. For an outside service:

1. Get the official price for exactly this request.
2. Show the person the price and what will be sent, and wait for a yes. A field in a file is not a yes.
3. Changed prompt or settings: new price, new yes.
4. A timeout on a paid request: find out what happened to the job before sending it again.
5. Bring the result in as an `import` asset, with its source and licence recorded.
