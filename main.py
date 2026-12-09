# Memory Lane: a cozy repair shop story game

import csv
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")       # for drawing charts in the image itself
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pygame

DATA_FILE = os.path.join(os.path.dirname(__file__), "game_data.json")
SAVE_FOLDER = os.path.join(os.path.dirname(__file__), "save")
PROGRESS_FILE = os.path.join(SAVE_FOLDER, "progress.json")
LEDGER_FILE = os.path.join(SAVE_FOLDER, "repairs.csv")
LEDGER_CHART = os.path.join(SAVE_FOLDER, "ledger.png")
MUSIC_FILE = os.path.join(os.path.dirname(__file__), "music.mp3")

START_COINS = 30
ORDER_COST = 10

def read_data(section):
    with open(DATA_FILE, "r", encoding= "utf-8") as file:
        return json.load(file)[section]
    
# Errors

class NotEnoughMaterials(Exception):            # raised when the player wants to use a tool that has run out
    def __init__(self, tool):
        self.tool = tool
        super().__init__(f"The {tool.name.lower()} has run out")
class SaveFileError(Exception):                 # raised when the save file is already there but can't be read (damaged or edited seperately)
    pass

# Objects

class Item:                                      # One object that a customer brings to the shop
    
    def __init__(self, item_id, name, description):
        self.item_id = item_id
        self.name = name
        self.description = description

    def care_tip(self):
        return "Handle it gently."
    
    def draw(self, surface, x, y, size):         # Drawing small picture of the object, centered (x, y), each object draws itself
        pygame.draw.rect(surface, (150, 110, 80), (x - size // 2, y - size // 3, size, size * 2 // 3), border_radius = 4)
        
class MechanicalItem(Item):
    def care_tip(self):
        return "Tiny parts might move inside. Please use tweezers and a tiny screwdriver"
    
    def draw(self, surface, x, y, size):         # wooden box with gold gear on the front
        pygame.draw.rect(surface, (120, 80, 50), (x - size // 2, y - size // 3, size, size * 2 // 3), border_radius = 4)
        pygame.draw.circle(surface, (215, 170, 80), (x, y), size // 5)
        pygame.draw.circle(surface, (120, 80, 50), (x, y), size // 12 + 1)
        
class FabricItem(Item):
    def care_tip(self):
        return "Old cloth tears easily, sew by hand and wash gently."
    def draw(self, surface, x, y, size):         # folded quilt with one bright patch and a line of stitches
        pygame.draw.rect(surface, (180, 86, 78), (x - size // 2, y - size // 4, size, size // 2), border_radius = 6)
        pygame.draw.rect(surface, (232, 190, 110), (x - size // 2, y - size // 4, size // 3, size // 2), border_radius = 6)
        pygame.draw.line(surface, (250, 235, 210), (x - size // 2 + 4, y), (x + size // 2 - 4, y), 1)
        
class PaperItem(Item):
    def care_tip(self):
        return "Paper hates water. Mend it with mulberry paper and rice paste."
    
    def draw(self, surface, x, y, size):        # envelope
        pygame.draw.rect(surface, (240, 228, 200), (x - size // 2, y - size // 3, size, size * 2 // 3))
        pygame.draw.line(surface, (170, 140, 110), (x - size // 2, y - size // 3), (x , y + 2), 2)
        pygame.draw.line(surface, (170, 140, 110), (x + size // 2, y - size // 3), (x, y + 2), 2)
        
class WoodItem(Item):
    def care_tip(self):
        return "Wood cracks along its grain, glue it and let it rest"
    def draw(self, surface, x, y, size):        # a dark wooden box with 3 pearl dots on the lid
        pygame.draw.rect(surface, (92, 58, 40), (x - size // 2, y - size // 3, size, size * 2 // 3), border_radius = 5)
        pygame.draw.line(surface, (60, 38, 28), (x - size // 2, y - size // 8), (x + size // 2, y - size // 8), 2)
        for dot in (-1, 0, 1):
            pygame.draw.circle(surface, (235, 235, 245), (x + dot * size // 5, y - size // 4), max(2, size // 16))
            
class CeramicItem(Item):
    def care_tip(self):
        return "Clay chips easily. If it holds food, only use food-safe materials."
    def draw(self, surface, x, y, size):        # round clay jar with a lid
        pygame.draw.ellipse(surface, (140, 78, 52), (x - size // 2, y - size // 3, size, size * 3 // 4))
        pygame.draw.rect(surface, (110, 60, 40), (x - size // 4, y - size // 2, size // 2, size // 6), border_radius = 3)
        
class MetalItem(Item):
    def care_tip(self):
        return "Metal rusts and tarnishes. Clean it slowly, do not scratch it."
    def draw(self, surface, x, y, size):        # a gear with teeth all around it
        for i in range(8):
            angle = i * math.pi / 4
            tooth = (x + math.cos(angle) * size * 0.4, y + math.sin(angle) * size * 0.4)
            pygame.draw.circle(surface, (170, 170, 175), tooth, size // 8)
        pygame.draw.circle(surface, (185, 185, 190), (x, y), size * 2 // 5)
        pygame.draw.circle(surface, (90, 70, 60), (x, y), size // 7)
        
# Connects the class writen in game_data.json to the real class

ITEM_CLASSES = {
    "MechanicalItem": MechanicalItem,
    "FabricItem": FabricItem,
    "PaperItem": PaperItem,
    "WoodItem": WoodItem,
    "CeramicItem": CeramicItem,
    "MetalItem": MetalItem,
}

def load_items():                               # to read the items and return a dictionary
    items = {}
    for entry in read_data("items"):
        item_class = ITEM_CLASSES[entry["class"]]
        item = item_class(entry["id"], entry["name"], entry["description"])
        items[item.item_id] = item
    return items

# Tools

class Tool:                                     # One tool on the workbench
    def __init__(self, tool_id, name, stock):
        self.tool_id = tool_id
        self.name = name
        self._stock = stock                      # the underscore- you shouldn't touch it directly, use the methods below
        
    @property
    def stock(self):
        return self._stock
    
    @stock.setter
    def stock(self, amount):                    # only used when loading a save
        if not isinstance(amount, int) or amount < 0:
            raise ValueError(f"Bad stock for {self.name}: {amount}")
        self._stock = amount
        
    def use(self):
        if self._stock <= 0:
            raise NotEnoughMaterials(self)
        self._stock -= 1
    def refill(self, amount):
        self._stock += amount
    def action(self):
        return f"You use the {self.name.lower()}."

class GluingTool(Tool):
    def action(self):
        return f"You spread a thin line of {self.name.lower()} and hold it still."
    
class SewingTool(Tool):
    def action(self):
        return f"You take the {self.name.lower()} and sew, one small stitch at a time."
class CleaningTool(Tool):
    def action(self):
        return f"You take the {self.name.lower()}, and the dust lifts away."
    
class MechanicalTool(Tool):
    def action(self):
        return f"You lean in close with the {self.name.lower()}, and something inside goes click."
    
class FinishingTool(Tool):
    def action(self):
        return f"You finish it carefully with the {self.name.lower()}."
    
# Connects the group in game_data.json to the class

TOOL_CLASSES = {
    "Gluing": GluingTool,
    "Sewing": SewingTool,
    "Cleaning": CleaningTool,
    "Mechanical": MechanicalTool,
    "Finishing": FinishingTool,
}

def load_tools():                           # read the tools and return a dictionary
    tools = {}
    for entry in read_data("tools"):
        tool_class = TOOL_CLASSES[entry["group"]]
        tool = tool_class(entry["id"], entry["name"], entry["stock"])
        tools[tool.tool_id] = tool
    return tools

class Inventory:                            # The shop's toolbox: inventory check
    def __init__(self):
        self.tools = load_tools()           # tool id -> Tool object
    def get(self, tool_id):
        return self.tools[tool_id]
    def check(self, picked_choices):        # stop before even starting, if not enough tool of these choices are available
        needed = {}                         # tool id -> how many times these choices uses it
        for choice in picked_choices:
            for tool_id in choice["tools"]:
                needed[tool_id] = needed.get(tool_id, 0) + 1
                
        for tool_id, amount in needed.items():
            if self.tools[tool_id].stock < amount:
                raise NotEnoughMaterials(self.tools[tool_id])
            
    def use_for(self, choice):              # use up one of every tool this choice needs
        for tool_id in choice["tools"]:
            self.tools[tool_id].use()
            
    def stock_counts(self):                 #for save file, how many tools are left
        return {tool_id: tool.stock for tool_id, tool in self.tools.items()}
    
    def load_counts(self, counts):
        for tool_id, amount in counts.items():
            self.tools[tool_id].stock = amount

# Customers and stories

class Customer:                             # The customer
    def __init__(self, name, age, about, look):
        self.name = name
        self.age = age
        self.about = about
        self.look = look                    # hairstyle and skin color used to draw them
        
    def __str__(self):
        return f"{self.name}, {self.age}"
    
class Story:                                # One visit~ a customer walks in with their object, whhat is broken, and how it can end
    
    def __init__(self, data):
        self.story_id = data["id"]
        self.object_id = data["object"]
        self.title = data["title"]
        person = data["customer"]
        self.customer = Customer(person["name"], person["age"], person["about"], person["look"])
        self.wish = data["wish"]
        self.lines= data["story"]
        self.linked = data.get("linked")    # the story that's linked with each other i.e Kluen and Dao
        self.damages = data["damages"]
        self.finishing_touch = data["finishing_touch"]
        self.endings= data["endings"]
        
    def lines_to_show(self, mended_ids):    # The story lines
        lines = list(self.lines)
        if self.linked and self.linked["if_mended"] in mended_ids:
            lines.append(self.linked["extra_line"])
        return lines
    
    def shuffled_choices(self, part_number):      # 3 choices for one damaged part, in random order
        choices = list(self.damages[part_number]["choices"])
        random.shuffle(choices)
        return choices
    
def load_stories():                        # Read the story and return the dictionary
    stories = {}
    for entry in read_data("stories"):
        story = Story(entry)
        stories[story.story_id] = story
    return stories

def story_queue(stories, seen_ids):         # a generator that gives one story at a time- only stories the player hasn't played yet
    unseen = [story for story in stories.values() if story.story_id not in seen_ids]
    random.shuffle(unseen)
    for story in unseen:
        yield story

def typewriter(text):                       # a generator that is used for showing someone typing
    for end in range(2, len(text) + 2, 2):
        yield text[:end]
        
def reaction_for(score, reactions):         # the reactions are sorted from the highest min_score down, so the first match wins
    for reaction in reactions:
        if score >= reaction["min_score"]:
            return reaction
        
def payment_for(score):                     # how many coins a customer pays- better repair gets paid more (0 to 20)
    return score // 5

def add_to_ledger(customer_name, object_id, score, reaction_name, best_choices):
    """Add one row to save/repairs.csv, and the shop ledger chart reads the file later"""
    os.makedirs(SAVE_FOLDER, exist_ok = True)
    is_new_file = not os.path.exists(LEDGER_FILE)
    with open(LEDGER_FILE, "a", newline= "", encoding= "utf-8") as file:
        writer = csv.writer(file)
        if is_new_file:
            writer.writerow(["customer", "object", "score", "reaction", "best_choices"])
        writer.writerow([customer_name, object_id, score, reaction_name, best_choices])
        
def log_repair(repair_function):             # a decorator- prints ledger line and write it to repairs.csv after every repair
    def wrapper(shop, story, picked_choices, finishing_choice):
        result = repair_function(shop, story, picked_choices, finishing_choice)
        score, reaction, ending = result
        print(f"[Ledger] {story.customer.name} | {story.object_id} | {score} points | {reaction['name']}")
        best_choices = len([choice for choice in picked_choices if choice["points"] == 30])
        add_to_ledger(story.customer.name, story.object_id, score, reaction["name"], best_choices)
        return result
    return wrapper

# The shop

class Shop:                                 # The little lantern that holds the toolbox, the stories, and the memory self
    def __init__(self):
        self.items = load_items()
        self.inventory = Inventory()
        self.stories = load_stories()
        self.reactions = read_data("reactions")
        self.seen_ids = set()                       # story ids that have been played
        self.shelf = {}
        self.lantern = 0                            # glows warmer with every happy customer
        self.coins = START_COINS
        self.queue = story_queue(self.stories, self.seen_ids)
        
    def next_customer(self):                        # next unseen story, or None if all stories have been played
        return next(self.queue, None)
    
    def returning_customer(self):
        """sometimes a customer who wasn't completely satisfied with your work, comes back, to let you try again"""
        not_happy = [story_id for story_id in self.shelf if self.shelf[story_id]["best"] < 80]
        all_seen = len(self.seen_ids) == len(self.stories)
        if not_happy and (all_seen or random.random() < 0.25):
            return self.stories[random.choice(not_happy)]
        return None
    
    def order_more(self, tool_id, amount = 5):                 # order more of a tool, if the shop has been paid, return false if the neighbour lent it
        self.inventory.get(tool_id).refill(amount)
        if self.coins >= ORDER_COST:
            self.coins -= ORDER_COST
            return True
        return False                                           # not enough coins, but the game never gets stuck
    
    @log_repair
    def repair(self, story, picked_choices, finishing_choice):
        """use the tools, calculate the score, and return (score, reaction, ending)"""
        self.inventory.check(picked_choices)
        score = 0
        for choice in picked_choices:
            self.inventory.use_for(choice)
            score += choice["points"]
        score += finishing_choice["points"]
        
        reaction = reaction_for(score, self.reactions)
        ending = story.endings[reaction["id"]]
        self.coins += payment_for(score)
        
        # The lantern glows warmer the first time a memory is well kept (60+ ponts)
        # If the player has already seen this story, the lantern doesn't glow again
        
        old_best = self.shelf.get(story.story_id, {"best": 0})["best"]
        if score >= 60 and old_best < 60:
            self.lantern += 1
            
        self.seen_ids.add(story.story_id)
        self.save_to_shelf(story.story_id, score, reaction["id"])
        return score, reaction, ending
    
    def save_to_shelf(self, story_id, score, reaction_id):
        if story_id not in self.shelf:
            self.shelf[story_id] = {"best": 0, "endings": set()}
        self.shelf[story_id]["best"] = max(self.shelf[story_id]["best"], score)
        self.shelf[story_id]["endings"].add(reaction_id)
        
    def shelf_sorted(self):                    # shelf entries with the best repairs first
        return sorted(self.shelf.items(), key=lambda entry: entry[1] ["best"], reverse=True)
    
    def perfect_repairs(self):                  # only the stories where the customers are overjoyed
        return list(filter(lambda story_id: "overjoyed" in self.shelf[story_id]["endings"], self.shelf))
    
    # Saving and loading
    
    def save_game(self):
        shelf_for_file = {}
        for story_id, record in self.shelf.items():
            shelf_for_file[story_id] = {"best": record["best"], "endings": sorted(record["endings"])}
            
        progress = {
            "seen_ids": sorted(self.seen_ids),
            "shelf": shelf_for_file,
            "lantern": self.lantern,
            "coins": self.coins,
            "stock": self.inventory.stock_counts(),
        }
        os.makedirs(SAVE_FOLDER, exist_ok=True)
        with open(PROGRESS_FILE, "w", encoding="utf-8") as file:
            json.dump(progress, file, indent = 2)
            
    def load_game(self):
        if not os.path.exists(PROGRESS_FILE):
            return False
        try:
            with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
                progress = json.load(file)
            self.seen_ids = set(progress["seen_ids"])
            self.shelf = {}
            for story_id, record in progress["shelf"].items():
                self.shelf[story_id] = {"best": record["best"], "endings": set(record["endings"])}
            self.lantern = progress["lantern"]
            self.coins = progress["coins"]
            self.inventory.load_counts(progress["stock"])
        except (json.JSONDecodeError, KeyError, ValueError, TypeError, AttributeError):
            raise SaveFileError("The save file is damaged, so a new game will start.")
        
        # The old queue still has every story it, so make a new one without the seen ones
        self.queue = story_queue(self.stories, self.seen_ids)
        return True
    
# The pygame screens

WIDTH = 960
HEIGHT = 720

CREAM= (250, 243, 230)
INK = (60, 45, 35)
SOFT_INK = (130, 110, 95)
GOLD = (190, 135, 50)
LIGHT = (250, 232, 200)             # Text on the dark wood and the evening sky
WARM = (255, 200, 130)                      # lamp and lantern light
BUTTON = (240, 226, 200)
BUTTON_HOVER = (255, 222, 160)

def wrap_text(text, font, max_width):           # split texts into lines so that it fits each max_width
    lines = []
    line = ""
    for word in text.split(" "):
        if line and font.size(line + word) [0] > max_width:
            lines.append(line)
            line = ""
        line += word + " "
    lines.append(line)
    return lines

def draw_wrapped(screen, text, font, color, x, y, max_width):       # draw texts on several lines and returns y under the last line
    for line in wrap_text(text, font, max_width):
        screen.blit(font.render(line, True, color), (x, y))
        y += font.get_linesize()
    return y

def draw_gradient(surface, top_color, bottom_color, rect):
    """Fill rect with color that slowly changes from topcolor to bottomcolor"""
    x, y, width, height = rect
    for i in range(height):
        t = i/height
        color = [int(top_color[c] + (bottom_color[c] - top_color[c]) * t) for c in range(3)]
        pygame.draw.line(surface, color, (x, y + i), (x + width - 1, y + i))
        
def draw_glow(surface, color, center, radius, strength = 0.5):             # soft light that gets brighter towards the mioddle, added on top
    glow = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -3):
        k = strength *  ( 1 - r / radius) ** 2
        pygame.draw.circle(glow, (int(color[0] * k), int(color[1] * k), int(color[2] * k)), (radius, radius), r)
    surface.blit(glow, (center[0] - radius, center[1] - radius), special_flags = pygame.BLEND_RGB_ADD) 
    
def draw_card(surface, rect):
    """A sheet of paper with a shadow under it. The story text is written on it."""
    x, y, width, height = rect
    pygame.draw.rect(surface, (35, 24, 20), (x + 5, y + 7, width, height), border_radius=10)
    pygame.draw.rect(surface, CREAM, rect, border_radius=10)
    pygame.draw.rect(surface, (215, 192, 160), rect, 2, border_radius=10)


def draw_shelf_things(surface, y, color):       # Little shapes of mended things standing on a shelf
    for i in range(10):
        x = 40 + i * 92
        kind = i % 4
        if kind == 0:       # jar
            pygame.draw.ellipse(surface, color, (x, y - 38, 34, 38))
            pygame.draw.rect(surface, color, (x + 9, y - 46, 16, 10))
        elif kind == 1:     # books
            for b in range(3):
                pygame.draw.rect(surface, color, (x + b * 12, y - 40 + b * 4, 10, 40 - b * 4))
        elif kind == 2:     # clock
            pygame.draw.circle(surface, color, (x + 18, y - 20), 18)
            pygame.draw.line(surface, (90, 62, 46), (x + 18, y - 20), (x + 18, y - 32), 2)
            pygame.draw.line(surface, (90, 62, 46), (x + 18, y - 20), (x + 26, y - 20), 2)
        else:               # teddy
            pygame.draw.circle(surface, color, (x + 18, y - 14), 14)
            pygame.draw.circle(surface, color, (x + 18, y - 34), 10)
            pygame.draw.circle(surface, color, (x + 10, y - 42), 4)
            pygame.draw.circle(surface, color, (x + 26, y - 42), 4)


def make_street(font):                          # The title picture- The Little Lantern on Memory Lane at dusk
    street = pygame.Surface((WIDTH, HEIGHT))
    dots = random.Random(7)             # its own random, so the stars are in the same place every time

    draw_gradient(street, (28, 28, 60), (228, 142, 104), (0, 0, WIDTH, 480))     # evening sky
    for i in range(40):
        pygame.draw.circle(street, (235, 225, 210), (dots.randint(0, WIDTH), dots.randint(0, 200)), 1)

    # houses far away, with a few lit windows
    for x, width, height in [(0, 150, 150), (140, 120, 210), (700, 140, 190), (830, 130, 140)]:
        pygame.draw.rect(street, (58, 44, 66), (x, 480 - height, width, height))
        pygame.draw.rect(street, (240, 180, 110), (x + 30, 500 - height, 16, 20))

    # the street
    pygame.draw.rect(street, (48, 40, 50), (0, 480, WIDTH, HEIGHT - 480))
    for row in range(6):
        for col in range(14):
            x = col * 72 + (row % 2) * 36 + dots.randint(-6, 6)
            pygame.draw.ellipse(street, (60, 50, 60), (x, 495 + row * 38, 58, 24))

    # the shop: roof, wall, sign, window, door
    pygame.draw.polygon(street, (54, 36, 40), [(232, 222), (728, 222), (696, 180), (264, 180)])
    pygame.draw.rect(street, (98, 66, 50), (250, 222, 460, 258))
    pygame.draw.rect(street, (58, 38, 30), (330, 234, 300, 42), border_radius=6)
    pygame.draw.rect(street, GOLD, (330, 234, 300, 42), 2, border_radius=6)
    sign = font.render("The Little Lantern", True, (240, 200, 120))
    street.blit(sign, (480 - sign.get_width() // 2, 255 - sign.get_height() // 2))

    draw_gradient(street, (255, 216, 146), (232, 146, 84), (285, 295, 250, 165))   # warm window
    street.set_clip((285, 295, 250, 165))                                           # only draw inside the window
    draw_shelf_things(street, 372, (150, 92, 60))
    draw_shelf_things(street, 455, (150, 92, 60))
    street.set_clip(None)
    pygame.draw.line(street, (120, 74, 50), (285, 372), (535, 372), 4)               # window shelf
    pygame.draw.rect(street, (60, 40, 32), (285, 295, 250, 165), 6)                  # window frame
    pygame.draw.line(street, (60, 40, 32), (410, 295), (410, 460), 4)

    pygame.draw.rect(street, (74, 48, 38), (575, 300, 100, 180))                     # door
    pygame.draw.rect(street, (240, 170, 100), (598, 318, 54, 44))
    pygame.draw.circle(street, GOLD, (660, 400), 5)

    draw_glow(street, WARM, (410, 470), 170, 0.35)                                   # window light on the street
    pygame.draw.line(street, (40, 28, 24), (710, 290), (742, 290), 4)                # lantern bracket
    return street

def draw_shadow(surface, x, y, width, height):
    shadow = pygame.Surface((width, height), pygame.SRCALPHA)
    for i in range(4):
        pygame.draw.ellipse(shadow, (20, 12, 10, 26), (i * width // 10, i * height // 10, width - i * width // 5, height - i * height // 5))
    surface.blit(shadow, (x - width // 2, y - height // 2))
    
def draw_vignette(surface):
    shade = pygame.Surface((WIDTH, HEIGHT))
    shade.fill((150, 150, 150))
    for i in range(20):
        light = 150 + i * 5
        width = 1500 - i * 40
        height = 1150 - i * 32
        pygame.draw.ellipse(shade, (light, light, light), (480 - width // 2, 330 - height // 2, width, height))
    surface.blit(shade, (0, 0), special_flags = pygame.BLEND_RGB_MULT)
    
def draw_plant(surface, x, floor_y, size):
    pygame.draw.polygon(surface, (150, 82, 56), [(x - 9 * size, floor_y - 16 * size), (x + 9 * size, floor_y - 16 * size), (x + 6 * size, floor_y), (x - 6 * size, floor_y)])
    pygame.draw.rect(surface, (130, 70, 48), (x - 10 * size, floor_y - 18 * size, 20 * size, 4 * size))   # rim of the pot
    leaves = [(-8, -22, 7), (6, -26, 6), (-2, -32, 7), (10, -18, 5), (-12, -16, 6), (2, -40, 5), (-6, -38, 4)]
    for i, (dx, dy, r) in enumerate(leaves):
        green = 100 + (i * 23) % 50     # every leaf a slightly different green
        pygame.draw.circle(surface, (green - 40, green, green - 36), (x + dx * size, floor_y + dy * size), r * size)
        
def make_shop_room():
    room = pygame.Surface((WIDTH, HEIGHT))
    things = random.Random(3)           # its own random, so the shop looks the same every time

    # the wall
    x = 0
    while x < WIDTH:
        width = things.randint(38, 62)
        shade = things.randint(-6, 6)
        draw_gradient(room, (64 + shade, 45 + shade, 39 + shade), (98 + shade, 68 + shade, 52 + shade), (x, 18, width, 362))
        pygame.draw.line(room, (54, 38, 32), (x, 18), (x, 374), 2)
        x += width
    pygame.draw.rect(room, (88, 58, 42), (0, 380, WIDTH, 90))                      # lower wall panels
    for x in range(10, WIDTH, 120):
        pygame.draw.rect(room, (76, 50, 36), (x, 392, 100, 66), 3)
    pygame.draw.rect(room, (124, 84, 58), (0, 374, WIDTH, 8))
    pygame.draw.rect(room, (52, 34, 28), (0, 0, WIDTH, 18))                        # ceiling beam

    # the floor
    y = 470
    height = 20
    while y < HEIGHT:
        base = 118 - (y - 470) // 8
        x = -things.randint(0, 150)
        while x < WIDTH:
            length = things.randint(140, 280)
            shade = things.randint(-9, 9)
            color = (base + shade, base * 2 // 3 + shade, base * 9 // 20 + shade)
            pygame.draw.rect(room, color, (x, y, length, height))
            for k in range(2):                                                       # wood grain
                grain_y = y + things.randint(4, height - 3)
                pygame.draw.line(room, (color[0] - 10, color[1] - 8, color[2] - 6), (x + 12, grain_y), (x + length - 30, grain_y))
            pygame.draw.line(room, (80, 52, 36), (x, y), (x, y + height), 2)        # gap between two boards
            x += length
        pygame.draw.line(room, (80, 52, 36), (0, y), (WIDTH, y), 2)
        y += height
        height += 4

    # two old photos in frames
    for fx, fy, fw, fh in [(48, 40, 38, 50), (196, 52, 52, 38)]:
        pygame.draw.rect(room, (54, 36, 28), (fx, fy, fw, fh))
        draw_gradient(room, (196, 170, 130), (150, 120, 88), (fx + 5, fy + 5, fw - 10, fh - 10))   # faded sepia
        pygame.draw.ellipse(room, (120, 94, 70), (fx + fw // 2 - 7, fy + fh // 2 - 9, 14, 16))     # someone's face
    pygame.draw.rect(room, (118, 80, 54), (324, 46, 152, 34), border_radius=5)
    pygame.draw.rect(room, (90, 60, 40), (324, 46, 152, 34), 2, border_radius=5)
    painted = pygame.font.SysFont("georgia", 16, italic=True).render("The Little Lantern", True, (236, 196, 120))
    room.blit(painted, (400 - painted.get_width() // 2, 63 - painted.get_height() // 2))

    # pegboard with tools, thread and a note pinned to it
    pygame.draw.rect(room, (150, 118, 86), (36, 110, 230, 120), border_radius=4)
    for px in range(48, 260, 18):
        for py in range(122, 226, 18):
            pygame.draw.circle(room, (124, 96, 70), (px, py), 2)
    pygame.draw.line(room, (90, 90, 96), (70, 130), (70, 190), 4)                  # hammer
    pygame.draw.rect(room, (70, 70, 76), (58, 126, 24, 12))
    pygame.draw.circle(room, (170, 170, 176), (110, 140), 7, 3)                     # scissors
    pygame.draw.circle(room, (170, 170, 176), (124, 140), 7, 3)
    pygame.draw.line(room, (170, 170, 176), (114, 146), (132, 186), 3)
    pygame.draw.line(room, (170, 170, 176), (120, 146), (102, 186), 3)
    for i, color in enumerate([(180, 70, 70), (70, 110, 160), (220, 180, 90), (90, 140, 100)]):
        pygame.draw.rect(room, color, (160 + i * 24, 150 + things.randint(-3, 3), 16, 26), border_radius=3)   # thread
    pygame.draw.rect(room, (220, 200, 150), (60, 204, 150, 8))                     # ruler
    pygame.draw.polygon(room, (238, 226, 196), [(222, 186), (252, 182), (255, 214), (225, 218)])   # a little note
    for k in range(3):
        pygame.draw.line(room, (150, 130, 110), (228, 192 + k * 7), (248, 190 + k * 7))
    pygame.draw.circle(room, (180, 60, 60), (238, 187), 3)                         # pin

    # the window
    draw_gradient(room, (40, 40, 80), (226, 142, 104), (300, 110, 200, 170))
    pygame.draw.rect(room, (52, 40, 62), (300, 210, 70, 70))
    pygame.draw.rect(room, (58, 44, 66), (420, 190, 80, 90))
    pygame.draw.rect(room, (240, 180, 110), (440, 210, 12, 16))
    pygame.draw.rect(room, (54, 36, 30), (300, 110, 200, 170), 8)
    pygame.draw.line(room, (54, 36, 30), (400, 110), (400, 280), 5)
    pygame.draw.line(room, (60, 40, 32), (284, 104), (516, 104), 4)                 # curtain rod
    for left in (290, 482):
        pygame.draw.rect(room, (140, 66, 60), (left, 104, 28, 176), border_radius=4)
        for k in range(3):                                                           # folds in the cloth
            pygame.draw.line(room, (114, 52, 48), (left + 6 + k * 8, 108), (left + 5 + k * 8, 276), 2)
    pygame.draw.rect(room, (130, 88, 60), (290, 278, 220, 10))
    draw_plant(room, 340, 278, 1)
    draw_glow(room, (226, 142, 104), (400, 250), 120, 0.25)                         # sunset light coming in

    # a tall grandfather clock
    draw_shadow(room, 565, 472, 90, 14)
    pygame.draw.rect(room, (92, 58, 40), (532, 120, 66, 350), border_radius=6)
    pygame.draw.polygon(room, (80, 50, 34), [(528, 124), (565, 100), (602, 124)])   # top of the clock
    pygame.draw.rect(room, (70, 44, 30), (544, 236, 42, 120), border_radius=4)
    pygame.draw.circle(room, (232, 216, 188), (565, 172), 24)
    pygame.draw.circle(room, (70, 50, 40), (565, 172), 24, 3)

    # the Memory Shelf
    pygame.draw.rect(room, (62, 40, 30), (630, 96, 300, 246))
    for x in range(660, 930, 34):
        pygame.draw.line(room, (56, 36, 27), (x, 100), (x, 340))                    # boards at the back
    pygame.draw.rect(room, (110, 72, 48), (630, 96, 300, 246), 8)
    for y in (150, 230, 310):
        pygame.draw.rect(room, (138, 92, 60), (630, y, 300, 8))
    pygame.draw.line(room, (40, 30, 26), (744, 18), (752, 58))                      # strings for the sign
    pygame.draw.line(room, (40, 30, 26), (816, 18), (808, 58))
    pygame.draw.rect(room, (120, 80, 52), (716, 56, 128, 30), border_radius=4)
    sign = pygame.font.SysFont("georgia", 16).render("Memory Shelf", True, (240, 205, 140))
    room.blit(sign, (780 - sign.get_width() // 2, 71 - sign.get_height() // 2))
    for i, color in enumerate([(120, 60, 56), (70, 90, 110), (150, 120, 80)]):     # old books lying on top
        pygame.draw.rect(room, color, (646 + i * 3, 86 - i * 8, 52 - i * 6, 8), border_radius=2)
    pygame.draw.rect(room, (190, 200, 200), (888, 70, 20, 26), border_radius=5)     # a glass jar
    pygame.draw.rect(room, (150, 110, 80), (886, 66, 24, 6))
    pygame.draw.rect(room, (104, 68, 46), (630, 342, 300, 128))
    for col in range(5):
        for row in range(3):
            pygame.draw.rect(room, (86, 56, 38), (640 + col * 58, 352 + row * 38, 52, 32), 2)
            pygame.draw.circle(room, (200, 160, 80), (666 + col * 58, 368 + row * 38), 3)
            if things.random() < 0.6:                                                # paper labels on some drawers
                pygame.draw.rect(room, (226, 212, 180), (654 + col * 58, 356 + row * 38, 24, 7))

    # old suitcases
    draw_shadow(room, 820, 556, 150, 16)
    pygame.draw.rect(room, (96, 70, 56), (752, 516, 132, 40), border_radius=5)
    pygame.draw.rect(room, (70, 104, 104), (764, 486, 108, 32), border_radius=5)
    for x in (790, 846):
        pygame.draw.line(room, (60, 40, 30), (x, 486), (x, 556), 3)                 # leather straps
    pygame.draw.arc(room, (60, 40, 30), (806, 476, 24, 16), 0, math.pi, 3)         # handle

    # the workbench
    pygame.draw.line(room, (40, 30, 26), (150, 18), (150, 250), 2)
    pygame.draw.polygon(room, (70, 50, 40), [(120, 270), (180, 270), (165, 250), (135, 250)])
    draw_shadow(room, 150, 498, 260, 18)
    pygame.draw.rect(room, (110, 72, 48), (30, 380, 240, 16))
    pygame.draw.line(room, (90, 58, 40), (30, 395), (270, 395), 2)
    pygame.draw.rect(room, (90, 60, 40), (45, 396, 12, 100))
    pygame.draw.rect(room, (90, 60, 40), (243, 396, 12, 100))
    pygame.draw.rect(room, (96, 64, 44), (57, 466, 186, 7))                         # low shelf
    pygame.draw.rect(room, (140, 104, 70), (84, 440, 60, 26))                       # a box of spare parts
    pygame.draw.polygon(room, (236, 226, 200), [(44, 378), (74, 374), (74, 380), (44, 381)])   # open notebook
    pygame.draw.polygon(room, (226, 214, 188), [(74, 374), (104, 376), (104, 381), (74, 380)])
    pygame.draw.rect(room, (190, 200, 200), (128, 354, 24, 26), 2, border_radius=4)            # jar of buttons
    for i in range(7):
        color = [(200, 80, 70), (240, 220, 180), (90, 120, 170), (220, 180, 90)][i % 4]
        pygame.draw.circle(room, color, (133 + things.randint(0, 14), 362 + things.randint(0, 14)), 3)
    pygame.draw.ellipse(room, (226, 220, 206), (196, 375, 40, 8))                   # saucer
    pygame.draw.rect(room, (236, 230, 216), (204, 358, 24, 19), border_radius=5)    # cup
    pygame.draw.circle(room, (236, 230, 216), (230, 366), 6, 2)                     # cup handle
    pygame.draw.polygon(room, (176, 92, 80), [(160, 380), (190, 380), (194, 412), (182, 404), (168, 414)])  # cloth
    pygame.draw.ellipse(room, (120, 80, 54), (276, 440, 50, 14))                    # stool
    pygame.draw.line(room, (90, 60, 40), (284, 452), (280, 500), 4)
    pygame.draw.line(room, (90, 60, 40), (318, 452), (322, 500), 4)

    # things on the floor
    draw_shadow(room, 920, 712, 120, 18)
    draw_plant(room, 920, 712, 3)
    draw_shadow(room, 50, 706, 90, 14)
    for i, color in enumerate([(190, 90, 80), (110, 140, 170), (220, 190, 120)]):
        pygame.draw.rect(room, color, (20 + i * 20, 616 + things.randint(0, 10), 16, 44), border_radius=6)
    pygame.draw.rect(room, (160, 120, 70), (14, 650, 70, 56), border_radius=8)
    for y in range(660, 700, 9):                                                    # woven basket lines
        pygame.draw.line(room, (136, 100, 58), (18, y), (80, y), 2)
    pygame.draw.ellipse(room, (120, 58, 52), (380, 610, 300, 70))
    pygame.draw.ellipse(room, (150, 80, 66), (400, 620, 260, 50), 3)
    pygame.draw.ellipse(room, (176, 120, 80), (500, 636, 60, 18), 2)

    # warm light
    draw_glow(room, WARM, (150, 330), 170, 0.5)
    draw_glow(room, WARM, (480, 0), 380, 0.22)
    x = 14
    while x < WIDTH:
        sag = math.sin(math.pi * (x % 480) / 480)                                     # the string hangs down in the middle
        y = 30 + int(22 * sag)
        pygame.draw.circle(room, (255, 226, 150), (x, y), 3)
        draw_glow(room, WARM, (x, y), 14 + things.randint(0, 6), 0.55)
        x += things.randint(38, 58)

    draw_vignette(room)
    return room

def draw_moving_things(screen):                                            # the small things that move
    seconds = pygame.time.get_ticks() / 1000

    # the clock shows the real time on your computer
    now = time.localtime()
    hour_angle = (now.tm_hour % 12 + now.tm_min / 60) * math.pi / 6
    minute_angle = now.tm_min * math.pi / 30
    pygame.draw.line(screen, (70, 50, 40), (565, 172), (565 + math.sin(hour_angle) * 12, 172 - math.cos(hour_angle) * 12), 3)
    pygame.draw.line(screen, (70, 50, 40), (565, 172), (565 + math.sin(minute_angle) * 18, 172 - math.cos(minute_angle) * 18), 2)
    swing = math.sin(seconds * math.pi) * 0.18                                       # one swing every second
    bob = (565 + math.sin(swing) * 84, 240 + math.cos(swing) * 84)
    pygame.draw.line(screen, (200, 160, 80), (565, 240), bob, 2)
    pygame.draw.circle(screen, (200, 160, 80), bob, 8)

    # the shop cat
    breath = math.sin(seconds * 1.6) * 1.5
    pygame.draw.ellipse(screen, (196, 128, 72), (280, 418 - breath, 46, 26 + breath))
    pygame.draw.arc(screen, (196, 128, 72), (270, 424, 40, 22), math.pi * 0.9, math.pi * 1.9, 5)   # tail
    pygame.draw.circle(screen, (206, 138, 80), (318, 432), 11)                      # head
    pygame.draw.polygon(screen, (196, 128, 72), [(310, 425), (313, 414), (318, 423)])                # ears
    pygame.draw.polygon(screen, (196, 128, 72), [(320, 423), (326, 413), (328, 426)])
    for k in range(3):
        pygame.draw.line(screen, (160, 96, 54), (290 + k * 9, 422 - breath), (293 + k * 9, 432))    # stripes
    pygame.draw.line(screen, (90, 60, 40), (313, 433), (317, 434))                  # closed eyes
    pygame.draw.line(screen, (90, 60, 40), (321, 434), (325, 433))

    # steam from the tea, and dust floating in the lamp light
    for k in range(2):
        rise = (seconds * 12 + k * 14) % 28
        pygame.draw.circle(screen, (150, 128, 112), (212 + k * 8 + math.sin(seconds * 2 + k) * 2, 354 - rise), 2)
    for k in range(12):
        dust_x = 150 + math.sin(seconds * 0.3 + k * 2.1) * 60
        dust_y = 360 - (seconds * 6 + k * 17) % 100
        pygame.draw.circle(screen, (190, 150, 110), (dust_x, dust_y), 1)


def make_workbench():                                                           # the work bench
    bench = pygame.Surface((WIDTH, HEIGHT))
    draw_gradient(bench, (34, 26, 28), (66, 46, 40), (0, 0, WIDTH, 290))
    draw_gradient(bench, (130, 86, 54), (88, 58, 38), (0, 290, WIDTH, HEIGHT - 290))
    for y in range(350, HEIGHT, 75):                                                 # planks
        pygame.draw.line(bench, (104, 68, 44), (0, y), (WIDTH, y), 2)
    pygame.draw.rect(bench, (150, 104, 68), (0, 290, WIDTH, 6))
    draw_glow(bench, WARM, (480, 420), 430, 0.4)
    return bench

class Button:                                               # a box that you can click, whose value depends on what the same gets back when it is clicked
    def __init__(self, text, value, x, y, width = 860, height = 46):
        self.text = text
        self.value = value
        self.rect = pygame.Rect(x, y, width, height)
        
    def draw(self, screen, font):
        if self.rect.collidepoint(pygame.mouse.get_pos()):
            color = BUTTON_HOVER
        else:
            color = BUTTON
        pygame.draw.rect(screen, color, self.rect, border_radius = 8)
        pygame.draw.rect(screen, (190, 160, 120), self.rect, 1, border_radius = 8)
        label = font.render(self.text, True, INK)
        max_width = self.rect.width - 32
        if label.get_width() > max_width:
            label = pygame.transform.smoothscale(label, (max_width, label.get_height()))
        screen.blit(label, (self.rect.x + 16, self.rect.centery - label.get_height() // 2))
        
    def is_clicked(self, position):
        return self.rect.collidepoint(position)
    
SKIN_COLORS = {"fair": (240, 208, 186), "light": (236, 198, 166), "medium": (214, 168, 128), "brown": (170, 116, 82)}
SHIRTS = [(86, 112, 146), (150, 76, 72), (88, 124, 100), (188, 150, 96), (120, 96, 140), (196, 186, 170)]
TROUSERS = [(54, 52, 62), (70, 62, 54), (44, 54, 72)]
HAIR_COLORS = [(36, 28, 26), (62, 42, 32), (24, 22, 26)]
OUTFITS = ["sweater", "shirt", "cardigan"]

def shade(color, amount):
    return tuple(min(255, int(c * amount)) for c in color)

def mix(color_a, color_b, part_b):          # blending colors- part b = 0.25, meaning 75% of a and 25% of b
    return tuple(int(a + (b - a) * part_b) for a , b in zip(color_a, color_b))

class Character:                            # customers
    def __init__(self, x, floor_y, skin, hair_color, hair_style, shirt, trousers):
        self.x = x
        self.floor_y = floor_y          # y where their feet touch the floor
        self.target_x = x
        self.skin = skin
        self.hair_color = hair_color
        self.hair_style = hair_style
        self.shirt = shirt
        self.trousers= trousers
        self.outfit = "sweater"
        self.tall = 0
        self.broad = 24
        self.glasses = False
        self.facing = -1                            # -1 = looking left, 1 = looking right
        self.steps = 0
        self.moving = False
        self.blink_time = random.randint(0, 4000)               # so that people do not blink at the same time
        self.shoulder_y = floor_y - 188
    def walk_to(self, x):
        self.target_x = x
    def is_walking(self):
        return abs(self.target_x - self.x) > 2
    def update(self):                               # take one step towards target x
        self.moving = self.is_walking()
        if self.moving:
            if self.target_x > self.x:
                self.facing = 1
            else:
                self.facing = -1
            self.x += self.facing * 2
            self.steps += 1
            
    def draw(self, surface):
        x = int(self.x)
        y = self.floor_y
        ticks = pygame.time.get_ticks()
        swing = 0
        breath = 0
        if self.moving:
            swing = int(math.sin(self.steps * 0.2) * 11)
        else:
            breath = round(math.sin((ticks + self.blink_time) / 700))             # standing still yet breathing
        hip = y - 104 - self.tall // 2
        shoulder = y - 188 - self.tall - breath
        waist = shoulder + 56
        head_y = y - 218- self.tall - breath
        w = self.broad
        self.shoulder_y = shoulder                                              # the owner's apron uses this
        draw_shadow(surface, x, y -3, 76, 14)
        
        # hair
        if self.hair_style == "long": pygame.draw.polygon(surface, shade(self.hair_color, 0.8), [(x - 19, head_y - 12), (x + 19, head_y - 12), (x + 22, shoulder + 34), (x + 12, shoulder + 40), (x - 12, shoulder + 40), (x - 22, shoulder + 34)])
        
        # legs
        for side in (-1, 1):
            top = (x + side * 9, hip)
            foot = (x + side * 9 + side * swing, y - 8)
            pygame.draw.line(surface, self.trousers, top, foot, 15)
            pygame.draw.line(surface, shade(self.trousers, 0.75), (top[0] + 5, hip + 4), (foot[0] + 5, foot[1]), 3)
            toe = foot[0] + self.facing * 9
            pygame.draw.polygon(surface, (40, 32, 30), [(foot[0] - 8, y - 12), (foot[0] + 8, y - 12), (toe + 5, y - 6), (toe + 4, y - 1), (foot[0] - 9, y - 1)])
            pygame.draw.line(surface, (24, 20, 20), (foot[0] - 9, y - 1), (toe + 4, y - 1), 2)       # sole
            
        # body
        body = [(x - w, shoulder + 5), (x - w + 4, shoulder), (x + w - 4, shoulder), (x + w, shoulder + 5), (x + w - 6, waist), (x + w - 4, hip + 8), (x - w + 4, hip + 8), (x - w + 6, waist)]
        pygame.draw.polygon(surface, self.shirt, body)
        pygame.draw.polygon(surface, shade(self.shirt, 0.82), [(x + w // 3, shoulder), (x + w - 4, shoulder), (x + w, shoulder + 5), (x + w - 6, waist), (x + w - 4, hip + 8), (x + w // 3, hip + 8)])
        pygame.draw.line(surface, shade(self.shirt, 0.7), (x - w + 4, hip + 6), (x + w - 4, hip + 6), 3)          # hem
        pygame.draw.ellipse(surface, self.skin, (x - 8, shoulder - 3, 16, 11))                                   # neckline
        if self.outfit == "shirt":                                  # a collar and buttons
            pygame.draw.polygon(surface, shade(self.shirt, 1.2), [(x - 10, shoulder - 2), (x, shoulder + 9), (x - 4, shoulder + 12)])
            pygame.draw.polygon(surface, shade(self.shirt, 1.2), [(x + 10, shoulder - 2), (x, shoulder + 9), (x + 4, shoulder + 12)])
            for b in range(4):
                pygame.draw.circle(surface, shade(self.shirt, 0.65), (x, shoulder + 18 + b * 17), 2)
        elif self.outfit == "cardigan":                             # an open cardigan over a plain top
            pygame.draw.polygon(surface, (226, 216, 198), [(x - 7, shoulder + 2), (x + 7, shoulder + 2), (x + 5, hip + 5), (x - 5, hip + 5)])
            pygame.draw.line(surface, shade(self.shirt, 0.7), (x - 7, shoulder + 3), (x - 5, hip + 6), 2)
            pygame.draw.line(surface, shade(self.shirt, 0.7), (x + 7, shoulder + 3), (x + 5, hip + 6), 2)
        else:                                                       # a knitted sweater
            pygame.draw.arc(surface, shade(self.shirt, 0.75), (x - 10, shoulder - 6, 20, 16), math.pi, 2 * math.pi, 3)
            
        # arm
        for side in (-1, 1):
            color = self.shirt if side == -1 else shade(self.shirt, 0.85)
            arm_top = (x + side * (w - 5), shoulder + 6)
            elbow = (x + side * (w + 3), shoulder + 50)
            wrist = (x + side * (w - 1) - side * swing // 2, shoulder + 86)
            pygame.draw.line(surface, color, arm_top, elbow, 13)
            pygame.draw.circle(surface, color, elbow, 6)
            pygame.draw.line(surface, color, elbow, wrist, 11)
            pygame.draw.circle(surface, color, arm_top, 7)
            pygame.draw.line(surface, shade(self.shirt, 0.7), (wrist[0] - 5, wrist[1] - 3), (wrist[0] + 5, wrist[1] - 3), 3)   # cuff
            pygame.draw.ellipse(surface, self.skin, (wrist[0] - 5, wrist[1] - 1, 10, 13))                                       # hand
            pygame.draw.line(surface, shade(self.skin, 0.8), (wrist[0] - side * 3, wrist[1] + 2), (wrist[0] - side * 4, wrist[1] + 8), 2)  # thumb

        # neck
        pygame.draw.rect(surface, self.skin, (x - 6, head_y + 12, 12, shoulder - head_y - 10))
        pygame.draw.ellipse(surface, shade(self.skin, 0.82), (x - 6, head_y + 12, 12, 7))

        # ears
        for side in (-1, 1):
            pygame.draw.ellipse(surface, shade(self.skin, 0.9), (x + side * 15 - 3, head_y - 4, 6, 11))
        pygame.draw.ellipse(surface, shade(self.skin, 0.85), (x - 15, head_y - 20, 30, 38))
        pygame.draw.ellipse(surface, self.skin, (x - 15, head_y - 20, 27, 37))
        blush = mix(self.skin, (220, 110, 100), 0.18)
        eye_x = x + self.facing * 2
        for side in (-1, 1):
            pygame.draw.circle(surface, blush, (eye_x + side * 8, head_y + 7), 4)

        blinking = (ticks + self.blink_time) % 4000 < 140          # a short blink every 4 seconds
        for side in (-1, 1):
            ex = eye_x + side * 6
            if blinking:
                pygame.draw.line(surface, (50, 36, 32), (ex - 3, head_y), (ex + 2, head_y), 1)
            else:
                pygame.draw.ellipse(surface, (250, 246, 240), (ex - 3, head_y - 2, 6, 5))          # white of the eye
                pygame.draw.circle(surface, (46, 34, 30), (ex + self.facing, head_y), 2)           # the dark part
                pygame.draw.line(surface, (40, 30, 28), (ex - 3, head_y - 3), (ex + 3, head_y - 3), 1)   # lash line
            pygame.draw.arc(surface, shade(self.hair_color, 1.1), (ex - 4, head_y - 10, 9, 6), math.pi * 0.15, math.pi * 0.85, 2)  # brows
        pygame.draw.line(surface, shade(self.skin, 0.78), (eye_x + self.facing, head_y + 2), (eye_x + self.facing * 2, head_y + 7), 2)  # nose
        pygame.draw.arc(surface, mix(self.skin, (120, 50, 50), 0.45), (eye_x - 3, head_y + 9, 7, 5), math.pi * 1.15, math.pi * 1.85, 1)  # a small smile
        if self.glasses:
            for side in (-1, 1):
                pygame.draw.circle(surface, (120, 100, 80), (eye_x + side * 6, head_y), 5, 1)
            pygame.draw.line(surface, (120, 100, 80), (eye_x - 1, head_y), (eye_x + 1, head_y), 1)

        self.draw_hair(surface, x, head_y, shoulder)

    def draw_hair(self, surface, x, head_y, shoulder):
        hair = self.hair_color
        light = shade(hair, 1.6) if sum(hair) < 300 else shade(hair, 1.1)    # the shine on top
        if self.hair_style == "beanie":
            pygame.draw.polygon(surface, hair, [(x - 16, head_y - 6), (x - 18, head_y + 4), (x - 13, head_y + 2)])   # bits of hair
            pygame.draw.polygon(surface, hair, [(x + 16, head_y - 6), (x + 18, head_y + 4), (x + 13, head_y + 2)])
            pygame.draw.ellipse(surface, (150, 70, 60), (x - 18, head_y - 34, 36, 30))
            pygame.draw.rect(surface, (122, 56, 48), (x - 18, head_y - 16, 36, 8), border_radius=3)
            for rib in range(-14, 16, 5):
                pygame.draw.line(surface, (104, 46, 40), (x + rib, head_y - 15), (x + rib, head_y - 9))
            return

        pygame.draw.ellipse(surface, hair, (x - 17, head_y - 25, 34, 22))                     # top of the head
        fringe = [(x - 17, head_y - 14), (x - 16, head_y - 2), (x - 9, head_y - 10), (x - 2, head_y - 8), (x + 7, head_y - 12), (x + 16, head_y - 3), (x + 17, head_y - 14)]
        pygame.draw.polygon(surface, hair, fringe)
        pygame.draw.arc(surface, light, (x - 13, head_y - 22, 20, 14), math.pi * 0.55, math.pi * 0.95, 2)

        if self.hair_style == "long":           # locks of hair falling over the shoulders in front
            for side in (-1, 1):
                pygame.draw.polygon(surface, hair, [(x + side * 17, head_y - 10), (x + side * 13, head_y + 4),
                                                    (x + side * 15, shoulder + 30), (x + side * 22, shoulder + 26), (x + side * 19, head_y - 4)])
        elif self.hair_style == "bun":
            pygame.draw.circle(surface, hair, (x, head_y - 27), 10)
            pygame.draw.arc(surface, light, (x - 7, head_y - 35, 12, 12), math.pi * 0.5, math.pi, 2)
            pygame.draw.line(surface, shade(hair, 0.6), (x - 6, head_y - 20), (x + 6, head_y - 20), 2)      # hair tie
        else:                                   # short hair
            for side in (-1, 1):
                pygame.draw.polygon(surface, hair, [(x + side * 17, head_y - 12), (x + side * 17, head_y - 1), (x + side * 13, head_y - 8)])
                
class Owner(Character):                         # You, the owner of the shop, same as customer, just with apron
    def move(self, direction):
        """Walk with the arrow keys where direction is.... left = -1, 0 = stand still and 1 = right"""
        self.moving = direction != 0
        if self.moving:
            self.facing = direction
            self.x = min(max(self.x + direction * 3, 60), 900)
            self.steps += 1
            
    def draw(self, surface):
        super().draw(surface)
        x = int(self.x)
        top = self.shoulder_y + 10
        apron = (226, 214, 190)
        pygame.draw.polygon(surface, apron, [(x - 15, top), (x + 15, top), (x + 19, top + 96), (x - 19, top + 96)])                     # apron
        pygame.draw.line(surface, shade(apron, 0.85), (x + 6, top + 2), (x + 10, top + 95), 4)
        pygame.draw.rect(surface, shade(apron, 0.9), (x - 10, top + 46, 20, 16), 2)                                 # pocket
        pygame.draw.line(surface, apron, (x - 15, top), (x - 9, top - 12), 3)                                     # straps
        pygame.draw.line(surface, apron, (x + 15, top), (x + 9, top - 12), 3)
        pygame.draw.line(surface, shade(apron, 0.8), (x - 22, top + 46), (x + 22, top + 46), 2)                    # tie at the waist
        
def make_customer(story):
    number = sum(map(ord, story.story_id))
    look = story.customer.look
    hair_color = HAIR_COLORS[number % len(HAIR_COLORS)]
    person = Character(WIDTH + 40, 704, SKIN_COLORS[look["skin"]], hair_color, look["hair"], SHIRTS[number % len(SHIRTS)], TROUSERS[number % len(TROUSERS)])
    person.outfit = OUTFITS[number % len(OUTFITS)]
    person.tall = number % 13 - 6
    person.broad = 22 + number % 5
    if story.customer.age >= 60:
        person.hair_color = (200, 200, 204)
        person.glasses = True
    return person
    
def draw_bubble(screen, shown_text, full_text, font, x, bottom):
    lines = wrap_text(full_text, font, 420)
    height = len(lines) * font.get_linesize() + 26
    left = min(max(x - 230, 20), WIDTH - 480)
    pygame.draw.polygon(screen, CREAM, [(x - 12, bottom - 2), (x + 12, bottom - 2), (x, bottom + 16)])
    pygame.draw.rect(screen, CREAM, (left, bottom - height, 460, height), border_radius=16)
    draw_wrapped(screen, shown_text, font, INK, left + 20, bottom - height + 13, 420)
        
def draw_banner(screen, title, text, big_font, small_font):
    lines = wrap_text(text, small_font, 860)
    height = 52 + len(lines) * small_font.get_linesize()
    draw_card(screen, (30, 14, 900, height))
    screen.blit(big_font.render(title, True, INK), (50, 22))
    draw_wrapped(screen, text, small_font, SOFT_INK, 50, 58, 860)
    
# where the 3 damaged parts hide on the object at the workbennch, measured from it's centre
DAMAGE_SPOTS = [(-60, -25), (55, 10), (-5, 38)]
BENCH_CENTRE = (WIDTH // 2, 340)
    
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Memory Lane")
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.SysFont("georgia", 44)
        self.big_font = pygame.font.SysFont("georgia", 28)
        self.font = pygame.font.SysFont("georgia", 19)
        self.small_font = pygame.font.SysFont("georgia", 16)
        self.chime = make_chime()
        self.music = start_music()
        self.music_on  = True
        self.street = make_street(self.font)
        self.room = make_shop_room()
        self.workbench = make_workbench()
        self.shop = Shop()
        self.message = ""
        try:
            if self.shop.load_game():
                self.message = "Welcome back to the shop"
        except SaveFileError as error:
            self.shop = Shop()
            self.message = str(error)
            
        self.owner = Owner(480, 540, SKIN_COLORS["light"], (40, 30, 26), "bun", (92, 70, 62), (54, 48, 50))
        self.owner.outfit = "shirt"
        self.customer = None
        self.story = None
        self.phase = "empty"
        self.wait = 90
        self.lines = []
        self.line_number = 0
        self.typing = None
        self.full_text = ""
        self.shown_text = ""
        self.part_number = 0
        self.picked = []
        self.found = []
        self.working = 0
        self.result = None
        self.ledger_image = None
        self.buttons = []
        self.running = True
        self.go_to("title")
        
    # screens and visits
    
    def go_to(self, screen_name):
        self.screen_name = screen_name
        self.buttons = []
        
        if screen_name == "title":
            self.buttons.append(Button("Open the shop", "open", 260, 610, 200))
            self.buttons.append(Button("Close for today", "quit", 500, 610, 200))
        elif screen_name == "bench":
            if len(self.found) < len(self.story.damages):
                return              # still looking for the damage, no buttons yet
            if self.part_number < len(self.story.damages):
                choices = self.story.shuffled_choices(self.part_number)
            else:
                choices = list(self.story.finishing_touch["choices"])
                random.shuffle(choices)
            for i, choice in enumerate(choices):
                self.buttons.append(Button(f"{i + 1}.  {choice['text']}", choice, 50, 480 + i * 60))
        elif screen_name == "ledger":
            self.buttons.append(Button("Back to the shop", "back", 50, 658))
        elif screen_name == "shelf":
            entries = self.shop.shelf_sorted()
            for i, (story_id, record) in enumerate(entries):
                title = self.shop.stories[story_id].title
                text = f"{title} ({record['best']}, {len(record['endings'])}/5)"
                x = 55 + (i % 2)* 430
                y = 112 + (i//2)* 42
                self.buttons.append(Button(text, story_id, x, y, 420, 36))
            self.buttons.append(Button("Back to the shop", "back", 50, 658))
            
    def next_visit(self):
        """ Someone walks in- sometimes an unhappy customer comes back, normally a new one."""
        story = self.shop.returning_customer()
        if story is not None:
            self.start_visit(story, ["Hello again. I keep thinking about... could you please try once more?"])
            return
        story = self.shop.next_customer()
        if story is None:
            self.phase = "closed"
        else:
            self.start_visit(story, story.lines_to_show(self.shop.seen_ids))
        
    def start_visit(self, story, lines):
        self.story = story
        self.lines = lines
        self.line_number = 0
        self.part_number = 0
        self.picked = []
        self.found = []
        self.customer = make_customer(story)
        self.customer.walk_to(560)                          # in front of the counter
        self.phase = "arriving"
        
    def say(self, text):
        self.full_text = text
        self.shown_text = ""    
        self.typing = typewriter(text)
        
    # what the player does
    
    def advance(self):
        """ a click in the shop- go to the next one"""
        if self.phase!= "talking" and self.phase != "reacting":
            return
        if self.shown_text != self.full_text:
            self.shown_text = self.full_text
            self.typing = None
        elif self.phase == "talking":
            self.line_number += 1
            if self.line_number < len(self.lines):
                self.say(self.lines[self.line_number])
            else:
                self.phase = "waiting"          # they leave the object on the counter and wait
                self.customer.walk_to(820)
                self.message = "Walk to your workbench with the left arrow key and press E"
        else:
            self.phase = "leaving"
            self.customer.walk_to(WIDTH + 60)
            
    def interact(self):                 # E key- use this whatever the owner is standing next to....
        self.message = ""
        x = self.owner.x
        if x < 270:
            if self.phase == "waiting":
                self.go_to("bench")
            else:
                self.message = "Nothing to mend right now. Wait for a customer"
        elif 370 < x < 470:
            self.open_ledger()
        elif x > 640:
            self.go_to("shelf")
                
        
    def open_ledger(self):
        try:
            if make_ledger_chart():
                self.ledger_image = pygame.image.load(LEDGER_CHART)
                self.go_to("ledger")
            else:
                self.message = "The ledger is empty. Mend something first."
        except SaveFileError as error:
            self.message = str(error)
            
    def handle_click(self, value):
        self.message = ""
        if self.screen_name == "title":
            if value == "open":
                self.go_to("shop")
            elif value == "quit":
                self.running = False
        elif self.screen_name == "bench":
            if value == "start":
                self.go_to("bench")                             # every part is found... showing the choices
            else:
                self.pick_choice(value)
        elif self.screen_name == "ledger":
            self.go_to("shop")
        elif self.screen_name == "shelf":
            if value == "back" :
                self.go_to("shop")
            elif self.phase == "empty" or self.phase == "closed":           # mend again
                story = self.shop.stories[value]
                self.start_visit(story, story.lines_to_show(self.shop.seen_ids))
                self.go_to("shop")
            else:
                self.go_to("shop")
                self.message = "Finish with this customer first."
                
    def handle_key(self, event):
        if event.key == pygame.K_m and self.music:
            self.music_on = not self.music_on
            pygame.mixer.music.set_volume(0.35 if self.music_on else 0)
        elif event.unicode.isdigit():
            number = int(event.unicode)         # press 1, 2, 3 instead of clicking
            if 1 <= number <= len(self.buttons):
                self.handle_click(self.buttons[number - 1].value)
        elif self.screen_name == "shop":
            if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                self.advance()
            elif event.key == pygame.K_e:
                self.interact()
            elif event.key == pygame.K_ESCAPE:
                self.shop.save_game()
                self.go_to("title")
        elif event.key == pygame.K_ESCAPE and (self.screen_name == "shelf" or self.screen_name == "ledger"):
            self.go_to("shop")
            
    def spot_position(self, part_number):
        dx, dy = DAMAGE_SPOTS[part_number]
        return (BENCH_CENTRE[0] + dx, BENCH_CENTRE[1] + dy)
    def inspect(self, position):
        """A click on the object at work bench to check if it landed on damaged part or not"""
        for part_number in range(len(self.story.damages)):
            spot = self.spot_position(part_number)
            near = math.dist(position, spot) < 30
            if near and part_number not in self.found:
                self.found.append(part_number)
                self.message = f"Found it: {self.story.damages[part_number]['part'].lower()}"
                if len(self.found) == len(self.story.damages):
                    self.buttons = [Button("1. Start Mending", "start", 50, 480)]
                return
        self.message = "Nothing broken there, look for the little glints."
        
    def pick_choice(self, choice):
        if self.part_number == len(self.story.damages):         # the finishing touch
            self.result = self.shop.repair(self.story, self.picked, choice)
            self.shop.save_game()
            self.go_to("shop")
            self.phase = "returning"
            self.customer.walk_to(560)
            return
        if choice["tools"]:
            self.message = self.shop.inventory.get(choice["tools"][0]).action()
            
        # if a tool has run out, first, order more. Keep on checking, as some choices might need two tools
        while True:
            try:
                self.shop.inventory.check(self.picked + [choice])
                break
            except NotEnoughMaterials as error:
                if self.shop.order_more(error.tool.tool_id):
                    self.message = f"{error} You bought more for {ORDER_COST} coins."
                else:
                    self.message = f"{error} You do not have enough coins, so the shop next door lent you some."
        self.picked.append(choice)
        self.working = 50           # play the mending animation first
        self.buttons = []
        
    # frames
    def update(self):
        if self.screen_name == "bench" and self.working > 0:
            self.working -= 1
            if self.working == 0:
                self.part_number += 1
                self.go_to("bench")
        if self.screen_name != "shop":
            return

        keys = pygame.key.get_pressed()
        direction = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction = 1
        if direction != 0:
            self.message = ""
        self.owner.move(direction)
        if self.customer is not None:
            self.customer.update()
        if self.typing is not None:
            self.shown_text = next(self.typing, self.shown_text)    # keeps the full line when typing ends
        if self.phase == "empty":
            self.wait -= 1
            if self.wait <= 0:
                self.next_visit()
        elif self.phase == "arriving" and not self.customer.is_walking():
            self.phase = "talking"
            self.say(self.lines[0])
        elif self.phase == "returning" and not self.customer.is_walking():
            self.phase = "reacting"
            self.say(self.result[2])
            if self.chime is not None:
                self.chime.play()
        elif self.phase == "leaving" and not self.customer.is_walking():
            self.customer = None
            self.phase = "empty"
            self.wait = 120

    def hint(self):         # small line at the bottom that says what you can do where you are standing
        x = self.owner.x
        if self.phase == "talking" or self.phase == "reacting":
            return "Press Space (or click) to listen."
        if x < 270:
            if self.phase == "waiting":
                return f"Press E to start mending the {self.shop.items[self.story.object_id].name.lower()}."
            return "Your workbench."
        if 370 < x < 470:
            return "Press E to read the Shop Ledger."
        if x > 640:
            return "Press E to look at the Memory Shelf."
        if self.phase == "closed":
            return "Every customer is happy. You can still mend again from the Memory Shelf."
        return "Arrow keys to walk. E to use things. Space to listen. M for music. Esc to step outside."
    
    # drawing

    def draw_lantern(self, x, y, lit=True):         # the lantern- every memory kept makes its glow bigger and warmer
        kept = min(self.shop.lantern, 24)
        glass = (110, 96, 80)           # an unlit lantern is just dark glass
        if lit:
            draw_glow(self.screen, WARM, (x, y), 50 + kept * 5, 0.5 + kept * 0.02)
            glass = (255, 226, 160)
        pygame.draw.line(self.screen, (40, 28, 24), (x, y - 30), (x, y - 20), 3)
        pygame.draw.rect(self.screen, (40, 28, 24), (x - 14, y - 22, 28, 6))
        pygame.draw.rect(self.screen, glass, (x - 10, y - 16, 20, 30))
        pygame.draw.rect(self.screen, (40, 28, 24), (x - 10, y - 16, 20, 30), 2)
        pygame.draw.rect(self.screen, (40, 28, 24), (x - 14, y + 14, 28, 5))

    def draw_shop(self):
        self.screen.blit(self.room, (0, 0))
        if len(self.shop.seen_ids) == len(self.shop.stories):
            draw_glow(self.screen, WARM, (480, 330), 500, 0.12)        # if every story is heard, the whole shop glows
        draw_moving_things(self.screen)
        # the lantern in the window lights up just before someone walks in, and stays lit while they are here
        pygame.draw.line(self.screen, (40, 28, 24), (450, 110), (450, 130), 2)
        self.draw_lantern(450, 160, self.phase != "empty" or self.wait < 60)

        # every object you have mended sits on the Memory Shelf
        mended = sorted(self.shop.shelf)
        for i, story_id in enumerate(mended):
            item = self.shop.items[self.shop.stories[story_id].object_id]
            item.draw(self.screen, 660 + (i % 8) * 34, 136 + (i // 8) * 80, 28)

        self.owner.draw(self.screen)

        # the counter is drawn after the owner and it hides your legs when you stand behind it
        draw_shadow(self.screen, 505, 560, 320, 26)
        pygame.draw.rect(self.screen, (118, 78, 50), (370, 440, 270, 120))
        for y in (470, 503, 529):
            pygame.draw.line(self.screen, (108, 70, 45), (372, y), (637, y + 2), 1)    # wood grain
        pygame.draw.rect(self.screen, (150, 102, 66), (360, 428, 290, 14))
        for x in (382, 472, 562):
            pygame.draw.rect(self.screen, (100, 66, 42), (x, 456, 76, 88), 3)       # panels on the front
        pygame.draw.rect(self.screen, (130, 50, 50), (385, 414, 44, 14))      # the ledger book
        pygame.draw.circle(self.screen, (214, 172, 82), (624, 428), 10, draw_top_left=True, draw_top_right=True)  # shop bell
        if self.phase in ("waiting", "returning", "reacting"):
            self.shop.items[self.story.object_id].draw(self.screen, 560, 404, 56)

        if self.customer is not None:
            self.customer.draw(self.screen)

        if self.phase == "talking":
            about = f"{self.story.customer}  |  {self.story.customer.about}"
            draw_banner(self.screen, self.story.title, about, self.big_font, self.small_font)
            draw_bubble(self.screen, self.shown_text, self.full_text, self.font, int(self.customer.x), 420)
        elif self.phase == "reacting":
            score, reaction, ending = self.result
            item = self.shop.items[self.story.object_id]
            heading = f"{reaction['name']}  |  {score} / 100"
            note = f"{self.story.customer.name} paid you {payment_for(score)} coins.   Care tip: {item.care_tip()}"
            draw_banner(self.screen, heading, note, self.big_font, self.small_font)
            draw_bubble(self.screen, self.shown_text, self.full_text, self.font, int(self.customer.x), 420)

    def draw_bench(self):
        self.screen.blit(self.workbench, (0, 0))
        self.shop.items[self.story.object_id].draw(self.screen, WIDTH // 2, 340, 190)

        if self.working > 0:                # little gold sparkles going round while you work
            for i in range(6):
                angle = self.working * 0.15 + i * math.pi / 3
                spark = (WIDTH // 2 + math.cos(angle) * 140, 340 + math.sin(angle) * 70)
                pygame.draw.circle(self.screen, (255, 222, 140), spark, 4)

        ticks = pygame.time.get_ticks()
        item = self.shop.items[self.story.object_id]
        for part_number in range(len(self.story.damages)):
            spot = self.spot_position(part_number)
            if part_number in self.found:
                gold = (255, 222, 140) if part_number == self.part_number else (200, 160, 80)
                pygame.draw.circle(self.screen, gold, spot, 16, 3)
                label = self.small_font.render(self.story.damages[part_number]["part"], True, INK)
                pygame.draw.rect(self.screen, CREAM, (spot[0] + 20, spot[1] - 12, label.get_width() + 14, 24), border_radius=6)
                self.screen.blit(label, (spot[0] + 27, spot[1] - 10))
            else:                                   # a little glint that twinkles where the damage hides
                size = 3 + math.sin(ticks / 200 + part_number * 2) * 2
                draw_glow(self.screen, WARM, spot, 16, 0.5)
                pygame.draw.circle(self.screen, (255, 240, 200), spot, size)

        draw_card(self.screen, (40, 24, 880, 190))
        if len(self.found) < len(self.story.damages):
            self.screen.blit(self.big_font.render(f"Look closely at the {item.name.lower()}", True, INK), (70, 40))
            y = draw_wrapped(self.screen, item.description, self.font, INK, 70, 86, 820)
            count = f"Click the little glints to find what is broken. Found {len(self.found)} of {len(self.story.damages)}."
            draw_wrapped(self.screen, count, self.small_font, SOFT_INK, 70, y + 10, 820)
        elif self.part_number < len(self.story.damages):
            damage = self.story.damages[self.part_number]
            heading = f"Part {self.part_number + 1} of {len(self.story.damages)}: {damage['part']}"
            self.screen.blit(self.big_font.render(heading, True, INK), (70, 40))
            y = draw_wrapped(self.screen, "It's " + damage["problem"], self.font, INK, 70, 86, 820)
            draw_wrapped(self.screen, f"{self.story.customer.name} wants you to {self.story.wish}", self.small_font, SOFT_INK, 70, y + 10, 820)
        else:
            self.screen.blit(self.big_font.render("The finishing touch", True, INK), (70, 40))
            intro = self.story.finishing_touch.get("intro", "One last thing before you give it back.")
            draw_wrapped(self.screen, intro, self.font, INK, 70, 86, 820)
        if self.working == 0 and len(self.found) == len(self.story.damages):
            self.screen.blit(self.font.render("What will you do?", True, LIGHT), (50, 446))

    def draw(self):
        if self.screen_name == "title":
            self.screen.blit(self.street, (0, 0))
            self.draw_lantern(742, 320)
            title = self.title_font.render("Memory Lane", True, LIGHT)
            self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 36))
            subtitle = self.font.render("home of the golden seams", True, LIGHT)
            self.screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 96))
            stats = self.small_font.render(f"Memories kept: {self.shop.lantern}     Coins: {self.shop.coins}", True, WARM)
            self.screen.blit(stats, (WIDTH // 2 - stats.get_width() // 2, 130))

        elif self.screen_name == "shop":
            self.draw_shop()

        elif self.screen_name == "bench":
            self.draw_bench()

        else:                               # shelf or ledger: a paper card over the shop
            self.screen.blit(self.room, (0, 0))
            draw_card(self.screen, (30, 20, 900, 620))
            if self.screen_name == "ledger":
                self.screen.blit(self.ledger_image, (50, 40))
            else:
                self.screen.blit(self.big_font.render("Memory Shelf", True, INK), (60, 34))
                hint = f"Best score and endings found. Overjoyed customers: {len(self.shop.perfect_repairs())}. Click one to mend it again."
                if not self.shop.shelf:
                    hint = "Nothing on the shelf yet. Mend something first."
                self.screen.blit(self.small_font.render(hint, True, SOFT_INK), (60, 82))

        for button in self.buttons:
            if self.screen_name == "shelf":
                button.draw(self.screen, self.small_font)
            else:
                button.draw(self.screen, self.font)

        bottom_line = self.message
        if bottom_line == "" and self.screen_name == "shop":
            bottom_line = self.hint()
        if bottom_line:
            note = self.small_font.render(bottom_line, True, WARM)
            pygame.draw.rect(self.screen, (34, 24, 20), (40, HEIGHT - 36, note.get_width() + 20, 28), border_radius=8)
            self.screen.blit(note, (50, HEIGHT - 30))
            
    
    # main loop
    
    def run(self):
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.screen_name == "shop":
                        self.advance()
                    elif self.screen_name == "bench" and len(self.found) < len(self.story.damages):
                        self.inspect(event.pos)
                    for button in self.buttons:
                        if button.is_clicked(event.pos):
                            self.handle_click(button.value)
                            break                   # buttons changed
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event)
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)
        self.shop.save_game()
        pygame.quit()
        
# The shop ledger chart

def make_chime():
    """ The bell when a customer comes back for their object.. made with numpy file"""
    if pygame.mixer.get_init() is None:
        return None             # no speaker found
    rate, size, channels = pygame.mixer.get_init()
    moments = np.linspace(0, 1.5, int(rate * 1.5))
    wave = np.sin( 2 * np.pi * 660 * moments) + 0.4 * np.sin( 2 * np.pi * 990 * moments)
    wave = wave * np.exp(-3 * moments)              # the sound fades out like a bell
    sound = (wave * 6000).astype(np.int16)
    
    if channels == 2:
        sound = np.column_stack((sound, sound))         # stereo needs the sound twice, both left and right
    return pygame.sndarray.make_sound(sound)

def start_music():
    try:
        pygame.mixer.music.load(MUSIC_FILE)
    except (pygame.error, FileNotFoundError):
        return False                                # game still works without music
    pygame.mixer.music.set_volume(0.35)
    pygame.mixer.music.play(loops =-1)                  # -1 = repeat forever
    return True

def make_ledger_chart():
    """read the repairs.csv with pandas and save a chart as ledger.png
    returns false when there is no repairs yet"""
    if not os.path.exists(LEDGER_FILE):
        return False
    try:
        repairs = pd.read_csv(LEDGER_FILE)
    except pd.errors.ParserError:
        raise SaveFileError("repairs.csv is damaged. Delete the save folder to start a new ledger")
    if repairs.empty:
        return False
    if "best_choices" not in repairs.columns:
        raise SaveFileError("repairs.csv is from an older version. Delete the save folder to start a new ledger.")
    
    # times each reaction happend, same order as in game_data.json
    reaction_names = [reaction["name"] for reaction in read_data("reactions")]
    counts = repairs["reaction"].value_counts().reindex(reaction_names, fill_value = 0)
    average = repairs["score"].mean()
    
    #How many times each object was mended, object names, not the ids
    names = {item["id"]: item["name"] for item in read_data("items")}
    objects = repairs["object"].map(names).value_counts()
    
    figure, ((objects_chart, left), (middle, right)) = plt.subplots(2, 2, figsize=(8.6, 5.7))
    figure.patch.set_facecolor("#faf3e6")
    for chart in (objects_chart, left, middle, right):
        chart.set_facecolor("#faf3e6")              # same paper color as the card behind it
        
    objects_chart.barh(objects.index, objects.values, color= "#8c6446")
    objects_chart.invert_yaxis()            # the most mended object on top
    objects_chart.tick_params(axis = "y", labelsize = 8)
    objects_chart.set_title("Objects mended~")
    objects_chart.set_xlabel("times")
    left.barh(reaction_names, counts, color = "#c8963c")
    left.invert_yaxis()                 # overjoyed on top
    left.set_title("How customers felt~")
    left.set_xlabel("Customers~")
    
    repair_numbers = range(1, len(repairs) + 1)
    middle.plot(repair_numbers, repairs["score"], marker = "o", color= "#3c2d23")
    middle.axhline(average, color = "#c8963c", linestyle= "--", label = f"average {average: .0f}")
    middle.set_ylim(0, 105)
    middle.set_title("Score Of Every Repair")
    middle.set_xlabel("Repair Number")
    middle.legend()
    
    # Each repair has 3 parts
    
    their_way = repairs["best_choices"].sum()
    other_way = len(repairs) * 3 - their_way
    right.pie([their_way, other_way], labels= ["their way", "another way"], colors = ["#c8963c", "#d8cbb8"], autopct = "%.0f%%")
    right.set_title("Mended the way\nthey wished")
    
    figure.suptitle(f"Shop Ledger: {len(repairs)} repairs so far")
    figure.tight_layout()
    figure.savefig(LEDGER_CHART, dpi = 100)
    plt.close(figure)
    return True

if __name__ == "__main__":
    Game().run()