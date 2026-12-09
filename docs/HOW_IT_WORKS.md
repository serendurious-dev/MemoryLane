# How Memory Lane works

This walks through the whole game, one part at a time. The game is `main.py` (the code) and `game_data.json` (the content).

## The big picture

The content lives in `game_data.json`, in four sections: `reactions`, `tools`, `items` and `stories`. The code reads one section at a time:

```python
def read_data(section):
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)[section]
```

Because the stories are data, adding a story, an object or a tool never needs new code.

`main.py` has five parts:

| Part | What it holds |
|---|---|
| 1. Objects and tools | `Item` and its 6 kinds, `Tool` and its 5 groups, the `Inventory` toolbox |
| 2. Customers, stories and the shop | `Customer`, `Story`, the story generator, scoring, `@log_repair`, `Shop` |
| 3. Save and load | `Shop.save_game()` and `Shop.load_game()` |
| 4. The pygame screens | the room, the people, the workbench, the `Game` class and the main loop |
| 5. The Shop Ledger | the chime, the music and the pandas + matplotlib chart |

## Part 1: objects and tools

**Items.** `Item` stores an id, a name and a description. Six child classes inherit from it: `FabricItem`, `MechanicalItem`, `PaperItem`, `WoodItem`, `CeramicItem` and `MetalItem`. Each one **overrides** two methods:
- `care_tip()` gives advice for that material, shown after a repair.
- `draw()` draws a small picture of that kind of object.

The game calls `item.care_tip()` and `item.draw()` without checking which kind it is. Python runs the right version for each object. That's **polymorphism**.

`ITEM_CLASSES` is a dictionary from the class name written in the JSON (`"FabricItem"`) to the real class, so `load_items()` can build the right kind of object.

**Tools.** `Tool` has five children: `GluingTool`, `SewingTool`, `CleaningTool`, `MechanicalTool` and `FinishingTool`. Each overrides `action()`, the line you read while you work ("You take the needle and thread and sew, one small stitch at a time.").

The stock is **encapsulated**: it's stored as `_stock`, read through a `@property`, and changed only by `use()`, `refill()` or the setter. The setter checks that the number is a whole number, 0 or more, so a broken save file can't put nonsense into the game. `use()` raises `NotEnoughMaterials` when a tool has run out.

**Inventory.** The toolbox. It holds every tool in a dictionary (tool id → `Tool`), and can:
- `check(picked_choices)`: count how many of each tool the choices need, and raise `NotEnoughMaterials` before anything is used up
- `use_for(choice)`: use one of every tool a choice needs
- `stock_counts()` and `load_counts()`: turn the stock into a dictionary for the save file, and back

## Part 2: customers, stories and the shop

**Story and Customer.** A `Story` is built from one entry in the JSON. It holds a `Customer` (name, age, a short description and their look), the wish, the lines they say, 3 damaged parts, a finishing touch and 5 endings. `shuffled_choices()` shuffles the 3 choices, because the best one is always written first in the JSON.

Two stories are linked: when one is mended first, the other customer has an extra line to say (`lines_to_show()`).

**Two generators.**
- `story_queue()` shuffles the stories you haven't seen and `yield`s them one at a time. The seen ids are a **set**, so checking `story_id not in seen_ids` is fast.
- `typewriter()` yields the text two letters longer each time. Every frame the game calls `next(self.typing, self.shown_text)`. The default value means it keeps the full line once typing ends, instead of raising `StopIteration`.

**Scoring.**
- Each of the 3 parts is worth 30 (what they wished), 15 or 0 points. The finishing touch is worth 10 or 0. That makes 100 at most.
- `reaction_for()` goes through the reactions from the highest `min_score` down and returns the first that fits: Overjoyed 80+, Moved 60+, Content 40+, So-so 20+, A little disappointed below that.
- `payment_for()` pays `score // 5` coins.

**The decorator.** `@log_repair` wraps `Shop.repair()`. After every repair it prints a line and adds a row to `save/repairs.csv`, with how many of the 3 parts were mended the way the customer wished. The repair code doesn't need to know the ledger exists.

