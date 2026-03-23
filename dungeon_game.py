import pygame
import random
import math
import sys

pygame.init()
pygame.mixer.init()

SCREEN_WIDTH = 900
SCREEN_HEIGHT = 700
FPS = 60

GRID_SIZE = 15
CELL_SIZE = 50

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
LIGHT_GRAY = (192, 192, 192)
BROWN = (139, 69, 19)
DARK_BROWN = (101, 67, 33)
GOLD = (255, 215, 0)
DARK_RED = (139, 0, 0)
CYAN = (0, 255, 255)

FLOOR = 0
WALL = 1
TRAP = 2
DOOR = 3

class GameState:
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    VICTORY = "victory"

class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.music_playing = False
    
    def load_sound(self, name, path):
        try:
            self.sounds[name] = pygame.mixer.Sound(path)
        except:
            pass
    
    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()
    
    def play_music(self, path, loops=-1):
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(loops)
            self.music_playing = True
        except:
            pass
    
    def stop_music(self):
        pygame.mixer.music.stop()
        self.music_playing = False

class Particle:
    def __init__(self, x, y, color, size, life, vx=0, vy=0):
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        self.vx = vx
        self.vy = vy
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(255 * (self.life / self.max_life))
        color = list(self.color) + [alpha]
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), 
                          int(self.size * (self.life / self.max_life)))

