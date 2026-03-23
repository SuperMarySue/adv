import pygame
import math
import random
import sys
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional

pygame.init()
pygame.mixer.init()

def get_chinese_font(size: int = 36):
    chinese_fonts = ["simhei", "simsun", "microsoftyahei", "msyh", "arial"]
    
    for font_name in chinese_fonts:
        try:
            return pygame.font.SysFont(font_name, size)
        except:
            continue
    
    return pygame.font.Font(None, size)

def generate_sound(frequency: int, duration: float, volume: float = 0.3) -> pygame.mixer.Sound:
    sample_rate = 44100
    num_samples = int(sample_rate * duration)
    
    buf = bytearray()
    for i in range(num_samples):
        t = i / sample_rate
        value = int(127 + 127 * math.sin(2 * math.pi * frequency * t))
        
        attack = min(1.0, i / (sample_rate * 0.01))
        decay = max(0.0, 1.0 - (i - sample_rate * 0.1) / (sample_rate * (duration - 0.1)))
        envelope = min(attack, decay) if i > sample_rate * 0.1 else attack
        
        value = int(127 + (value - 127) * envelope * volume)
        buf.append(value)
    
    return pygame.mixer.Sound(buffer=bytes(buf))

def generate_noise(duration: float, volume: float = 0.3) -> pygame.mixer.Sound:
    sample_rate = 44100
    num_samples = int(sample_rate * duration)
    
    buf = bytearray()
    for i in range(num_samples):
        value = int(127 + 127 * (random.random() * 2 - 1) * volume)
        buf.append(value)
    
    return pygame.mixer.Sound(buffer=bytes(buf))

class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.music_playing = False
        self._generate_sounds()
    
    def _generate_sounds(self):
        self.sounds['attack'] = generate_sound(800, 0.15, 0.3)
        self.sounds['hit'] = generate_sound(200, 0.1, 0.4)
        self.sounds['pickup'] = generate_sound(600, 0.2, 0.3)
        self.sounds['boss_death'] = generate_sound(150, 1.0, 0.5)
        self.sounds['use_item'] = generate_sound(1000, 0.3, 0.3)
        self.sounds['step'] = generate_noise(0.05, 0.1)
        self.sounds['fireball'] = generate_sound(400, 0.3, 0.3)
    
    def play(self, sound_name: str):
        if sound_name in self.sounds:
            self.sounds[sound_name].play()
    
    def play_music(self):
        if not self.music_playing:
            self.music_playing = True
    
    def stop_music(self):
        self.music_playing = False

SCREEN_WIDTH = 900
SCREEN_HEIGHT = 700
FPS = 60

GRID_SIZE = 15
CELL_SIZE = 50
MAP_WIDTH = GRID_SIZE * CELL_SIZE
MAP_HEIGHT = GRID_SIZE * CELL_SIZE

MAP_OFFSET_X = (SCREEN_WIDTH - MAP_WIDTH) // 2
MAP_OFFSET_Y = (SCREEN_HEIGHT - MAP_HEIGHT) // 2

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
LIGHT_GRAY = (192, 192, 192)
RED = (255, 0, 0)
DARK_RED = (139, 0, 0)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 128, 0)
BLUE = (0, 0, 255)
LIGHT_BLUE = (135, 206, 250)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
BROWN = (139, 69, 19)
GOLD = (255, 215, 0)

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    PAUSED = 3
    GAME_OVER = 4
    VICTORY = 5
    INSTRUCTIONS = 6

class TileType(Enum):
    FLOOR = 0
    WALL = 1
    TRAP = 2

class MonsterType(Enum):
    SLIME = 1
    SKELETON = 2
    MAGE = 3
    BOSS = 4

class ItemType(Enum):
    HEALTH_POTION = 1
    WEAPON_UPGRADE = 2
    ARMOR = 3

@dataclass
class Item:
    item_type: ItemType
    x: float
    y: float
    
    def get_name(self) -> str:
        names = {
            ItemType.HEALTH_POTION: "Health Potion",
            ItemType.WEAPON_UPGRADE: "Weapon Upgrade",
            ItemType.ARMOR: "Armor"
        }
        return names.get(self.item_type, "Unknown")
    
    def get_color(self) -> Tuple[int, int, int]:
        colors = {
            ItemType.HEALTH_POTION: RED,
            ItemType.WEAPON_UPGRADE: GOLD,
            ItemType.ARMOR: LIGHT_BLUE
        }
        return colors.get(self.item_type, WHITE)

