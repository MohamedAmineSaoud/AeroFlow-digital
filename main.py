import pygame
import random
import time
import csv
import asyncio
import platform
from character import Character, Enemy
import serial, threading


enemy_mode2_active = False
enemy_start_time = 0
enemy_levelB_time = 0.0  # Total ms at Level B
REQUIRED_LEVELB_TIME = 3000  # 3 seconds
ser = None                     # serial port
mode1_data = None

ARDUINO_PORT = 'COM3'     # or auto-detect
BAUD_RATE = 115200
arduino_mode = 0           # shared state variable
def handle_mode1_result(timeAB, timeBC, accel, vibration):
    global score, character, mode1_data

    # ---- decide if the jump was good ----
    jump_score = 0
    good = False

    if timeAB < 500 and timeBC < 500:   # fast rise
        jump_score += 3
        good = True
    if vibration > -1:                # strong hit
        jump_score += 2
        good = True
    if accel > -0.5:                    # upward acceleration
        jump_score += 1
        good = True

    if good:
        character.jump()               # <<< THE JUMP (only from Arduino)
        print("JUMP (Arduino Mode 1) – good data!")

    score += jump_score
    print(f"Jump scored {jump_score} points → total {score}")

    # clear the flag – we have processed this result
    mode1_data = None

def listen_arduino():
    global ser, arduino_mode, mode1_data
    global enemy_levelB_time, enemy_mode2_active, enemy_active, enemy_defeated
    global lives, game_over

    if not ser or not ser.is_open:
        print("Serial port not available in listener")
        return

    while True:
        try:
            if ser.in_waiting:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if not line:
                    continue

                print(f"Arduino: {line}")

                # ----- Mode switch commands -----
                if line in {'0', '1', '2'}:
                    arduino_mode = int(line)

                # ----- Mode 1 data -----
                elif line.startswith("A:"):
                    parts = line[2:].split(",")
                    if len(parts) == 4:
                        try:
                            tAB = float(parts[0])
                            tBC = float(parts[1])
                            acc = float(parts[2])
                            vib = float(parts[3])
                            mode1_data = (tAB, tBC, acc, vib)
                        except Exception as e:
                            print("Bad A: line:", e)

                # ----- Mode 2 data -----
                elif line.startswith("B:"):
                    parts = line[2:].split(",")
                    if len(parts) >= 4:
                        try:
                            elapsed = float(parts[0])
                            levelA = float(parts[1])
                            levelB = float(parts[2])
                            levelC = float(parts[3])

                            enemy_levelB_time = levelB
                            print(f"Mode 2: {elapsed/1000:.1f}s | B:{levelB/1000:.1f}s")

                            # ✅ If player held Level B long enough, defeat the enemy
                            if enemy_mode2_active and levelB >= REQUIRED_LEVELB_TIME:
                                if not enemy_defeated:
                                    print("🎉 ENEMY DEFEATED! 5s Level B reached!")
                                    enemy_defeated = True
                                    enemy_active = False
                                    enemy_mode2_active = False
                                    exp_size = (enemy.rect.width, enemy.rect.height)
                                    explosion_to_draw = pygame.transform.scale(explosion_image, exp_size)
                                    explosion_pos = enemy.rect.topleft
                                    explosion_start = time.time()
                                    character.unfreeze()
                                    score += 5
                                    bullets.clear()
                                    warning_sound_played = False
                                    show_explosion_delay = True
                                    post_explosion_start = time.time()
                                    print("Enemy visually defeated via Arduino Mode 2!")
                                    try:
                                        exp_sound = pygame.mixer.Sound("./sound/explosion1.wav")
                                        exp_sound.play()
                                        print("Explosion sound played (Arduino)")
                                    except Exception as e:
                                        print("Explosion sound error:", e)
                        except Exception as e:
                            print("Error parsing Mode 2 data:", e)

                    elif "FINAL" in line:
                        # 16 s expired → Game Over
                        print("❌ 16s expired → GAME OVER!")
                        lives = 0
                        game_over = True
                        enemy_mode2_active = False

        except Exception as e:
            print("Serial error:", e)
            break

#threading.Thread(target=listen_arduino, daemon=True).start()

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Asthma Screen Game")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (200, 30, 30)
GREEN = (30, 200, 30)
BLUE = (0, 0, 255)

# Fonts
font = pygame.font.Font(None, 36)
small_font = pygame.font.Font(None, 24)
input_font = pygame.font.Font(None, 32)
game_over_font = pygame.font.Font(None, 74)
score_font = pygame.font.Font(None, 48)
win_font = pygame.font.Font(None, 80)
win_score_font = pygame.font.Font(None, 60)

