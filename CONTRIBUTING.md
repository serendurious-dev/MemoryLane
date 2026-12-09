# Contributing

Thank you for wanting to bring something to the shop. 🏮

## The one rule

**Every ending stays kind.** Even a repair that goes badly ends with a customer who is a little disappointed, never angry. Nothing in the shop should punish the player.

## Adding a story

Stories don't need any new code. Open `game_data.json` and add one to the `"stories"` list. A story has:
- an `id`, the `object` it belongs to, the customer's `culture` and a `title`
- a `customer` with `name`, `age`, `about` and a `look` (`hair`: short, long, bun or beanie; `skin`: fair, light, medium or brown)
- a `wish` (one sentence: what they really want done) and the `story` lines they say at the counter
- 3 `damages`, each with a `part`, a `problem` and 3 `choices` (`text`, `tools`, `points`: 30, 15 or 0)
- a `finishing_touch` with 2 choices (10 or 0 points)
- 5 `endings`: overjoyed, moved, content, so_so and disappointed

Keep the language everyday and clear. Hide the clue for what they really wish for inside their story, not in the choices.

## Adding a tool

Add it to the `"tools"` list with an `id`, a `name`, a `group` (Gluing, Sewing, Cleaning, Mechanical or Finishing), a short `description` and a starting `stock`. Then use its `id` in a choice's `tools` list.

## How to contribute

1. Fork the repository and create a branch: `git checkout -b my-story`
2. Keep the existing style: simple classes, plain names, and a short comment wherever something isn't obvious.
3. Play your story all the way through and check every ending.
4. Open a pull request that says what you added.

## Reporting a problem

Open an issue with:
- what you expected, and what happened instead
- your OS, Python version and pygame version (`python -m pygame.version`)
- the error message, if there was one