class DamageNumber:
    def __init__(self, x: float, y: float, damage: int, is_critical: bool = False):
        self.x = x
        self.y = y
        self.damage = damage
        self.lifetime = 60
        self.velocity_y = -1
        self.is_critical = is_critical
        
    def update(self):
        self.y += self.velocity_y
        self.lifetime -= 1
        
    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int):
        if self.lifetime > 0:
            alpha = min(255, self.lifetime * 4)
            color = YELLOW if self.is_critical else RED
            font = pygame.font.Font(None, 36 if self.is_critical else 24)
            text = font.render(str(self.damage), True, color)
            text.set_alpha(alpha)
            screen.blit(text, (self.x + offset_x - text.get_width()//2, self.y + offset_y))

class Particle:
    def __init__(self, x: float, y: float, color: Tuple[int, int, int], velocity: Tuple[float, float], lifetime: int):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= 1
        
    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int):
        if self.lifetime > 0:
            alpha = int(255 * (self.lifetime / self.max_lifetime))
            size = max(1, int(4 * (self.lifetime / self.max_lifetime)))
            color_with_alpha = (*self.color[:3], alpha)
            pygame.draw.circle(screen, self.color, (int(self.x + offset_x), int(self.y + offset_y)), size)

class SlashEffect:
    def __init__(self, x: float, y: float, angle: float):
        self.x = x
        self.y = y
        self.angle = angle
        self.lifetime = 15
        self.max_lifetime = 15
        self.length = 40
        
    def update(self):
        self.lifetime -= 1
        
    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int):
        if self.lifetime > 0:
            alpha = int(255 * (self.lifetime / self.max_lifetime))
            start_angle = self.angle - 0.5
            end_angle = self.angle + 0.5
            
            points = []
            for a in [start_angle, end_angle]:
                px = self.x + math.cos(a) * self.length + offset_x
                py = self.y + math.sin(a) * self.length + offset_y
                points.append((px, py))
            
            center = (self.x + offset_x, self.y + offset_y)
            if len(points) >= 2:
                pygame.draw.polygon(screen, (*WHITE[:3], alpha), [center, points[0], points[1]])