# User input variables
user_data = {
    "name": "",
    "age": "",
    "smoker": "",
    "health_issues": "",
    "family_history_asthma": "",
    "exposure_pollutants": "",
    "respiratory_symptoms": "",
    "allergy_history": "",
    "final_score": ""
}
input_active = False
current_field = None
input_fields = [
    {"label": "Name: ", "key": "name", "value": "", "rect": pygame.Rect(500, 150, 300, 40)},
    {"label": "Age: ", "key": "age", "value": "", "rect": pygame.Rect(500, 200, 300, 40)},
    {"label": "Smoker (yes/no): ", "key": "smoker", "value": "", "rect": pygame.Rect(500, 250, 300, 40)},
    {"label": "Health Issues: ", "key": "health_issues", "value": "", "rect": pygame.Rect(500, 300, 300, 40)},
    {"label": "Family History of Asthma (yes/no): ", "key": "family_history_asthma", "value": "", "rect": pygame.Rect(500, 350, 300, 40)},
    {"label": "Exposure to Pollutants (yes/no): ", "key": "exposure_pollutants", "value": "", "rect": pygame.Rect(500, 400, 300, 40)},
    {"label": "Respiratory Symptoms (yes/no): ", "key": "respiratory_symptoms", "value": "", "rect": pygame.Rect(500, 450, 300, 40)}
]
game_state = "menu"

# Initialize game variables
character = Character("./images/character.png", WIDTH // 4, 500, HEIGHT)
enemy = Enemy(WIDTH - 100, HEIGHT - 130, WIDTH, 1)
enemy_spawn_score = 5
enemy_active = False
enemy_activation_time = 0
obstacle_speed = 6
obstacles = []
spawn_timer = 0
spawn_delay = 4000  # Increased from 3500 to balance larger obstacles
score = 0
lives = 3
target_score = 5
current_level = 1
level_won = False
game_over = False
show_level_win = False
enemy_defeated = False
bg_x = 0
scroll_speed = 5
game_over_handled = False
bullets = []
bullet_speed = 10
bullet_cooldown = 0.3
last_bullet_time = 0
warning_sound_played = False
explosion_pos = None
explosion_start = None
explosion_duration = 1.0
explosion_to_draw = None
post_explosion_delay = 0.5
post_explosion_start = None
show_explosion_delay = False

# Load meteor images and get their original sizes
meteor_images = {}
OBSTACLE_ORIG_SIZES = {}
try:
    meteor_images[1] = pygame.image.load("./images/meteor_1.png")
    meteor_images[2] = pygame.image.load("./images/meteor_2.png")
    meteor_images[3] = pygame.image.load("./images/meteor_3.png")
    print("Meteor images loaded successfully.")
    for level in [1, 2, 3]:
        OBSTACLE_ORIG_SIZES[level] = {
            'width': meteor_images[level].get_width(),
            'height': meteor_images[level].get_height()
        }
except Exception as e:
    print("Error loading meteor images:", e)
    default_sizes = {
        1: {'width': 40, 'height': 60},
        2: {'width': 20, 'height': 30},
        3: {'width': 30, 'height': 45}
    }
    for level in [1, 2, 3]:
        meteor_images[level] = pygame.Surface((default_sizes[level]['width'], default_sizes[level]['height']))
        meteor_images[level].fill(RED)
        OBSTACLE_ORIG_SIZES[level] = default_sizes[level]

# Load assets (menu_background, form_background, game_background, etc.)
try:
    menu_background = pygame.image.load("./images/bg2.jpg")
    print("Menu background image loaded successfully.")
except Exception as e:
    print("Error loading menu background image:", e)
    menu_background = pygame.Surface((WIDTH, HEIGHT))
    menu_background.fill(BLUE)
menu_background = pygame.transform.scale(menu_background, (WIDTH, HEIGHT))

try:
    form_background = pygame.image.load("./images/bg_menu.png")
    print("Form background image loaded successfully.")
except Exception as e:
    print("Error loading form background image:", e)
    form_background = pygame.Surface((WIDTH, HEIGHT))
    form_background.fill(GREEN)
form_background = pygame.transform.scale(form_background, (WIDTH, HEIGHT))

try:
    game_background = pygame.image.load("./images/bg.png")
    print("Game background image loaded successfully.")
except Exception as e:
    print("Error loading game background image:", e)
    game_background = pygame.Surface((WIDTH, HEIGHT))
    game_background.fill(BLUE)
game_background = pygame.transform.scale(game_background, (WIDTH, HEIGHT))

try:
    level2_background = pygame.image.load("./images/level2_bg.png")
    print("Level 2 background image loaded successfully.")
except Exception as e:
    print("Error loading level 2 background image:", e)
    level2_background = pygame.Surface((WIDTH, HEIGHT))
    level2_background.fill(BLUE)
level2_background = pygame.transform.scale(level2_background, (WIDTH, HEIGHT))

try:
    level3_background = pygame.image.load("./images/bg_level3.png")
    print("Level 3 background image loaded successfully.")
except Exception as e:
    print("Error loading level 3 background image:", e)
    level3_background = pygame.Surface((WIDTH, HEIGHT))
    level3_background.fill(BLUE)
level3_background = pygame.transform.scale(level3_background, (WIDTH, HEIGHT))

try:
    win_background = pygame.image.load("./images/win.jpg")
    print("Win background image loaded successfully.")
except Exception as e:
    print("Error loading win background image:", e)
    win_background = pygame.Surface((WIDTH, HEIGHT))
    win_background.fill(GREEN)
win_background = pygame.transform.scale(win_background, (WIDTH, HEIGHT))

try:
    logo = pygame.image.load("./images/logo.png")
    print("Logo image loaded successfully.")
except Exception as e:
    print("Error loading logo image:", e)
    logo = pygame.Surface((200, 100))
    logo.fill(RED)

try:
    enemy2_image = pygame.image.load("./images/enemy1.png")
    enemy2_image = pygame.transform.scale(enemy2_image, (160, 160))
    print("Level 2 enemy image loaded successfully.")
except Exception as e:
    print("Error loading Level 2 enemy image:", e)
    enemy2_image = pygame.Surface((160, 160))
    enemy2_image.fill(RED)

try:
    enemy3_image = pygame.image.load("./images/enemy2.png")
    enemy3_image = pygame.transform.scale(enemy3_image, (160, 160))
    print("Level 3 enemy image loaded successfully.")
except Exception as e:
    print("Error loading Level 3 enemy image:", e)
    enemy3_image = pygame.Surface((160, 160))
    enemy3_image.fill(RED)

try:
    bullet_image = pygame.image.load("./images/bullet1.png")
    print("Bullet image loaded successfully.")
except Exception as e:
    print("Error loading bullet image:", e)
    bullet_image = pygame.Surface((20, 10))
    bullet_image.fill(WHITE)

try:
    bullet3_image = pygame.image.load("./images/bulletboss3.png")
    print("Level 3 bullet image loaded successfully.")
except Exception as e:
    print("Error loading level 3 bullet image:", e)
    bullet3_image = pygame.Surface((20, 10))
    bullet3_image.fill(WHITE)

try:
    explosion_image = pygame.image.load("./images/explosion3.png")
    print("Explosion image loaded successfully.")
except Exception as e:
    print("Error loading explosion image:", e)
    explosion_image = pygame.Surface((100, 100))
    explosion_image.fill((255, 165, 0))

try:
    bullet_bar_icon = pygame.image.load("./images/bullet_bar.png")
    life_bar_icon = pygame.image.load("./images/life_bar.png")
    print("Bar icons loaded successfully.")
except Exception as e:
    print("Error loading bar icons:", e)
    bullet_bar_icon = pygame.Surface((32, 32))
    bullet_bar_icon.fill(GREEN)
    life_bar_icon = pygame.Surface((32, 32))
    life_bar_icon.fill(RED)

ICON_SIZE = 32
bullet_bar_icon = pygame.transform.scale(bullet_bar_icon, (ICON_SIZE, ICON_SIZE))
life_bar_icon = pygame.transform.scale(life_bar_icon, (ICON_SIZE, ICON_SIZE))

BAR_WIDTH = 300
BAR_HEIGHT = 30
BAR_PADDING = 10
SCORE_BAR_Y = 10
LIVES_BAR_Y = SCORE_BAR_Y + BAR_HEIGHT + BAR_PADDING
BAR_X_OFFSET = ICON_SIZE + 20

play_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 50, 200, 50)
exit_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 150, 200, 50)
restart_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 50, 200, 50)
game_over_exit_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 150, 200, 50)
win_next_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 50, 200, 50)
win_exit_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 150, 200, 50)

