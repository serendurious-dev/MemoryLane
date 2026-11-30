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
        
        