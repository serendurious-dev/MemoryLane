# Memory Lane

> *Not everything should be fixed like new. Sometimes the crack is the memory.*

**License:** MIT (code) · music by its original artist (see [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES.md))

A cozy story game about a small repair shop called **The Little Lantern**, on a street called Memory Lane. People walk in with broken things: a grandmother's quilt, a harmonium, a letter, a teddy bear that has been through a lot. Every object carries a memory. You listen to their story, look closely at what is broken, and choose how to mend it. Some customers want it perfect again. Others want the crack kept, filled with gold, because the crack is the part they remember.

Made by **Prodipta Acharjee** ([@serendurious-dev](https://github.com/serendurious-dev)).

---

## Why I built it

Last winter my grandmother passed away. I was in Korea, so I watched her last rites on a video call, on a small phone screen, far away from everyone. After that, I kept thinking about the things she left behind: an old kantha quilt, things she touched every day. They weren't worth much to anyone else, but to me they were her. The first story I wrote for this game, Tithi and her grandmother's quilt, comes from that.

I've always been someone who keeps things. Old letters, little objects, things that would look like nothing to anyone else. When something like that breaks, it never feels like just an object breaking. That's why I love the idea behind kintsugi: you don't have to hide where something broke. Sometimes the crack is the part you want to remember.

I also didn't want this to be only my story. Living in Korea, I meet people from so many different countries, and every one of them is holding on to something too. If I only wrote about my own culture, the shop would feel small and empty. So the customers are Bengali, Korean, Thai and English, people from the places that are part of my life, and each of them walks in with one small, real kind of love.

I wanted the game to feel gentle. No one shouts at you, nothing is a failure, and even the saddest ending is kind. You just listen, and then you mend.

**Listen first. Then mend.**

## What it does

- **A shop you can walk around:** you are the owner. Walk between the workbench, the counter and the Memory Shelf with the arrow keys, and press **E** to use things.
- **24 stories from 24 customers:** 12 objects, 2 stories each. People walk in, stand at the counter and tell you their story in speech bubbles, one line at a time.
- **Look closely:** at the workbench, find each damaged part yourself by clicking the little glints on the object.
- **Choose how to mend it:** each damaged part has 3 ways to fix it, and there is a finishing touch at the end. The clues for what they really wish for are hidden in their story.
- **5 gentle endings:** Overjoyed, Moved, Content, So-so or A little disappointed. Every ending has its own words from the customer, and even the lowest is kind.
- **22 tools and materials in 5 groups:** gluing, sewing, cleaning, mechanical and finishing, from kantha thread to gold lacquer. Tools run out, and you buy more with the coins customers pay you. If you can't afford them, the shop next door lends you some.
- **Customers come back:** sometimes someone who wasn't fully happy returns to let you try again.
- **The Memory Shelf:** every mended object stands on the shelf, with its best result and how many of its 5 endings you've found. Click one to mend it again.
- **The lantern:** the lantern in the window lights up just before someone walks in, and glows a little warmer with every memory kept. Once every story has been heard, the whole shop glows softly.
- **The Shop Ledger:** charts of your history: objects mended, how customers felt, the score of every repair, and how often you mended things the way they wished.
- **A shop that feels alive:** a cat sleeps on the stool, tea steams on the bench, dust floats in the lamp light, the clock shows your real time, and people breathe and blink while they talk.
- **Your progress is saved** when you leave, so the shop picks up where you left off.

## Look

| The Little Lantern | Looking closely |
|---|---|
| ![A customer telling their story at the counter](docs/screenshots/shop.png) | ![Finding the damaged parts at the workbench](docs/screenshots/inspect.png) |

| Choosing how to mend it | How it ended |
|---|---|
| ![The workbench with three repair choices](docs/screenshots/workbench.png) | ![The customer's reaction](docs/screenshots/reaction.png) |

| The Memory Shelf | The Shop Ledger |
|---|---|
| ![The Memory Shelf full of mended objects](docs/screenshots/memory-shelf.png) | ![Charts of every repair](docs/screenshots/ledger.png) |

## Getting started

You need **Python 3.9+**.

```bash
git clone https://github.com/serendurious-dev/MemoryLane.git
cd MemoryLane
pip install -r requirements.txt
python main.py
```

The background music is "Lofi Vinyl Teapot" by ornave. To use your own instead, replace `music.mp3` with any `.mp3` of the same name. The game works perfectly without it.

## Controls

| Key | What it does |
|---|---|
| **← → or A / D** | Walk around the shop |
| **E** | Use what you're standing next to: the workbench, the ledger on the counter, or the Memory Shelf |
| **Space, Enter or click** | Listen to the next line |
| **Mouse** | Click the glints to find damage, and click a choice |
| **1, 2, 3** | Pick a choice without the mouse |
| **M** | Music on or off |
| **Esc** | Step outside to the street (your progress is saved) |

## How it works

The game is one Python file, `main.py`, and one data file, `game_data.json`. All the stories, objects, tools and reactions live in the JSON file, so adding a new story or a new tool doesn't need any new code.

`main.py` is split into five parts:
1. **Objects and tools:** an `Item` class with 6 kinds of objects (fabric, mechanical, paper, wood, ceramic, metal), and a `Tool` class with 5 groups. Each kind draws itself and gives its own care tip.
2. **Customers, stories and the shop:** `Story`, `Customer`, the `Inventory` toolbox and the `Shop`, which holds everything together.
3. **Save and load:** progress goes to `save/progress.json`, and every repair is written to `save/repairs.csv`.
4. **The pygame screens:** the shop, the people, the workbench and the main loop.
5. **The Shop Ledger:** pandas reads the CSV and matplotlib draws the charts.

A few things I'm proud of:
- **Stories come from a generator** that only gives you ones you haven't seen yet, and the speech bubbles type themselves out with another small generator.
- **A decorator writes the ledger:** `@log_repair` wraps every repair and adds a row to the CSV, so the repair code itself stays clean.
- **The chime has no sound file:** it's a sine wave made with numpy that fades out like a bell.
- **Nothing in the shop is perfectly even:** the floorboards, the wall boards and the string lights use their own seeded random, so the room looks hand-made but is the same every time.

There's a full walkthrough in [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Project structure

```
MemoryLane/
├── main.py                   # the whole game
├── game_data.json            # stories, objects, tools and reactions
├── music.mp3                 # background music (Lofi Vinyl Teapot by ornave)
├── requirements.txt
├── save/                     # made by the game: progress.json, repairs.csv, ledger.png
├── docs/
│   ├── HOW_IT_WORKS.md       # walkthrough of every part
│   └── screenshots/
├── CHANGELOG.md
├── CONTRIBUTING.md
├── THIRD_PARTY_NOTICES.md
└── LICENSE
```

## Contributing

New stories are the best gift for this shop. See [CONTRIBUTING.md](CONTRIBUTING.md) for how a story is written. The one rule is that every ending stays kind.

## License

The code is released under the [MIT License](LICENSE). The background music belongs to its original artist and is used under its own license. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Roadmap

- **v1.0:** the walk-around shop, 24 stories, inspecting and mending, 5 endings, the Memory Shelf, the lantern, the Shop Ledger, coins and returning customers
- **Someday:** more stories for every object, a drawing for each object, seasons outside the window, and letters customers send you after they leave

---

If you're holding on to something that broke, I hope you keep it. The crack is part of the story. 🏮