class Monster:
    def __init__(self, monster_type: MonsterType, x: float, y: float):
        self.monster_type = monster_type
        self.x = x
        self.y = y
        self.hit_flash = 0
        self.dead = False
        
        stats = {
            MonsterType.SLIME: {"hp": 30, "atk": 8, "speed": 1.5, "radius": 15, "color": GREEN},
            MonsterType.SKELETON: {"hp": 50, "atk": 15, "speed": 2, "radius": 18, "color": LIGHT_GRAY},
            MonsterType.MAGE: {"hp": 40, "atk": 20, "speed": 1.8, "radius": 16, "color": PURPLE},
            MonsterType.BOSS: {"hp": 200, "atk": 25, "speed": 1.5, "radius": 30, "color": DARK_RED}
        }
        
        stats_data = stats[monster_type]
        self.max_hp = stats_data["hp"]
        self.hp = self.max_hp
        self.attack = stats_data["atk"]
        self.speed = stats_data["speed"]
        self.radius = stats_data["radius"]
        self.color = stats_data["color"]
        
        self.attack_cooldown = 0
        self.attack_range = 50 if monster_type != MonsterType.MAGE else 200
        self.detection_range = 250
        
    def take_damage(self, damage: int) -> bool:
        self.hp -= damage
        self.hit_flash = 10
        if self.hp <= 0:
            self.dead = True
            return True
        return False
    
    def update(self, player, walls: List[pygame.Rect], all_monsters: List['Monster']):
        if self.dead:
            return
            
        if self.hit_flash > 0:
            self.hit_flash -= 1
            
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            
        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance < self.detection_range and distance > 0:
            dx /= distance
            dy /= distance
            
            new_x = self.x + dx * self.speed
            new_y = self.y + dy * self.speed
            
            monster_rect = pygame.Rect(new_x - self.radius, new_y - self.radius, 
                                      self.radius * 2, self.radius * 2)
            
            collision = False
            for wall in walls:
                if monster_rect.colliderect(wall):
                    collision = True
                    break
            
            for other in all_monsters:
                if other != self and not other.dead:
                    other_rect = pygame.Rect(other.x - other.radius, other.y - other.radius,
                                           other.radius * 2, other.radius * 2)
                    if monster_rect.colliderect(other_rect):
                        collision = True
                        break
            
            if not collision:
                self.x = new_x
                self.y = new_y
    
    def can_attack(self, player) -> bool:
        if self.attack_cooldown > 0:
            return False
        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        return distance <= self.attack_range
    
    def attack_player(self, player):
        self.attack_cooldown = 60
        return self.attack
    
    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int):
        if self.dead:
            return
            
        color = WHITE if self.hit_flash > 0 else self.color
        
        if self.monster_type == MonsterType.SLIME:
            pygame.draw.ellipse(screen, color, 
                              (self.x - self.radius + offset_x, self.y - self.radius//2 + offset_y,
                               self.radius * 2, self.radius))
            pygame.draw.circle(screen, BLACK, (int(self.x + offset_x - 5), int(self.y + offset_y - 5)), 3)
            pygame.draw.circle(screen, BLACK, (int(self.x + offset_x + 5), int(self.y + offset_y - 5)), 3)
        elif self.monster_type == MonsterType.SKELETON:
            pygame.draw.circle(screen, color, (int(self.x + offset_x), int(self.y + offset_y)), self.radius)
            pygame.draw.line(screen, BLACK, (self.x + offset_x, self.y - self.radius//2 + offset_y),
                           (self.x + offset_x, self.y + self.radius//2 + offset_y), 2)
            pygame.draw.circle(screen, BLACK, (int(self.x + offset_x - 6), int(self.y + offset_y - 5)), 4)
            pygame.draw.circle(screen, BLACK, (int(self.x + offset_x + 6), int(self.y + offset_y - 5)), 4)
        elif self.monster_type == MonsterType.MAGE:
            pygame.draw.polygon(screen, color, [
                (self.x + offset_x, self.y - self.radius + offset_y),
                (self.x - self.radius + offset_x, self.y + self.radius + offset_y),
                (self.x + self.radius + offset_x, self.y + self.radius + offset_y)
            ])
            pygame.draw.circle(screen, YELLOW, (int(self.x + offset_x), int(self.y + offset_y)), 5)
        elif self.monster_type == MonsterType.BOSS:
            pygame.draw.rect(screen, color, 
                           (self.x - self.radius + offset_x, self.y - self.radius + offset_y,
                            self.radius * 2, self.radius * 2))
            pygame.draw.circle(screen, RED, (int(self.x + offset_x - 10), int(self.y + offset_y - 5)), 6)
            pygame.draw.circle(screen, RED, (int(self.x + offset_x + 10), int(self.y + offset_y - 5)), 6)
            pygame.draw.rect(screen, BLACK, (self.x - 15 + offset_x, self.y + 10 + offset_y, 30, 8))
        
        hp_ratio = self.hp / self.max_hp
        hp_width = self.radius * 2
        pygame.draw.rect(screen, RED, (self.x - self.radius + offset_x, self.y - self.radius - 8 + offset_y,
                                      hp_width, 4))
        pygame.draw.rect(screen, GREEN, (self.x - self.radius + offset_x, self.y - self.radius - 8 + offset_y,
                                        hp_width * hp_ratio, 4))

class Fireball:
    def __init__(self, x: float, y: float, target_x: float, target_y: float, damage: int):
        self.x = x
        self.y = y
        self.damage = damage
        self.speed = 4
        dx = target_x - x
        dy = target_y - y
        distance = math.sqrt(dx * dx + dy * dy)
        if distance > 0:
            self.vx = (dx / distance) * self.speed
            self.vy = (dy / distance) * self.speed
        else:
            self.vx = 0
            self.vy = 0
        self.radius = 8
        self.dead = False
        
    def update(self, walls: List[pygame.Rect]):
        self.x += self.vx
        self.y += self.vy
        
        fireball_rect = pygame.Rect(self.x - self.radius, self.y - self.radius,
                                   self.radius * 2, self.radius * 2)
        for wall in walls:
            if fireball_rect.colliderect(wall):
                self.dead = True
                return
                
        if self.x < 0 or self.x > MAP_WIDTH or self.y < 0 or self.y > MAP_HEIGHT:
            self.dead = True
    
    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int):
        if not self.dead:
            pygame.draw.circle(screen, ORANGE, (int(self.x + offset_x), int(self.y + offset_y)), self.radius)
            pygame.draw.circle(screen, YELLOW, (int(self.x + offset_x), int(self.y + offset_y)), self.radius // 2)

class Player:
    def __init__(self):
        self.x = MAP_WIDTH // 2
        self.y = MAP_HEIGHT // 2
        self.radius = 15
        
        self.max_hp = 100
        self.hp = self.max_hp
        self.base_attack = 25
        self.attack_bonus = 0
        self.attack_speed = 1.5
        self.move_speed = 5
        
        self.has_armor = False
        self.inventory: List[Optional[Item]] = [None, None, None]
        
        self.attack_cooldown = 0
        self.attack_range = 60
        self.hit_flash = 0
        
    @property
    def attack(self) -> int:
        return self.base_attack + self.attack_bonus
    
    def get_attack_cooldown_max(self) -> int:
        return int(60 / self.attack_speed)
    
    def take_damage(self, damage: int):
        if self.has_armor:
            damage = int(damage * 0.8)
        self.hp -= damage
        self.hit_flash = 10
        if self.hp < 0:
            self.hp = 0
            
    def heal(self, amount: int):
        self.hp = min(self.max_hp, self.hp + amount)
        
    def add_item(self, item: Item) -> bool:
        for i in range(len(self.inventory)):
            if self.inventory[i] is None:
                self.inventory[i] = item
                return True
        return False
    
    def use_item(self, slot: int):
        if 0 <= slot < len(self.inventory) and self.inventory[slot] is not None:
            item = self.inventory[slot]
            if item.item_type == ItemType.HEALTH_POTION:
                self.heal(30)
            elif item.item_type == ItemType.WEAPON_UPGRADE:
                self.attack_bonus += 10
            elif item.item_type == ItemType.ARMOR:
                self.has_armor = True
            self.inventory[slot] = None
            
    def update(self, keys, walls: List[pygame.Rect]):
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            
        if self.hit_flash > 0:
            self.hit_flash -= 1
            
        dx = 0
        dy = 0
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy = -self.move_speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy = self.move_speed
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -self.move_speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = self.move_speed
            
        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707
            
        new_x = self.x + dx
        new_y = self.y + dy
        
        player_rect = pygame.Rect(new_x - self.radius, new_y - self.radius,
                                 self.radius * 2, self.radius * 2)
        
        collision = False
        for wall in walls:
            if player_rect.colliderect(wall):
                collision = True
                break
                
        if not collision:
            self.x = max(self.radius, min(MAP_WIDTH - self.radius, new_x))
            self.y = max(self.radius, min(MAP_HEIGHT - self.radius, new_y))
            
    def attack_at(self, mouse_x: float, mouse_y: float, offset_x: int, offset_y: int) -> Optional[Tuple[float, float, float, float]]:
        if self.attack_cooldown > 0:
            return None
            
        self.attack_cooldown = self.get_attack_cooldown_max()
        
        world_mouse_x = mouse_x - offset_x
        world_mouse_y = mouse_y - offset_y
        
        angle = math.atan2(world_mouse_y - self.y, world_mouse_x - self.x)
        
        return (self.x, self.y, angle, self.attack)
    
    def draw(self, screen: pygame.Surface, offset_x: int, offset_y: int):
        color = RED if self.hit_flash > 0 else BLUE
        pygame.draw.circle(screen, color, (int(self.x + offset_x), int(self.y + offset_y)), self.radius)
        
        pygame.draw.circle(screen, LIGHT_BLUE, (int(self.x + offset_x - 4), int(self.y + offset_y - 4)), 4)
        pygame.draw.circle(screen, LIGHT_BLUE, (int(self.x + offset_x + 4), int(self.y + offset_y - 4)), 4)
        
        if self.has_armor:
            pygame.draw.circle(screen, GOLD, (int(self.x + offset_x), int(self.y + offset_y)), self.radius + 3, 2)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Dungeon Crawler - Roguelike")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        self.state = GameState.MENU
        self.current_level = 1
        self.max_levels = 3
        
        self.player = Player()
        self.map_data: List[List[TileType]] = []
        self.walls: List[pygame.Rect] = []
        self.traps: List[pygame.Rect] = []
        self.monsters: List[Monster] = []
        self.items: List[Item] = []
        self.damage_numbers: List[DamageNumber] = []
        self.particles: List[Particle] = []
        self.slash_effects: List[SlashEffect] = []
        self.fireballs: List[Fireball] = []
        
        self.room_types = []
        self.current_room = 0
        self.boss_defeated = False
        
        self.load_maps()
        
    def load_maps(self):
        self.maps = []
        
        map1 = [
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,1,1,1,0,1,1,1,1,1],
            [1,1,1,0,1,1,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,1,1,0,1,1,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,1,1,1,0,1,1,1,1,1],
            [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
        ]
        
        map2 = [
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
            [1,0,0,0,1,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,1,1,1,0,1],
            [1,1,1,0,1,1,1,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,1,1,1,0,1],
            [1,1,1,0,1,1,1,0,0,0,1,0,0,0,1],
            [1,0,0,0,0,0,1,0,0,0,1,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,0,1,0,0,0,1,0,0,0,1],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
        ]
        
        map3 = [
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,1,1,0,0,0,0,0,0,0,1,1,0,1],
            [1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,1,1,0,1,1,0,0,0,0,1],
            [1,0,0,0,0,1,0,0,0,1,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,0,0,0,1,0,0,0,1,0,0,0,0,1],
            [1,0,0,0,0,1,1,0,1,1,0,0,0,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
            [1,0,1,1,0,0,0,0,0,0,0,1,1,0,1],
            [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
        ]
        
        self.maps = [map1, map2, map3]
        
    def init_level(self):
        self.map_data = []
        self.walls = []
        self.traps = []
        self.monsters = []
        self.items = []
        self.damage_numbers = []
        self.particles = []
        self.slash_effects = []
        self.fireballs = []
        self.boss_defeated = False
        
        map_template = self.maps[(self.current_level - 1) % len(self.maps)]
        
        for y in range(GRID_SIZE):
            row = []
            for x in range(GRID_SIZE):
                tile = TileType.FLOOR
                if map_template[y][x] == 1:
                    tile = TileType.WALL
                    self.walls.append(pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE))
                elif map_template[y][x] == 2:
                    tile = TileType.TRAP
                    self.traps.append(pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE))
                row.append(tile)
            self.map_data.append(row)
        
        self.player.x = CELL_SIZE * 1.5
        self.player.y = CELL_SIZE * 1.5
        
        self.spawn_monsters()
        
    def spawn_monsters(self):
        spawn_points = []
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if self.map_data[y][x] == TileType.FLOOR:
                    px = x * CELL_SIZE + CELL_SIZE // 2
                    py = y * CELL_SIZE + CELL_SIZE // 2
                    dist_to_player = math.sqrt((px - self.player.x)**2 + (py - self.player.y)**2)
                    if dist_to_player > 150:
                        spawn_points.append((px, py))
        
        random.shuffle(spawn_points)
        
        if self.current_level == self.max_levels:
            if spawn_points:
                px, py = spawn_points[0]
                self.monsters.append(Monster(MonsterType.BOSS, px, py))
                spawn_points = spawn_points[1:]
        
        monster_count = 5 + self.current_level * 2
        for i in range(min(monster_count, len(spawn_points))):
            px, py = spawn_points[i]
            roll = random.random()
            if roll < 0.4:
                monster_type = MonsterType.SLIME
            elif roll < 0.7:
                monster_type = MonsterType.SKELETON
            else:
                monster_type = MonsterType.MAGE
            self.monsters.append(Monster(monster_type, px, py))
    
    def spawn_item(self, x: float, y: float):
        if random.random() < 0.3:
            roll = random.random()
            if roll < 0.5:
                item_type = ItemType.HEALTH_POTION
            elif roll < 0.8:
                item_type = ItemType.WEAPON_UPGRADE
            else:
                item_type = ItemType.ARMOR
            self.items.append(Item(item_type, x, y))
    
    def create_death_particles(self, x: float, y: float, color: Tuple[int, int, int]):
        for _ in range(10):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 3)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            lifetime = random.randint(20, 40)
            self.particles.append(Particle(x, y, color, (vx, vy), lifetime))
    
    def check_attack_hit(self, attack_end_x: float, attack_end_y: float) -> List[Monster]:
        hit_monsters = []
        for monster in self.monsters:
            if monster.dead:
                continue
            dx = attack_end_x - monster.x
            dy = attack_end_y - monster.y
            distance = math.sqrt(dx * dx + dy * dy)
            if distance <= monster.radius + 20:
                hit_monsters.append(monster)
        return hit_monsters
    
    def update(self):
        if self.state != GameState.PLAYING:
            return
            
        keys = pygame.key.get_pressed()
        self.player.update(keys, self.walls)
        
        player_rect = pygame.Rect(self.player.x - self.player.radius, 
                                 self.player.y - self.player.radius,
                                 self.player.radius * 2, self.player.radius * 2)
        
        for trap in self.traps:
            if player_rect.colliderect(trap):
                self.player.take_damage(10)
                self.damage_numbers.append(DamageNumber(self.player.x, self.player.y - 20, 10))
        
        for monster in self.monsters:
            monster.update(self.player, self.walls, self.monsters)
            
            if monster.can_attack(self.player):
                damage = monster.attack_player(self.player)
                
                if monster.monster_type == MonsterType.MAGE:
                    self.fireballs.append(Fireball(monster.x, monster.y, 
                                                  self.player.x, self.player.y, damage))
                else:
                    self.player.take_damage(damage)
                    self.damage_numbers.append(DamageNumber(self.player.x, self.player.y - 20, damage))
        
        for fireball in self.fireballs[:]:
            fireball.update(self.walls)
            if fireball.dead:
                self.fireballs.remove(fireball)
                continue
            
            dx = self.player.x - fireball.x
            dy = self.player.y - fireball.y
            distance = math.sqrt(dx * dx + dy * dy)
            if distance <= self.player.radius + fireball.radius:
                self.player.take_damage(fireball.damage)
                self.damage_numbers.append(DamageNumber(self.player.x, self.player.y - 20, fireball.damage))
                fireball.dead = True
                self.fireballs.remove(fireball)
        
        for item in self.items[:]:
            item_rect = pygame.Rect(item.x - 10, item.y - 10, 20, 20)
            if player_rect.colliderect(item_rect):
                if self.player.add_item(item):
                    self.items.remove(item)
        
        for effect in self.slash_effects[:]:
            effect.update()
            if effect.lifetime <= 0:
                self.slash_effects.remove(effect)
        
        for particle in self.particles[:]:
            particle.update()
            if particle.lifetime <= 0:
                self.particles.remove(particle)
        
        for dmg_num in self.damage_numbers[:]:
            dmg_num.update()
            if dmg_num.lifetime <= 0:
                self.damage_numbers.remove(dmg_num)
        
        if self.player.hp <= 0:
            self.state = GameState.GAME_OVER
            
        if self.boss_defeated:
            if self.current_level < self.max_levels:
                self.current_level += 1
                self.init_level()
            else:
                self.state = GameState.VICTORY
    
    def draw_map(self):
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                tile = self.map_data[y][x]
                rect = pygame.Rect(MAP_OFFSET_X + x * CELL_SIZE, MAP_OFFSET_Y + y * CELL_SIZE, 
                                 CELL_SIZE, CELL_SIZE)
                
                if tile == TileType.FLOOR:
                    color = DARK_GRAY
                elif tile == TileType.WALL:
                    color = GRAY
                else:
                    color = DARK_RED
                    
                pygame.draw.rect(self.screen, color, rect)
                pygame.draw.rect(self.screen, BLACK, rect, 1)
                
                if tile == TileType.TRAP:
                    cx = MAP_OFFSET_X + x * CELL_SIZE + CELL_SIZE // 2
                    cy = MAP_OFFSET_Y + y * CELL_SIZE + CELL_SIZE // 2
                    pygame.draw.circle(self.screen, RED, (cx, cy), 5)
    
    def draw_ui(self):
        hp_ratio = self.player.hp / self.player.max_hp
        pygame.draw.rect(self.screen, RED, (20, 20, 200, 20))
        pygame.draw.rect(self.screen, GREEN, (20, 20, int(200 * hp_ratio), 20))
        pygame.draw.rect(self.screen, WHITE, (20, 20, 200, 20), 2)
        
        hp_text = self.small_font.render(f"{self.player.hp}/{self.player.max_hp}", True, WHITE)
        self.screen.blit(hp_text, (100, 22))
        
        level_text = self.font.render(f"Floor {self.current_level}/{self.max_levels}", True, WHITE)
        self.screen.blit(level_text, (SCREEN_WIDTH // 2 - level_text.get_width() // 2, 20))
        
        atk_text = self.small_font.render(f"ATK: {self.player.attack}", True, WHITE)
        self.screen.blit(atk_text, (20, 50))
        
        if self.player.has_armor:
            armor_text = self.small_font.render("Armor: Equipped", True, LIGHT_BLUE)
            self.screen.blit(armor_text, (20, 75))
        
        inv_text = self.font.render("Inventory (1-3):", True, WHITE)
        self.screen.blit(inv_text, (SCREEN_WIDTH - 250, 20))
        
        for i in range(3):
            slot_rect = pygame.Rect(SCREEN_WIDTH - 250 + i * 70, 50, 60, 60)
            pygame.draw.rect(self.screen, DARK_GRAY, slot_rect)
            pygame.draw.rect(self.screen, WHITE, slot_rect, 2)
            
            slot_num = self.small_font.render(str(i + 1), True, GRAY)
            self.screen.blit(slot_num, (slot_rect.x + 5, slot_rect.y + 5))
            
            if self.player.inventory[i] is not None:
                item = self.player.inventory[i]
                pygame.draw.circle(self.screen, item.get_color(), 
                                 (slot_rect.centerx, slot_rect.centery), 20)
                
        if self.state == GameState.PAUSED:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            
            pause_text = self.font.render("PAUSED", True, WHITE)
            self.screen.blit(pause_text, (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, 
                                         SCREEN_HEIGHT // 2 - 50))
            
            hint_text = self.small_font.render("Press P to continue", True, GRAY)
            self.screen.blit(hint_text, (SCREEN_WIDTH // 2 - hint_text.get_width() // 2, 
                                        SCREEN_HEIGHT // 2 + 20))
    
    def draw(self):
        self.screen.fill(BLACK)
        
        if self.state == GameState.MENU:
            self.draw_menu()
        elif self.state == GameState.INSTRUCTIONS:
            self.draw_instructions()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.state == GameState.VICTORY:
            self.draw_victory()
        else:
            self.draw_map()
            
            for item in self.items:
                pygame.draw.circle(self.screen, item.get_color(), 
                                 (int(item.x + MAP_OFFSET_X), int(item.y + MAP_OFFSET_Y)), 8)
            
            self.player.draw(self.screen, MAP_OFFSET_X, MAP_OFFSET_Y)
            
            for monster in self.monsters:
                monster.draw(self.screen, MAP_OFFSET_X, MAP_OFFSET_Y)
            
            for fireball in self.fireballs:
                fireball.draw(self.screen, MAP_OFFSET_X, MAP_OFFSET_Y)
            
            for effect in self.slash_effects:
                effect.draw(self.screen, MAP_OFFSET_X, MAP_OFFSET_Y)
            
            for particle in self.particles:
                particle.draw(self.screen, MAP_OFFSET_X, MAP_OFFSET_Y)
            
            for dmg_num in self.damage_numbers:
                dmg_num.draw(self.screen, MAP_OFFSET_X, MAP_OFFSET_Y)
            
            self.draw_ui()
        
        pygame.display.flip()
    
    def draw_menu(self):
        title = pygame.font.Font(None, 72).render("地牢冒险", True, GOLD)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 150))
        
        subtitle = self.small_font.render("Roguelike Dungeon Crawler", True, GRAY)
        self.screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, 220))
        
        options = [
            ("开始游戏", GameState.PLAYING),
            ("操作说明", GameState.INSTRUCTIONS),
            ("退出游戏", None)
        ]
        
        for i, (text, _) in enumerate(options):
            color = WHITE if i == 0 else GRAY
            option_text = self.font.render(text, True, color)
            self.screen.blit(option_text, (SCREEN_WIDTH // 2 - option_text.get_width() // 2, 
                                          350 + i * 60))
    
    def draw_instructions(self):
        title = self.font.render("操作说明", True, WHITE)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 50))
        
        instructions = [
            "",
            "移动: WASD 或 方向键",
            "攻击: 鼠标左键 (向鼠标方向挥砍)",
            "使用道具: 数字键 1-3",
            "暂停: P键",
            "",
            "道具说明:",
            "  血瓶 - 恢复30点生命值",
            "  武器升级 - 永久增加10点攻击力",
            "  护甲 - 减少20%受到的伤害",
            "",
            "怪物说明:",
            "  史莱姆 - 死亡时会分裂",
            "  骷髅战士 - 近战攻击",
            "  法师 - 远程火球攻击",
            "  BOSS - 每层最终敌人",
            "",
            "按 ESC 返回主菜单"
        ]
        
        for i, line in enumerate(instructions):
            text = self.small_font.render(line, True, WHITE)
            self.screen.blit(text, (100, 100 + i * 25))
    
    def draw_game_over(self):
        title = pygame.font.Font(None, 72).render("游戏结束", True, RED)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 200))
        
        level_text = self.font.render(f"到达第 {self.current_level} 层", True, WHITE)
        self.screen.blit(level_text, (SCREEN_WIDTH // 2 - level_text.get_width() // 2, 300))
        
        hint_text = self.small_font.render("按 R 重新开始 或 按 ESC 返回主菜单", True, GRAY)
        self.screen.blit(hint_text, (SCREEN_WIDTH // 2 - hint_text.get_width() // 2, 400))
    
    def draw_victory(self):
        title = pygame.font.Font(None, 72).render("胜利!", True, GOLD)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 200))
        
        text = self.font.render("你征服了所有地牢层!", True, WHITE)
        self.screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 300))
        
        hint_text = self.small_font.render("按 R 重新开始 或 按 ESC 返回主菜单", True, GRAY)
        self.screen.blit(hint_text, (SCREEN_WIDTH // 2 - hint_text.get_width() // 2, 400))
    
    def handle_click(self, pos):
        if self.state == GameState.MENU:
            x, y = pos
            if 350 <= y <= 390:
                self.start_game()
            elif 410 <= y <= 450:
                self.state = GameState.INSTRUCTIONS
            elif 470 <= y <= 510:
                pygame.quit()
                sys.exit()
    
    def start_game(self):
        self.player = Player()
        self.current_level = 1
        self.state = GameState.PLAYING
        self.init_level()
    
    def restart_game(self):
        self.start_game()
    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        if self.state == GameState.PLAYING:
                            mouse_x, mouse_y = pygame.mouse.get_pos()
                            attack_pos = self.player.attack_at(mouse_x, mouse_y, MAP_OFFSET_X, MAP_OFFSET_Y)
                            if attack_pos:
                                end_x, end_y = attack_pos
                                angle = math.atan2(end_y - self.player.y, end_x - self.player.x)
                                self.slash_effects.append(SlashEffect(self.player.x, self.player.y, angle))
                                
                                hit_monsters = self.check_attack_hit(end_x, end_y)
                                for monster in hit_monsters:
                                    is_dead = monster.take_damage(self.player.attack)
                                    self.damage_numbers.append(DamageNumber(monster.x, monster.y - 20, 
                                                                           self.player.attack))
                                    
                                    if is_dead:
                                        self.create_death_particles(monster.x, monster.y, monster.color)
                                        self.spawn_item(monster.x, monster.y)
                                        
                                        if monster.monster_type == MonsterType.SLIME:
                                            for _ in range(2):
                                                small_slime = Monster(MonsterType.SLIME, 
                                                                    monster.x + random.randint(-20, 20),
                                                                    monster.y + random.randint(-20, 20))
                                                small_slime.max_hp = 15
                                                small_slime.hp = 15
                                                small_slime.attack = 4
                                                small_slime.radius = 10
                                                self.monsters.append(small_slime)
                                        
                                        if monster.monster_type == MonsterType.BOSS:
                                            self.boss_defeated = True
                        else:
                            self.handle_click(event.pos)
                            
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        if self.state == GameState.PLAYING:
                            self.state = GameState.PAUSED
                        elif self.state == GameState.PAUSED:
                            self.state = GameState.PLAYING
                    elif event.key == pygame.K_r:
                        if self.state in [GameState.GAME_OVER, GameState.VICTORY]:
                            self.restart_game()
                    elif event.key == pygame.K_ESCAPE:
                        if self.state in [GameState.PLAYING, GameState.PAUSED, GameState.INSTRUCTIONS,
                                        GameState.GAME_OVER, GameState.VICTORY]:
                            self.state = GameState.MENU
                    elif event.key == pygame.K_1:
                        if self.state == GameState.PLAYING:
                            self.player.use_item(0)
                    elif event.key == pygame.K_2:
                        if self.state == GameState.PLAYING:
                            self.player.use_item(1)
                    elif event.key == pygame.K_3:
                        if self.state == GameState.PLAYING:
                            self.player.use_item(2)
            
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
