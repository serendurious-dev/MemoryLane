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
        return "Clay chips easily. If it holds food, only use food_ safe materials."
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
        
# Coonects the class writen in game_data.json to the real claa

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
    for entry in read_data("Items"):
        item_class = ITEM_CLASSES[entry["class"]]
        item = item_class(entry["id"], entry["name"], entry["description"])
        items[item.item_id] = item
    return items

# Tools

class Tool:                                     # One tool on the workbench
    def __init__(self, tool_id, name, stock):
        self,tool_id = tool_id
        self.name = name
        self.stock = stock                      # the underscore- you shouldn't touch it directly, use the methods below
        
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
    
# Coonecrs the group in game_data.json to the class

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
        self.lines = data["wish"]
        self.lines= data["story"]
        self.linked = data.get("linked")    # the story that's linked with each other i.e Kluen and Dao
        self.damages = data["damages"]
        self.finishing_touch = data["finishing_touch"]
        self.endings= data["endings"]
        
    def lines_to_show(self, mended_ids):    # The story lines
        lines = list(self.lines)
        if self.linked and self.linked["if_mended"] in mended_ids:
            lines.append(self.linked["ectra_line"])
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
    unseen = [story for story in stories.value() if story.story_id not in seen_ids]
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
        writer.writerow([customer_name, object_id, score, reaction_name. best_choices])
        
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
        """sometimes a customer who wasn't completely satiesfied with your work, comes back, to let you try again"""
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
    
    def perfect_repairs(self):                  # only the stories where the customers hwre overjoyed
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

WIDTH = 1280
HEIGHT = 720

CREAM= (250, 243, 230)
INK = (60, 45, 35)
SOFT_INK = (130, 110, 95)
GOLD = (190, 135, 50)
LIGHT = (250, 232, 200)                     # Text on the dark wood and the evening sky
WARM = (255, 200, 130)                      # lamp and lantern light
BUTTON = (240, 226, 200)
BUTTON_HOVER = (255, 222, 160)