class DamageText:
    def __init__(self, x, y, damage, color=RED):
        self.x = x
        self.y = y
        self.damage = damage
        self.color = color
        self.life = 60
        self.max_life = 60
    
    def update(self):
        self.y -= 1
        self.life -= 1
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(255 * (self.life / self.max_life))
        font = pygame.font.Font(None, 24)
        text = font.render(str(self.damage), True, self.color)
        text.set_alpha(alpha)
        surface.blit(text, (self.x - text.get_width() // 2, self.y))

class Item:
    def __init__(self, item_type):
        self.type = item_type
        if item_type == "health_potion":
            self.name = "Health Potion"
            self.description = "Restore 30 HP"
            self.color = RED
        elif item_type == "weapon_upgrade":
            self.name = "Weapon Upgrade"
            self.description = "ATK +10"
            self.color = GOLD
        elif item_type == "armor":
            self.name = "Armor"
            self.description = "Reduce 20% damage"
            self.color = CYAN
    
    def use(self, player):
        if self.type == "health_potion":
            player.health = min(player.max_health, player.health + 30)
            return True
        elif self.type == "weapon_upgrade":
            player.attack_power += 10
            return True
        elif self.type == "armor":
            player.damage_reduction = 0.2
            return True
        return False

class Monster:
    def __init__(self, monster_type, x, y, grid_x, grid_y):
        self.type = monster_type
        self.x = x
        self.y = y
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.alive = True
        self.attack_cooldown = 0
        self.hit_flash = 0
        self.particles = []
        self.projectiles = []
        
        if monster_type == "slime":
            self.max_health = 30
            self.health = 30
            self.attack_power = 8
            self.speed = 2
            self.color = GREEN
            self.size = 20
            self.sight_range = 5
            self.attack_range = 1
            self.attack_speed = 1.0
        elif monster_type == "skeleton":
            self.max_health = 50
            self.health = 50
            self.attack_power = 15
            self.speed = 3
            self.color = WHITE
            self.size = 22
            self.sight_range = 5
            self.attack_range = 1
            self.attack_speed = 0.8
        elif monster_type == "mage":
            self.max_health = 40
            self.health = 40
            self.attack_power = 20
            self.speed = 2
            self.color = PURPLE
            self.size = 20
            self.sight_range = 6
            self.attack_range = 4
            self.attack_speed = 1.5
        elif monster_type == "slime_small":
            self.max_health = 15
            self.health = 15
            self.attack_power = 5
            self.speed = 2
            self.color = (100, 255, 100)
            self.size = 15
            self.sight_range = 4
            self.attack_range = 1
            self.attack_speed = 1.0
        elif monster_type == "boss_slime":
            self.max_health = 150
            self.health = 150
            self.attack_power = 25
            self.speed = 3
            self.color = (0, 200, 0)
            self.size = 35
            self.sight_range = 7
            self.attack_range = 1
            self.attack_speed = 0.6
        elif monster_type == "boss_skeleton":
            self.max_health = 200
            self.health = 200
            self.attack_power = 30
            self.speed = 3
            self.color = (220, 220, 220)
            self.size = 35
            self.sight_range = 7
            self.attack_range = 1
            self.attack_speed = 0.7
        elif monster_type == "boss_mage":
            self.max_health = 180
            self.health = 180
            self.attack_power = 35
            self.speed = 2
            self.color = (180, 0, 180)
            self.size = 35
            self.sight_range = 8
            self.attack_range = 5
            self.attack_speed = 1.2
    
    def take_damage(self, damage):
        self.health -= damage
        self.hit_flash = 10
        for _ in range(5):
            self.particles.append(Particle(
                self.x + random.randint(-10, 10),
                self.y + random.randint(-10, 10),
                self.color, random.randint(2, 4), 20,
                random.randint(-2, 2), random.randint(-2, 2)
            ))
        if self.health <= 0:
            self.die()
    
    def die(self):
        self.alive = False
        for _ in range(20):
            self.particles.append(Particle(
                self.x, self.y, self.color, 
                random.randint(3, 6), 40,
                random.randint(-3, 3), random.randint(-3, 3)
            ))
    
    def update(self, player, game):
        if not self.alive:
            return
        
        if self.hit_flash > 0:
            self.hit_flash -= 1
        
        for p in self.projectiles[:]:
            p.update()
            if not p.alive:
                self.projectiles.remove(p)
            elif p.check_collision(player):
                player.take_damage(self.attack_power)
                p.alive = False
        
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            return
        
        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > self.sight_range * CELL_SIZE:
            return
        
        if distance < self.attack_range * CELL_SIZE:
            if self.attack_cooldown <= 0:
                self.attack(player, game)
                self.attack_cooldown = 60 / self.attack_speed
        else:
            move_x = dx / distance * self.speed
            move_y = dy / distance * self.speed
            
            new_x = self.x + move_x
            new_y = self.y + move_y
            
            grid_x = int(new_x // CELL_SIZE)
            grid_y = int(new_y // CELL_SIZE)
            
            if 0 <= grid_x < GRID_SIZE and 0 <= grid_y < GRID_SIZE:
                if game.current_map[grid_y][grid_x] != WALL:
                    self.x = new_x
                    self.y = new_y
                    self.grid_x = grid_x
                    self.grid_y = grid_y
    
    def attack(self, player, game):
        if self.type == "mage" or "boss" in self.type and self.type == "boss_mage":
            if len(self.projectiles) < 3:
                dx = player.x - self.x
                dy = player.y - self.y
                dist = math.sqrt(dx * dx + dy * dy)
                vx = (dx / dist) * 5
                vy = (dy / dist) * 5
                self.projectiles.append(Projectile(self.x, self.y, vx, vy, PURPLE))
        else:
            player.take_damage(self.attack_power)
    
    def draw(self, surface):
        if not self.alive:
            for p in self.particles[:]:
                p.update()
                if p.life > 0:
                    p.draw(surface)
                else:
                    self.particles.remove(p)
            return
        
        color = RED if self.hit_flash > 0 else self.color
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.size)
        
        pygame.draw.circle(surface, BLACK, (int(self.x), int(self.y)), self.size, 2)
        
        health_ratio = self.health / self.max_health
        bar_width = self.size * 2
        pygame.draw.rect(surface, DARK_RED, 
                        (self.x - bar_width // 2, self.y - self.size - 10, bar_width, 5))
        pygame.draw.rect(surface, RED, 
                        (self.x - bar_width // 2, self.y - self.size - 10, 
                         bar_width * health_ratio, 5))
        
        for p in self.projectiles:
            p.draw(surface)

class Projectile:
    def __init__(self, x, y, vx, vy, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.alive = True
        self.radius = 8
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        if self.x < 0 or self.x > SCREEN_WIDTH or self.y < 0 or self.y > SCREEN_HEIGHT:
            self.alive = False
    
    def check_collision(self, player):
        dx = self.x - player.x
        dy = self.y - player.y
        return math.sqrt(dx * dx + dy * dy) < self.radius + player.size
    
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)

class PlayerProjectile:
    def __init__(self, x, y, vx, vy, damage):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.damage = damage
        self.alive = True
        self.radius = 6
        self.life = 120
    
    def update(self, game):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        
        if self.x < 0 or self.x > SCREEN_WIDTH or self.y < 0 or self.y > SCREEN_HEIGHT:
            self.alive = False
            return
        
        grid_x = int(self.x // CELL_SIZE)
        grid_y = int(self.y // CELL_SIZE)
        if 0 <= grid_x < GRID_SIZE and 0 <= grid_y < GRID_SIZE:
            if game.current_map[grid_y][grid_x] == WALL:
                self.alive = False
                return
        
        if self.life <= 0:
            self.alive = False
    
    def check_collision(self, monster):
        dx = self.x - monster.x
        dy = self.y - monster.y
        return math.sqrt(dx * dx + dy * dy) < self.radius + monster.size
    
    def draw(self, surface):
        pygame.draw.circle(surface, YELLOW, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, ORANGE, (int(self.x), int(self.y)), self.radius - 2)

class Player:
    def __init__(self, grid_x, grid_y):
        self.x = grid_x * CELL_SIZE + CELL_SIZE // 2
        self.y = grid_y * CELL_SIZE + CELL_SIZE // 2
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.size = 18
        self.speed = 5
        self.max_health = 100
        self.health = 100
        self.attack_power = 25
        self.attack_speed = 1.5
        self.attack_cooldown = 0
        self.damage_reduction = 0
        self.alive = True
        self.invincible = 0
        self.hit_flash = 0
        self.inventory = []
        self.max_inventory = 3
        self.particles = []
        self.attack_effects = []
        self.facing_angle = 0
        self.projectiles = []
    
    def take_damage(self, damage):
        if self.invincible > 0:
            return
        actual_damage = int(damage * (1 - self.damage_reduction))
        self.health -= actual_damage
        self.invincible = 30
        self.hit_flash = 10
        return actual_damage
    
    def update(self, keys, mouse_pos, game):
        if not self.alive:
            return
        
        if self.hit_flash > 0:
            self.hit_flash -= 1
        if self.invincible > 0:
            self.invincible -= 1
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        
        move_x = 0
        move_y = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_y = -self.speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_y = self.speed
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_x = -self.speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_x = self.speed
        
        if move_x != 0 and move_y != 0:
            move_x *= 0.707
            move_y *= 0.707
        
        new_x = self.x + move_x
        new_y = self.y + move_y
        
        grid_x = int(new_x // CELL_SIZE)
        grid_y = int(new_y // CELL_SIZE)
        
        if 0 <= grid_x < GRID_SIZE and 0 <= grid_y < GRID_SIZE:
            if game.current_map[grid_y][grid_x] != WALL:
                self.x = new_x
                self.y = new_y
                self.grid_x = grid_x
                self.grid_y = grid_y
        
        if game.current_map[self.grid_y][self.grid_x] == TRAP:
            if self.invincible <= 0:
                self.take_damage(10)
                self.invincible = 30
        
        dx = mouse_pos[0] - self.x
        dy = mouse_pos[1] - self.y
        self.facing_angle = math.atan2(dy, dx)
        
        for effect in self.attack_effects[:]:
            effect.update()
            if effect.life <= 0:
                self.attack_effects.remove(effect)
        
        for proj in self.projectiles[:]:
            proj.update(game)
            if not proj.alive:
                self.projectiles.remove(proj)
    
    def attack(self, game):
        if self.attack_cooldown > 0:
            return
        
        self.attack_cooldown = 60 / self.attack_speed
        
        dx = math.cos(self.facing_angle)
        dy = math.sin(self.facing_angle)
        speed = 10
        proj = PlayerProjectile(self.x, self.y, dx * speed, dy * speed, self.attack_power)
        self.projectiles.append(proj)
        game.play_sound("attack")
    
    def use_item(self, index, game):
        if 0 <= index < len(self.inventory):
            item = self.inventory[index]
            if item.use(self):
                self.inventory.pop(index)
                game.play_sound("pickup")
                return True
        return False
    
    def add_item(self, item, game):
        if len(self.inventory) < self.max_inventory:
            self.inventory.append(item)
            game.play_sound("pickup")
            return True
        return False
    
    def draw(self, surface):
        if not self.alive:
            for p in self.particles[:]:
                p.update()
                if p.life > 0:
                    p.draw(surface)
                else:
                    self.particles.remove(p)
            return
        
        color = WHITE if self.hit_flash > 0 or self.invincible > 0 else BLUE
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.size)
        pygame.draw.circle(surface, BLACK, (int(self.x), int(self.y)), self.size, 2)
        
        for effect in self.attack_effects:
            effect.draw(surface)
        
        for proj in self.projectiles:
            proj.draw(surface)

class AttackEffect:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        self.life = 15
        self.max_life = 15
    
    def update(self):
        self.life -= 1
        return self.life > 0
    
    def draw(self, surface):
        alpha = int(255 * (self.life / self.max_life))
        length = 50
        end_x = self.x + math.cos(self.angle) * length
        end_y = self.y + math.sin(self.angle) * length
        
        for i in range(3):
            offset = (i - 1) * 5
            perp_x = math.cos(self.angle + math.pi / 2) * offset
            perp_y = math.sin(self.angle + math.pi / 2) * offset
            
            start_pos = (self.x + perp_x, self.y + perp_y)
            end_pos = (end_x + perp_x, end_y + perp_y)
            
            pygame.draw.line(surface, (*YELLOW, alpha), start_pos, end_pos, 3)

class Game:
    def __init__(self):
        self.state = GameState.MENU
        self.current_level = 1
        self.current_room = 0
        self.current_map = []
        self.player = None
        self.monsters = []
        self.items_on_ground = []
        self.damage_texts = []
        self.sound_manager = SoundManager()
        self.init_sounds()
        
        self.menu_index = 0
        self.menu_options = ["Start Game", "Controls", "Exit"]
        
        self.rooms = []
        self.generate_level()
    
    def init_sounds(self):
        pass
    
    def play_sound(self, name):
        pass
    
    def generate_level(self):
        self.current_map = self.generate_map()
        self.rooms = []
        
        for i in range(5):
            room_x = random.randint(1, 3) * 3
            room_y = random.randint(1, 3) * 3
            self.rooms.append((room_x, room_y))
        
        if self.current_level == 1:
            boss_type = "boss_slime"
        elif self.current_level == 2:
            boss_type = "boss_skeleton"
        else:
            boss_type = "boss_mage"
        
        boss_room = random.choice(self.rooms)
        self.spawn_monster(boss_type, boss_room[0], boss_room[1], is_boss=True)
        
        for room in self.rooms:
            if room == boss_room:
                continue
            if random.random() < 0.7:
                monster_type = random.choice(["slime", "slime", "skeleton", "mage"])
                self.spawn_monster(monster_type, room[0], room[1])
        
        treasure_room = random.choice([r for r in self.rooms if r != boss_room])
        if random.random() < 0.5:
            item_type = random.choice(["health_potion", "weapon_upgrade", "armor"])
            self.items_on_ground.append({
                "x": treasure_room[0] * CELL_SIZE + CELL_SIZE // 2,
                "y": treasure_room[1] * CELL_SIZE + CELL_SIZE // 2,
                "item": Item(item_type)
            })
        
        player_spawn = (1, 1)
        while self.current_map[player_spawn[1]][player_spawn[0]] == WALL:
            player_spawn = (random.randint(1, GRID_SIZE - 2), random.randint(1, GRID_SIZE - 2))
        
        self.player = Player(player_spawn[0], player_spawn[1])
    
    def generate_map(self):
        maps = [
            self.generate_random_map,
            self.generate_dungeon_map,
            self.generate_maze_map,
            self.generate_open_map,
        ]
        return random.choice(maps)()
    
    def generate_random_map(self):
        game_map = [[WALL for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if x == 0 or x == GRID_SIZE - 1 or y == 0 or y == GRID_SIZE - 1:
                    game_map[y][x] = WALL
                elif random.random() < 0.15:
                    game_map[y][x] = WALL
                elif random.random() < 0.05:
                    game_map[y][x] = TRAP
                else:
                    game_map[y][x] = FLOOR
        return game_map
    
    def generate_dungeon_map(self):
        game_map = [[WALL for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        rooms = []
        for ry in range(3):
            for rx in range(3):
                x = rx * 5 + 1
                y = ry * 5 + 1
                w = random.randint(2, 4)
                h = random.randint(2, 4)
                rooms.append((x, y, w, h))
                for dy in range(h):
                    for dx in range(w):
                        if y + dy < GRID_SIZE - 1 and x + dx < GRID_SIZE - 1:
                            game_map[y + dy][x + dx] = FLOOR
        
        for i in range(len(rooms) - 1):
            r1 = rooms[i]
            r2 = rooms[i + 1]
            x1 = r1[0] + r1[2] // 2
            y1 = r1[1] + r1[3] // 2
            x2 = r2[0] + r2[2] // 2
            y2 = r2[1] + r2[3] // 2
            
            if random.random() < 0.5:
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    if 0 < y1 < GRID_SIZE - 1:
                        game_map[y1][x] = FLOOR
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    if 0 < x2 < GRID_SIZE - 1:
                        game_map[y][x2] = FLOOR
            else:
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    if 0 < x1 < GRID_SIZE - 1:
                        game_map[y][x1] = FLOOR
                for x in range(min(x1, x2), max(x1, x2) + 1):
                    if 0 < y2 < GRID_SIZE - 1:
                        game_map[y2][x] = FLOOR
        
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if game_map[y][x] == FLOOR and random.random() < 0.05:
                    game_map[y][x] = TRAP
        
        return game_map
    
    def generate_maze_map(self):
        game_map = [[WALL for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        
        def carve(x, y):
            game_map[y][x] = FLOOR
            directions = [(0, -2), (0, 2), (-2, 0), (2, 0)]
            random.shuffle(directions)
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if 1 <= nx < GRID_SIZE - 1 and 1 <= ny < GRID_SIZE - 1:
                    if game_map[ny][nx] == WALL:
                        game_map[y + dy // 2][x + dx // 2] = FLOOR
                        carve(nx, ny)
        
        carve(1, 1)
        
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if game_map[y][x] == FLOOR and random.random() < 0.05:
                    game_map[y][x] = TRAP
        
        return game_map
    
    def generate_open_map(self):
        game_map = [[FLOOR for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if x == 0 or x == GRID_SIZE - 1 or y == 0 or y == GRID_SIZE - 1:
                    game_map[y][x] = WALL
                elif random.random() < 0.1:
                    game_map[y][x] = WALL
                elif random.random() < 0.08:
                    game_map[y][x] = TRAP
        
        return game_map
    
    def spawn_monster(self, monster_type, grid_x, grid_y, is_boss=False):
        x = grid_x * CELL_SIZE + CELL_SIZE // 2
        y = grid_y * CELL_SIZE + CELL_SIZE // 2
        monster = Monster(monster_type, x, y, grid_x, grid_y)
        monster.is_boss = is_boss
        self.monsters.append(monster)
    
    def update(self, keys, mouse_pos, mouse_pressed):
        if self.state == GameState.PLAYING:
            self.player.update(keys, mouse_pos, self)
            
            if mouse_pressed:
                self.player.attack(self)
            
            for monster in self.monsters[:]:
                if not monster.alive:
                    if random.random() < 0.3 and monster.type == "slime":
                        for _ in range(2):
                            small_slime = Monster("slime_small", 
                                monster.x + random.randint(-20, 20),
                                monster.y + random.randint(-20, 20),
                                monster.grid_x, monster.grid_y)
                            self.monsters.append(small_slime)
                    
                    if hasattr(monster, 'is_boss') and monster.is_boss:
                        self.play_sound("boss_death")
                    else:
                        self.play_sound("hit")
                    
                    if random.random() < 0.3:
                        item_type = random.choice(["health_potion", "weapon_upgrade", "armor"])
                        self.items_on_ground.append({
                            "x": monster.x,
                            "y": monster.y,
                            "item": Item(item_type)
                        })
                    
                    self.monsters.remove(monster)
                    continue
                
                monster.update(self.player, self)
                
                for proj in monster.projectiles[:]:
                    if proj.check_collision(self.player):
                        self.player.take_damage(monster.attack_power)
                        proj.alive = False
            
            for proj in self.player.projectiles[:]:
                for monster in self.monsters:
                    if monster.alive and proj.check_collision(monster):
                        monster.take_damage(proj.damage)
                        self.damage_texts.append(DamageText(monster.x, monster.y - 20, proj.damage))
                        proj.alive = False
                        break
            
            for item in self.items_on_ground[:]:
                dx = self.player.x - item["x"]
                dy = self.player.y - item["y"]
                if math.sqrt(dx * dx + dy * dy) < self.player.size + 15:
                    if self.player.add_item(item["item"], self):
                        self.items_on_ground.remove(item)
            
            boss_defeated = all(not (m.alive and getattr(m, 'is_boss', False)) for m in self.monsters)
            if boss_defeated and any(getattr(m, 'is_boss', False) for m in self.monsters):
                pass
            
            if not any(getattr(m, 'is_boss', False) for m in self.monsters):
                all_monsters_dead = all(not m.alive for m in self.monsters)
                if all_monsters_dead:
                    if self.current_level < 3:
                        self.current_level += 1
                        self.generate_level()
                    else:
                        self.state = GameState.VICTORY
            
            for text in self.damage_texts[:]:
                if not text.update():
                    self.damage_texts.remove(text)
            
            if self.player.health <= 0:
                self.player.alive = False
                self.state = GameState.GAME_OVER
    
    def draw_map(self, surface):
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                rect = (x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                tile = self.current_map[y][x]
                
                if tile == FLOOR:
                    pygame.draw.rect(surface, DARK_BROWN, rect)
                    pygame.draw.rect(surface, BROWN, rect, 1)
                elif tile == WALL:
                    pygame.draw.rect(surface, DARK_GRAY, rect)
                    pygame.draw.rect(surface, GRAY, rect, 2)
                elif tile == TRAP:
                    pygame.draw.rect(surface, DARK_BROWN, rect)
                    pygame.draw.rect(surface, RED, rect, 2)
                    pygame.draw.line(surface, RED, 
                                   (x * CELL_SIZE + 10, y * CELL_SIZE + 10),
                                   (x * CELL_SIZE + 40, y * CELL_SIZE + 40), 2)
                    pygame.draw.line(surface, RED,
                                   (x * CELL_SIZE + 40, y * CELL_SIZE + 10),
                                   (x * CELL_SIZE + 10, y * CELL_SIZE + 40), 2)
    
    def draw_ui(self, surface):
        pygame.draw.rect(surface, BLACK, (0, 0, SCREEN_WIDTH, 50))
        
        health_bar_width = 200
        health_bar_height = 20
        health_bar_x = 20
        health_bar_y = 15
        
        pygame.draw.rect(surface, DARK_RED, 
                        (health_bar_x, health_bar_y, health_bar_width, health_bar_height))
        health_ratio = self.player.health / self.player.max_health
        pygame.draw.rect(surface, RED, 
                        (health_bar_x, health_bar_y, health_bar_width * health_ratio, health_bar_height))
        pygame.draw.rect(surface, WHITE, 
                        (health_bar_x, health_bar_y, health_bar_width, health_bar_height), 2)
        
        font = pygame.font.Font(None, 24)
        health_text = font.render(f"{self.player.health}/{self.player.max_health}", True, WHITE)
        surface.blit(health_text, (health_bar_x + health_bar_width + 10, health_bar_y))
        
        level_text = font.render(f"Floor {self.current_level}", True, YELLOW)
        surface.blit(level_text, (SCREEN_WIDTH // 2 - 30, 15))
        
        for i in range(self.player.max_inventory):
            slot_x = SCREEN_WIDTH - 150 + i * 50
            slot_y = 10
            pygame.draw.rect(surface, GRAY, (slot_x, slot_y, 40, 30), 2)
            
            if i < len(self.player.inventory):
                item = self.player.inventory[i]
                pygame.draw.rect(surface, item.color, (slot_x + 5, slot_y + 5, 30, 20))
            
            num_text = font.render(str(i + 1), True, WHITE)
            surface.blit(num_text, (slot_x + 15, slot_y + 32))
        
        attack_text = font.render(f"ATK: {self.player.attack_power}", True, ORANGE)
        surface.blit(attack_text, (health_bar_x, health_bar_y + 25))
    
    def draw(self, surface):
        surface.fill(BLACK)
        
        if self.state == GameState.MENU:
            self.draw_menu(surface)
        elif self.state == GameState.PLAYING:
            self.draw_map(surface)
            
            for item in self.items_on_ground:
                pygame.draw.circle(surface, item["item"].color, 
                                  (int(item["x"]), int(item["y"])), 12)
                pygame.draw.circle(surface, WHITE, 
                                  (int(item["x"]), int(item["y"])), 12, 2)
            
            for monster in self.monsters:
                monster.draw(surface)
            
            self.player.draw(surface)
            
            for text in self.damage_texts:
                text.draw(surface)
            
            self.draw_ui(surface)
            
            pygame.draw.rect(surface, BLACK, (0, 0, SCREEN_WIDTH, 50))
            
        elif self.state == GameState.PAUSED:
            self.draw_map(surface)
            for monster in self.monsters:
                monster.draw(surface)
            self.player.draw(surface)
            self.draw_ui(surface)
            
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(128)
            overlay.fill(BLACK)
            surface.blit(overlay, (0, 0))
            
            font = pygame.font.Font(None, 64)
            text = font.render("PAUSED", True, WHITE)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
            
            font = pygame.font.Font(None, 32)
            text = font.render("Press ESC to continue", True, GRAY)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
        
        elif self.state == GameState.GAME_OVER:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(200)
            overlay.fill(BLACK)
            surface.blit(overlay, (0, 0))
            
            font = pygame.font.Font(None, 64)
            text = font.render("GAME OVER", True, RED)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
            
            font = pygame.font.Font(None, 32)
            text = font.render("Press R to restart", True, WHITE)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
        
        elif self.state == GameState.VICTORY:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(200)
            overlay.fill(BLACK)
            surface.blit(overlay, (0, 0))
            
            font = pygame.font.Font(None, 64)
            text = font.render("VICTORY!", True, GOLD)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
            
            font = pygame.font.Font(None, 32)
            text = font.render("You defeated all bosses!", True, WHITE)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
            
            text = font.render("Press R to restart", True, GRAY)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 + 60))
    
    def draw_menu(self, surface):
        surface.fill(BLACK)
        
        font = pygame.font.Font(None, 72)
        title = font.render("Dungeon Adventure", True, GOLD)
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 150))
        
        font = pygame.font.Font(None, 36)
        for i, option in enumerate(self.menu_options):
            color = YELLOW if i == self.menu_index else WHITE
            text = font.render(option, True, color)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 300 + i * 60))
        
        font = pygame.font.Font(None, 24)
        controls = [
            "WASD/Arrow Keys - Move",
            "Left Mouse Button - Attack",
            "Number Keys 1-3 - Use Items",
            "ESC - Pause"
        ]
        for i, control in enumerate(controls):
            text = font.render(control, True, GRAY)
            surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 500 + i * 30))

def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Dungeon Adventure")
    clock = pygame.time.Clock()
    
    game = Game()
    
    running = True
    while running:
        keys = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.KEYDOWN:
                if game.state == GameState.MENU:
                    if event.key == pygame.K_UP:
                        game.menu_index = (game.menu_index - 1) % len(game.menu_options)
                    elif event.key == pygame.K_DOWN:
                        game.menu_index = (game.menu_index + 1) % len(game.menu_options)
                    elif event.key == pygame.K_RETURN:
                        if game.menu_index == 0:
                            game.state = GameState.PLAYING
                            game.current_level = 1
                            game.generate_level()
                        elif game.menu_index == 1:
                            pass
                        elif game.menu_index == 2:
                            running = False
                
                elif game.state == GameState.PLAYING:
                    if event.key == pygame.K_ESCAPE:
                        game.state = GameState.PAUSED
                    elif event.key == pygame.K_1:
                        game.player.use_item(0, game)
                    elif event.key == pygame.K_2:
                        game.player.use_item(1, game)
                    elif event.key == pygame.K_3:
                        game.player.use_item(2, game)
                
                elif game.state == GameState.PAUSED:
                    if event.key == pygame.K_ESCAPE:
                        game.state = GameState.PLAYING
                
                elif game.state == GameState.GAME_OVER or game.state == GameState.VICTORY:
                    if event.key == pygame.K_r:
                        game.state = GameState.MENU
                        game.current_level = 1
                        game.generate_level()
        
        game.update(keys, mouse_pos, mouse_pressed)
        game.draw(screen)
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