**Shop.** The `Shop` holds everything together (**composition**): the items, the `Inventory`, the stories, the reactions, the seen ids, the Memory Shelf, the lantern and the coins.
- `repair()` checks the tools, uses them up, adds up the score, picks the reaction and ending, pays the coins and updates the shelf.
- The lantern grows only the first time a story reaches 60 or more, so replaying a story can't make it glow forever.
- `order_more()` refills a tool for 10 coins. Without enough coins, the shop next door lends it, so the game never gets stuck.
- `returning_customer()` sometimes (25%) brings back someone whose best score was under 80. Once every story has been heard, it always does.
- `shelf_sorted()` uses `sorted()` with a **lambda** key, and `perfect_repairs()` uses `filter()` with a lambda.

## Part 3: save and load

`save_game()` writes `save/progress.json`. JSON has no sets, so the seen ids and the endings found are turned into sorted lists, and turned back into sets when loading.

`load_game()` uses try/except. A damaged file (bad JSON, a missing key, a wrong type, a bad stock number) raises the game's own `SaveFileError`, and the game starts fresh with a message instead of crashing. After loading, a new `story_queue` is made so the stories you've already seen don't come back.

## Part 4: the pygame screens

**Screens.** The `Game` class has five screens: `title`, `shop`, `bench`, `shelf` and `ledger`. `go_to()` switches screens and makes that screen's buttons.

**A visit, step by step.** In the shop, `phase` says what's happening:

`empty` → `arriving` → `talking` → `waiting` → (workbench) → `returning` → `reacting` → `leaving` → `empty`

When every story is done and everyone is happy, the phase becomes `closed`.

**People.** `Character` draws a person from simple shapes with adult proportions: legs, shoes, sleeves, a body, a neck, a head, hair and a face. `walk_to()` sets a target, and `update()` takes a step towards it. When standing still, the body rises and falls slowly with `math.sin` (breathing), and every 4 seconds they blink. `Owner` **inherits** from `Character`, adds walking with the arrow keys, and calls `super().draw()` before drawing the apron. Each customer's hair and skin come from `look` in the JSON. Their clothes are picked from the letters of their story id, so they look the same every visit.

**The workbench.**
1. **Inspect:** the 3 damaged parts hide at fixed spots on the object (`DAMAGE_SPOTS`). A click within 30 pixels of a spot (`math.dist`) finds that part and gives it a gold ring and a label.
2. **Mend:** for each part you pick 1 of 3 choices, then the finishing touch. `pick_choice()` checks the tools in a loop. If one has run out, it orders more and checks again, because a choice can need two tools.
3. After the finishing touch, the customer walks back to the counter and reacts.

**The room.** `make_shop_room()` draws the whole shop once into a Surface, which is copied to the screen every frame. It uses `random.Random(3)`, its own random with a fixed seed, so the boards and lights are uneven but the same every time. `draw_shadow()` puts a soft oval under things, and `draw_vignette()` darkens the corners with `BLEND_RGB_MULT`. `draw_glow()` adds light with `BLEND_RGB_ADD`.

Only the moving things are drawn every frame in `draw_moving_things()`: the clock hands (your real time, from `time.localtime()`), the pendulum, the breathing cat, the steam and the dust.

**The lantern.** It's lit when someone is in the shop or about to walk in. Its glow gets bigger with every memory kept, and once all 24 stories are heard, a soft glow fills the whole room.

**The main loop.** `run()` repeats 60 times per second: **events, then update, then draw**, then `pygame.display.flip()`. When the window closes, the game saves.

## Part 5: sound and the Shop Ledger

**The chime.** `make_chime()` builds a bell with numpy: two sine waves (660 Hz and 990 Hz) multiplied by `np.exp(-3 * moments)` so it fades out. If the speakers are stereo, `np.column_stack` gives it a left and a right channel.

**The music.** `start_music()` loads `music.mp3` with `pygame.mixer.music` and loops it with `loops=-1`. If the file is missing, it returns `False` and the game carries on quietly. **M** sets the volume to 0 or back.

**The ledger.** `make_ledger_chart()` reads `save/repairs.csv` with **pandas**:
- `map()` turns object ids into names, and `value_counts()` counts the objects mended
- `value_counts().reindex()` counts the reactions in the right order
- the scores are plotted with their `mean()` as a dashed line
- a pie compares "their way" with "another way"

**matplotlib** draws the 4 charts with the `Agg` backend (into a file, not a window) and saves `save/ledger.png`, which pygame shows on the ledger screen. A damaged or old CSV raises `SaveFileError`, and the game shows a message instead of crashing.