menu_music_played = False
form_music_played = False
game_music_played = False
win_sound_played = False
warning_sound_played = False

async def main():
    global ser, mode1_data, arduino_mode
    global game_state, input_active, current_field, user_data, score, lives, obstacles, spawn_timer
    global enemy_active, enemy_defeated, level_won, game_over, show_level_win, current_level, bg_x
    global menu_music_played, form_music_played, game_music_played, win_sound_played, game_over_handled
    global bullets, last_bullet_time, warning_sound_played, explosion_pos, explosion_start, explosion_to_draw
    global scroll_speed, obstacle_speed, post_explosion_start, show_explosion_delay
    try:
        ser = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)  # Wait for Arduino boot/reset
        print(f"Connected to Arduino on {ARDUINO_PORT}")
        ser.write(b"1\n")
        print("sent 1")
        
    except Exception as e:    
        print(f"Could not open Arduino port: {e}")
        ser = None
    # Start listener thread using global ser  
    threading.Thread(target=listen_arduino, daemon=True).start()  
    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(60)
        screen.fill(BLACK)

        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        if game_state == "menu":
            screen.blit(menu_background, (0, 0))
            logo_x = WIDTH // 2 - logo.get_width() // 2
            logo_y = 30
            screen.blit(logo, (logo_x, logo_y))

            pygame.draw.rect(screen, BLACK, play_rect, border_radius=10)
            pygame.draw.rect(screen, RED, play_rect, 2, border_radius=10)
            play_text = font.render("Play", True, WHITE)
            screen.blit(play_text, (play_rect.x + (play_rect.width - play_text.get_width()) // 2,
                                    play_rect.y + (play_rect.height - play_text.get_height()) // 2))

            pygame.draw.rect(screen, BLACK, exit_rect, border_radius=10)
            pygame.draw.rect(screen, RED, exit_rect, 2, border_radius=10)
            exit_text = font.render("Exit", True, WHITE)
            screen.blit(exit_text, (exit_rect.x + (exit_rect.width - exit_text.get_width()) // 2,
                                    exit_rect.y + (exit_rect.height - exit_text.get_height()) // 2))

            if not menu_music_played:
                try:
                    pygame.mixer.music.load("./sound/menu.mp3")
                    pygame.mixer.music.play(-1)
                    menu_music_played = True
                    print("Menu music started.")
                except Exception as e:
                    print("Error loading menu music:", e)

            for event in events:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if play_rect.collidepoint(event.pos):
                        game_state = "input_screen"
                        pygame.mixer.music.stop()
                        menu_music_played = False
                        print("Play button clicked, switching to input screen")
                    elif exit_rect.collidepoint(event.pos):
                        running = False
                        print("Exit button clicked, quitting game")

        elif game_state == "input_screen":
            screen.blit(form_background, (0, 0))
            welcome_text = font.render("First, help us understand your health better!", True, WHITE)
            #screen.blit(welcome_text, (WIDTH // 2 - welcome_text.get_width() // 2, 50))

            for i, field in enumerate(input_fields):
                label_surface = small_font.render(field["label"], True, WHITE)
                screen.blit(label_surface, (field["rect"].x - label_surface.get_width() - 20, field["rect"].y + 10))
                shadow_rect = field["rect"].inflate(14, 14).move(3, 3)
                pygame.draw.rect(screen, (0, 0, 0, 120), shadow_rect, border_radius=12)
                #box_color = (70, 70, 90) if current_field == field["key"] else (50, 50, 70)
                box_color = BLACK 
                pygame.draw.rect(screen, box_color, field["rect"].inflate(10, 10), border_radius=12)
                pygame.draw.rect(screen, (180, 180, 255), field["rect"], 2, border_radius=12)
                text_surface = input_font.render(field["value"], True, WHITE)
                screen.blit(text_surface, (field["rect"].x + 10, field["rect"].y + 8))

            submit_rect = pygame.Rect(WIDTH // 2 - 120, 550, 240, 60)
            mouse_pos = pygame.mouse.get_pos()
            is_hover = submit_rect.collidepoint(mouse_pos)
            shadow_rect = submit_rect.inflate(10, 10).move(4, 4)
            pygame.draw.rect(screen, (0, 0, 0, 120), shadow_rect, border_radius=15)
            btn_color = (40, 180, 90) if is_hover else (30, 140, 70)
            pygame.draw.rect(screen, btn_color, submit_rect, border_radius=15)
            pygame.draw.rect(screen, (255, 255, 255), submit_rect, 3, border_radius=15)
            submit_text = font.render("Start Game", True, WHITE)
            screen.blit(submit_text, (submit_rect.x + (submit_rect.width - submit_text.get_width()) // 2,
                                    submit_rect.y + (submit_rect.height - submit_text.get_height()) // 2))

            if not form_music_played:
                try:
                    pygame.mixer.music.load("./sound/menu.mp3")
                    pygame.mixer.music.play(-1)
                    form_music_played = True
                    print("Form music started.")
                except Exception as e:
                    print("Error loading form music:", e)

            for event in events:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    for field in input_fields:
                        if field["rect"].inflate(10, 10).collidepoint(event.pos):
                            input_active = True
                            current_field = field["key"]
                            break
                    else:
                        input_active = False
                        current_field = None
                    if submit_rect.collidepoint(event.pos):
                        all_filled = all(field["value"].strip() != "" for field in input_fields if field["key"] != "final_score")
                        if all_filled:
                            user_data = {field["key"]: field["value"] for field in input_fields if field["key"] != "final_score"}
                            user_data["final_score"] = "0"
                            try:
                                with open("user_data.csv", "a", newline='') as f:
                                    writer = csv.DictWriter(f, fieldnames=["name", "age", "smoker", "health_issues", 
                                                                        "family_history_asthma", "exposure_pollutants", 
                                                                        "respiratory_symptoms", "allergy_history", 
                                                                        "final_score"])
                                    if f.tell() == 0:
                                        writer.writeheader()
                                    writer.writerow(user_data)
                                print("User data saved to user_data.csv")
                            except Exception as e:
                                print("Error saving user data to CSV:", e)
                            game_state = "game"
                            pygame.mixer.music.stop()
                            form_music_played = False
                            print("Submit button clicked, switching to game state")

                if event.type == pygame.KEYDOWN and input_active and current_field:
                    if event.key == pygame.K_BACKSPACE:
                        for field in input_fields:
                            if field["key"] == current_field:
                                field["value"] = field["value"][:-1]
                    else:
                        for field in input_fields:
                            if field["key"] == current_field:
                                if event.unicode.isprintable():
                                    field["value"] += event.unicode

        elif game_state == "game":
            #if ser and ser.is_open:
                #ser.write(b"1\n")
                # print("Sent '1'")  # uncomment to see spam
            if current_level == 2:
                bg_to_use = level2_background
            elif current_level == 3:
                bg_to_use = level3_background
            else:
                bg_to_use = game_background
            screen.blit(bg_to_use, (bg_x, 0))
            screen.blit(bg_to_use, (bg_x + WIDTH, 0))
            bg_x -= scroll_speed
            if bg_x <= -WIDTH:
                bg_x = 0

            if not game_over and not level_won and not show_level_win:
                if not game_music_played:
                    try:
                        pygame.mixer.music.load("./sound/background_music.mp3")
                        pygame.mixer.music.play(-1)
                        game_music_played = True
                        print("Game background music started.")
                    except Exception as e:
                        print("Error loading game background music:", e)
                
                keys = pygame.key.get_pressed()
                #if keys[pygame.K_UP] and not enemy_active:
                    #character.jump()
                # ---- Arduino integration ----
                if mode1_data is not None: 
                    tAB, tBC, acc, vib = mode1_data 
                    print(f"Last A: AB={tAB:.0f} BC={tBC:.0f}")
                    if tAB < 600 and tBC < 600:  # Jump on last good times
                        character.jump()
                        score+=1
                        print("JUMP on last good A:!")
                        mode1_data = None

                elif keys[pygame.K_UP] and not enemy_active:
                    character.jump()
                    print("JUMP (keyboard)")

                        
                        
                
                      
                        
                #elif arduino_mode == 0:
                   # character.freeze()


                if enemy_active and current_level in [2, 3]:
                    character.rect.bottom = enemy.rect.bottom - 30
                    character.y = character.rect.y
                character.update(enemy_active=enemy_active, level=current_level)

                if not enemy_active and not show_explosion_delay:
                    spawn_timer += dt
                    if spawn_timer > spawn_delay:
                        spawn_timer = 0
                        allowed_meteors = {
                            1: [3],
                            2: [2, 3],
                            3: [1, 2, 3]
                        }[current_level]
                        meteor_index = random.choice(allowed_meteors)
                        scale_factor = 1.5 + 0.3 * (current_level - 1)  # 1.5x base size
                        orig_w = OBSTACLE_ORIG_SIZES[meteor_index]['width']
                        orig_h = OBSTACLE_ORIG_SIZES[meteor_index]['height']
                        w = int(orig_w * scale_factor)
                        h = int(orig_h * scale_factor)
                        obstacle_x = WIDTH + 10
                        obstacle_y = 500 + 120 - h  # Align with player's ground_position
                        obs_rect = pygame.Rect(obstacle_x, obstacle_y, w, h)
                        obs_image = pygame.transform.scale(meteor_images[meteor_index], (w, h))
                        obstacles.append({
                            "rect": obs_rect,
                            "image": obs_image,
                            "meteor_index": meteor_index
                        })
                        if ser and ser.is_open:
                            ser.write(b"1\n")  # Send mode 1
                            print("Sent '1' to Arduino: Mode 1 activated")
                        print(f"Obstacle spawned: x={obstacle_x}, width={w}, height={h}, meteor_index={meteor_index}")

                for obstacle in obstacles[:]:
                    obstacle["rect"].x -= obstacle_speed
                    print(f"Obstacle position: x={obstacle['rect'].x}, right={obstacle['rect'].right}, width={obstacle['rect'].width}")
                    if character.rect.colliderect(obstacle["rect"]):
                        obstacles.remove(obstacle)
                        lives -= 1
                        print(f"Collision with obstacle at x={obstacle['rect'].x}, lives now {lives}")
                        try:
                            health_refill_sound = pygame.mixer.Sound("./sound/health_refill.wav")
                            health_refill_sound.play()
                            print("Health refill sound played")
                        except Exception as e:
                            print("Error loading health_refill.wav:", e)
                        if lives <= 0:
                            game_over = True
                            print("Game over triggered")
                        continue
                    if obstacle["rect"].right < 0:
                        obstacles.remove(obstacle)
                        score += 1
                        print(f"Obstacle cleared at x={obstacle['rect'].x}, score now {score}")
                        try:
                            bullet_refill_sound = pygame.mixer.Sound("./sound/bullet_refill.wav")
                            bullet_refill_sound.play()
                            print("Bullet refill sound played")
                        except Exception as e:
                            print("Error loading bullet_refill.wav:", e)

                if score >= target_score:
                    if current_level == 1:
                        show_level_win = True
                        print("Level 1 won, showing win screen")
                    elif current_level in [2, 3] and enemy_defeated and not show_explosion_delay:
                        if current_level < 3:
                            show_level_win = True
                            print(f"Level {current_level} won, showing win screen")
                        else:
                            level_won = True
                            print("Level 3 won, showing game complete")

                if not enemy_active and score >= enemy_spawn_score and not show_explosion_delay:
                    enemy.activate()
                    enemy_active = True
                    enemy_activation_time = time.time()
                    character.freeze()
                    enemy.rect.bottom = HEIGHT // 2 + 20
                    enemy.rect.right = WIDTH - 300
                    character.rect.bottom = enemy.rect.bottom - 30
                    character.y = character.rect.y
                    if current_level in [2, 3]:
                        enemy.rect.width = 160
                        enemy.rect.height = 160
                        enemy.rect.bottom = HEIGHT // 2 + 20
                        enemy.rect.right = WIDTH - 300
                    print(f"Enemy spawned at position {enemy.rect.topleft}, Player at {character.rect.topleft}")
                    # === MODE 2 ACTIVATION ===
                    global enemy_mode2_active, enemy_start_time, enemy_levelB_time
                    enemy_mode2_active = True
                    enemy_start_time = time.time()
                    enemy_levelB_time = 0.0

                    if ser and ser.is_open:
                        ser.write(b"2\n")
                        print("MODE 2 STARTED: 16s challenge → Hold Level B for 5s!")


                    if current_level in [2, 3] and not warning_sound_played:
                        try:
                            warning_sound = pygame.mixer.Sound("./sound/warning.mp3")
                            warning_sound.play()
                            warning_sound_played = True
                            print("Warning sound played")
                        except Exception as e:
                            print("Error loading warning sound:", e)

                if enemy_active:
                    result = enemy.update(keys)
                    if result == "timeout":
                        lives = 0
                        game_over = True
                        print("Enemy timeout, game over")
                    elif result:
                        try:
                            exp_sound = pygame.mixer.Sound("./sound/explosion1.wav")
                            exp_sound.play()
                            print("Explosion sound played")
                        except Exception as e:
                            print("Error loading explosion sound:", e)
                        exp_size = (enemy.rect.width, enemy.rect.height)
                        explosion_to_draw = pygame.transform.scale(explosion_image, exp_size)
                        explosion_pos = enemy.rect.topleft
                        explosion_start = time.time()
                        enemy_active = False
                        character.unfreeze()
                        score += 5
                        bullets.clear()
                        warning_sound_played = False
                        if current_level in [2, 3]:
                            enemy_defeated = True
                            show_explosion_delay = True
                            post_explosion_start = time.time()
                            print(f"Enemy defeated in Level {current_level}, starting explosion delay")
                        if score >= target_score and current_level == 1:
                            show_level_win = True
                            print("Level 1 won via enemy defeat, showing win screen")

                    if current_level in [2, 3] and keys[pygame.K_q] and enemy.defeat_start_time:
                        current_time = time.time()
                        if current_time - last_bullet_time >= bullet_cooldown:
                            bullet_x = character.rect.right
                            bullet_y = character.rect.centery - bullet_image.get_height() // 2
                            bullet_img = bullet_image if current_level == 2 else bullet3_image
                            bullets.append({
                                "rect": pygame.Rect(bullet_x, bullet_y, bullet_img.get_width(), bullet_img.get_height()),
                                "image": bullet_img
                            })
                            last_bullet_time = current_time
                            sound_file = "./sound/boss1shoot.mp3" if current_level == 2 else "./sound/shoot2.mp3"
                            try:
                                bullet_sound = pygame.mixer.Sound(sound_file)
                                bullet_sound.play()
                                print("Bullet sound played")
                            except Exception as e:
                                print("Error loading bullet sound:", e)

                for bullet in bullets[:]:
                    bullet["rect"].x += bullet_speed
                    if bullet["rect"].left > WIDTH or bullet["rect"].colliderect(enemy.rect):
                        bullets.remove(bullet)
                    else:
                        screen.blit(bullet["image"], bullet["rect"].topleft)

                character.draw(screen)
                for obstacle in obstacles:
                    screen.blit(obstacle["image"], obstacle["rect"].topleft)

                if enemy_active:
                    if current_level == 2:
                        screen.blit(enemy2_image, enemy.rect.topleft)
                    elif current_level == 3:
                        screen.blit(enemy3_image, enemy.rect.topleft)
                    else:
                        enemy.draw(screen)
                    print(f"Drawing enemy at {enemy.rect.topleft}")
                    q_text = small_font.render("Hold Q to defeat enemy!", True, (255, 255, 0))
                    #screen.blit(q_text, (WIDTH // 2 - q_text.get_width() // 2, 100))

                    if enemy.defeat_start_time:
                        progress = min(1, (time.time() - enemy.defeat_start_time) / enemy.defeat_duration)
                        pygame.draw.rect(screen, (100, 100, 100), (WIDTH // 4, 150, WIDTH // 2, 20))
                        pygame.draw.rect(screen, (0, 255, 0), (WIDTH // 4, 150, int(WIDTH // 2 * progress), 20))

                    time_left = max(0, enemy.timeout - (time.time() - enemy_activation_time))
                    timer_text = small_font.render(f"Time left: {int(time_left)}s", True, (255, 0, 0))
                    screen.blit(timer_text, (WIDTH // 2 - timer_text.get_width() // 2, 180))

                if explosion_to_draw:
                    screen.blit(explosion_to_draw, explosion_pos)
                    if time.time() - explosion_start >= explosion_duration:
                        explosion_to_draw = None
                        explosion_pos = None

                if show_explosion_delay and post_explosion_start:
                    if time.time() - post_explosion_start >= post_explosion_delay:
                        show_explosion_delay = False
                        post_explosion_start = None
                        if score >= target_score:
                            if current_level in [2, 3] and enemy_defeated:
                                if current_level < 3:
                                    show_level_win = True
                                    print(f"Level {current_level} won after explosion delay, showing win screen")
                                else:
                                    level_won = True
                                    print("Level 3 won after explosion delay, showing game complete")

                score_ratio = min(1.0, score / target_score)
                score_bar_length = int(BAR_WIDTH * score_ratio)
                if score > target_score:
                    extra_score_ratio = (score - target_score) / (enemy_spawn_score * 2)
                    score_bar_length += int(BAR_WIDTH * min(extra_score_ratio, 1.0))
                score_bar_rect = pygame.Rect(BAR_X_OFFSET, SCORE_BAR_Y, score_bar_length, BAR_HEIGHT)
                pygame.draw.rect(screen, GREEN, score_bar_rect)
                screen.blit(bullet_bar_icon, (10, SCORE_BAR_Y))

                lives_ratio = max(0.0, lives / 3.0)
                lives_bar_length = int(BAR_WIDTH * lives_ratio)
                lives_bar_rect = pygame.Rect(BAR_X_OFFSET, LIVES_BAR_Y, lives_bar_length, BAR_HEIGHT)
                pygame.draw.rect(screen, RED, lives_bar_rect)
                screen.blit(life_bar_icon, (10, LIVES_BAR_Y))

            elif game_over:
                screen.blit(menu_background, (0, 0))
                if not game_over_handled:
                    if game_music_played:
                        pygame.mixer.music.fadeout(1000)
                        game_music_played = False
                        print("Game background music faded out for game over")
                    try:
                        game_over_sound = pygame.mixer.Sound("./sound/gameover.mp3")
                        game_over_sound.play()
                        print("Game over sound played")
                    except Exception as e:
                        print("Error loading game over sound:", e)
                    user_data["final_score"] = str(score)
                    try:
                        with open("user_data.csv", "a", newline='') as f:
                            writer = csv.DictWriter(f, fieldnames=["name", "age", "smoker", "health_issues", 
                                                                "family_history_asthma", "exposure_pollutants", 
                                                                "respiratory_symptoms", "allergy_history", 
                                                                "final_score"])
                            writer.writerow(user_data)
                        print("Final score updated in user_data.csv")
                    except Exception as e:
                        print("Error updating final score in CSV:", e)
                    game_over_handled = True

                game_over_font.set_bold(True)
                over_text = game_over_font.render("Game Over!", True, BLACK)
                screen.blit(over_text, (WIDTH // 2 - over_text.get_width() // 2, HEIGHT // 3 - 100))
                score_font.set_bold(False)
                final_score_text = score_font.render(f"Final Score: {score}", True, WHITE)
                screen.blit(final_score_text, (WIDTH // 2 - final_score_text.get_width() // 2, HEIGHT // 3))
                pygame.draw.rect(screen, BLACK, restart_rect, border_radius=10)
                pygame.draw.rect(screen, RED, restart_rect, 2, border_radius=10)
                restart_text = font.render("Restart", True, WHITE)
                screen.blit(restart_text, (restart_rect.x + (restart_rect.width - restart_text.get_width()) // 2,
                                        restart_rect.y + (restart_rect.height - restart_text.get_height()) // 2))
                pygame.draw.rect(screen, BLACK, game_over_exit_rect, border_radius=10)
                pygame.draw.rect(screen, RED, game_over_exit_rect, 2, border_radius=10)
                exit_text = font.render("Exit", True, WHITE)
                screen.blit(exit_text, (game_over_exit_rect.x + (game_over_exit_rect.width - exit_text.get_width()) // 2,
                                        game_over_exit_rect.y + (game_over_exit_rect.height - exit_text.get_height()) // 2))

                for event in events:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        if restart_rect.collidepoint(event.pos):
                            score = 0
                            lives = 3
                            obstacles.clear()
                            spawn_timer = 0
                            enemy_active = False
                            enemy_defeated = False
                            enemy.reset(WIDTH - 100, HEIGHT - 130, 1)
                            character.reset(WIDTH // 4, 500)
                            game_over = False
                            level_won = False
                            show_level_win = False
                            current_level = 1
                            scroll_speed = 5
                            obstacle_speed = 6
                            game_state = "game"
                            for field in input_fields:
                                field["value"] = ""
                            menu_music_played = False
                            win_sound_played = False
                            game_over_handled = False
                            bullets.clear()
                            warning_sound_played = False
                            show_explosion_delay = False
                            print("Restart button clicked, restarting game")
                        elif game_over_exit_rect.collidepoint(event.pos):
                            running = False
                            print("Exit button clicked, quitting game")
                    if event.type == pygame.K_SPACE:
                        score = 0
                        lives = 3
                        obstacles.clear()
                        spawn_timer = 0
                        enemy_active = False
                        enemy_defeated = False
                        enemy.reset(WIDTH - 100, HEIGHT - 130, 1)
                        character.reset(WIDTH // 4, 500)
                        game_over = False
                        level_won = False
                        show_level_win = False
                        current_level = 1
                        scroll_speed = 5
                        obstacle_speed = 6
                        game_state = "game"
                        for field in input_fields:
                            field["value"] = ""
                        menu_music_played = False
                        win_sound_played = False
                        game_over_handled = False
                        bullets.clear()
                        warning_sound_played = False
                        show_explosion_delay = False
                        print("SPACE pressed, restarting game from game over")

            elif show_level_win:
                if not win_sound_played:
                    try:
                        win_sound = pygame.mixer.Sound("./sound/win.mp3")
                        win_sound.play()
                        win_sound_played = True
                        print("Win sound played for level win")
                    except Exception as e:
                        print("Error loading win sound:", e)
                pygame.mixer.music.stop()
                game_music_played = False
                screen.blit(win_background, (0, 0))
                win_font.set_bold(True)
                win_text = win_font.render(f"Congrats, you won Level {current_level}!", True, GREEN)
                screen.blit(win_text, (WIDTH // 2 - win_text.get_width() // 2, HEIGHT // 3 - 50))
                win_score_font.set_bold(True)
                final_score_text = win_score_font.render(f"Final Score: {score}", True, WHITE)
                screen.blit(final_score_text, (WIDTH // 2 - final_score_text.get_width() // 2, HEIGHT // 3 + 50))
                pygame.draw.rect(screen, BLACK, win_next_rect, border_radius=10)
                pygame.draw.rect(screen, RED, win_next_rect, 2, border_radius=10)
                next_text = font.render("Next Level", True, WHITE)
                screen.blit(next_text, (win_next_rect.x + (win_next_rect.width - next_text.get_width()) // 2,
                                       win_next_rect.y + (win_next_rect.height - next_text.get_height()) // 2))
                pygame.draw.rect(screen, BLACK, win_exit_rect, border_radius=10)
                pygame.draw.rect(screen, RED, win_exit_rect, 2, border_radius=10)
                exit_text = font.render("Exit", True, WHITE)
                screen.blit(exit_text, (win_exit_rect.x + (win_exit_rect.width - exit_text.get_width()) // 2,
                                       win_exit_rect.y + (win_exit_rect.height - exit_text.get_height()) // 2))

                for event in events:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        if win_next_rect.collidepoint(event.pos):
                            print(f"Next Level button clicked, transitioning to Level {current_level + 1}")
                            current_level += 1
                            scroll_speed += 2
                            obstacle_speed += 2
                            score = 0
                            lives = 3
                            obstacles.clear()
                            spawn_timer = 0
                            enemy_active = False
                            enemy_defeated = False
                            enemy.reset(WIDTH - 100, HEIGHT - 130, current_level)
                            character.reset(WIDTH // 4, 500)
                            show_level_win = False
                            win_sound_played = False
                            game_music_played = False
                            bullets.clear()
                            warning_sound_played = False
                            show_explosion_delay = False
                        elif win_exit_rect.collidepoint(event.pos):
                            running = False
                            print("Exit button clicked, quitting game")

            elif level_won:
                user_data["final_score"] = str(score)
                try:
                    with open("user_data.csv", "a", newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=["name", "age", "smoker", "health_issues", 
                                                              "family_history_asthma", "exposure_pollutants", 
                                                              "respiratory_symptoms", "allergy_history", 
                                                              "final_score"])
                        writer.writerow(user_data)
                    print("Final score updated in user_data.csv")
                except Exception as e:
                    print("Error updating final score in CSV:", e)

                if not win_sound_played:
                    try:
                        win_sound = pygame.mixer.Sound("./sound/win.mp3")
                        win_sound.play()
                        win_sound_played = True
                        print("Win sound played for game completion")
                    except Exception as e:
                        print("Error loading win sound:", e)

                pygame.mixer.music.stop()
                game_music_played = False
                screen.blit(win_background, (0, 0))
                win_font.set_bold(True)
                win_text = win_font.render(f"Congrats, you won Level {current_level}!", True, GREEN)
                screen.blit(win_text, (WIDTH // 2 - win_text.get_width() // 2, HEIGHT // 3 - 50))
                win_score_font.set_bold(True)
                final_score_text = win_score_font.render(f"Final Score: {score}", True, WHITE)
                screen.blit(final_score_text, (WIDTH // 2 - final_score_text.get_width() // 2, HEIGHT // 3 + 50))
                pygame.draw.rect(screen, BLACK, win_next_rect, border_radius=10)
                pygame.draw.rect(screen, RED, win_next_rect, 2, border_radius=10)
                restart_text = font.render("Restart", True, WHITE)
                screen.blit(restart_text, (win_next_rect.x + (win_next_rect.width - restart_text.get_width()) // 2,
                                          win_next_rect.y + (win_next_rect.height - restart_text.get_height()) // 2))
                pygame.draw.rect(screen, BLACK, win_exit_rect, border_radius=10)
                pygame.draw.rect(screen, RED, win_exit_rect, 2, border_radius=10)
                exit_text = font.render("Exit", True, WHITE)
                screen.blit(exit_text, (win_exit_rect.x + (win_exit_rect.width - exit_text.get_width()) // 2,
                                       win_exit_rect.y + (win_exit_rect.height - exit_text.get_height()) // 2))

                for event in events:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        if win_next_rect.collidepoint(event.pos):
                            score = 0
                            lives = 3
                            obstacles.clear()
                            spawn_timer = 0
                            enemy_active = False
                            enemy_defeated = False
                            enemy.reset(WIDTH - 100, HEIGHT - 130, 1)
                            character.reset(WIDTH // 4, 500)
                            game_over = False
                            level_won = False
                            show_level_win = False
                            current_level = 1
                            scroll_speed = 5
                            obstacle_speed = 6
                            game_state = "menu"
                            for field in input_fields:
                                field["value"] = ""
                            menu_music_played = False
                            win_sound_played = False
                            bullets.clear()
                            warning_sound_played = False
                            show_explosion_delay = False
                            print("Restart button clicked, restarting game from Level 3 win")
                        elif win_exit_rect.collidepoint(event.pos):
                            running = False
                            print("Exit button clicked, quitting game")

        pygame.display.flip()
        await asyncio.sleep(1.0 / 60)

    pygame.quit()

if platform.system() == "Emscripten":
    asyncio.ensure_future(main())
else:
    if __name__ == "__main__":
        asyncio.run(main())
