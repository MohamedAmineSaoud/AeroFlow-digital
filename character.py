import pygame
import time

class Character:
    def __init__(self, image_path, x, y, screen_height):
        self.is_frozen = False
        try:
            self.image = pygame.image.load(image_path)
            self.image = pygame.transform.scale(self.image, (160, 160))
            print("Character image loaded and scaled successfully.")
        except Exception as e:
            print("Error loading character image:", e)
            self.image = pygame.Surface((160, 160))
            self.image.fill((0, 255, 0))

        self.width, self.height = self.image.get_size()
        self.x = x
        self.y = y
        self.velocity = 0
        self.gravity = 0.8
        self.jump_strength = -28
        hitbox_scale = 0.75
        hitbox_width = int(self.width * hitbox_scale)
        hitbox_height = int(self.height * hitbox_scale)
        self.rect = pygame.Rect(x, y, hitbox_width, hitbox_height)
        self.screen_height = screen_height
        self.ground_position = 500
    
    def freeze(self):
        self.is_frozen = True

    def unfreeze(self):
        self.is_frozen = False
    
    def update(self, enemy_active=False, level=1):
        if self.is_frozen and enemy_active and level == 2:
            # Still update velocity for jumping, but don't apply gravity or other movements
            if self.y >= self.ground_position and self.velocity < 0:  # Allow jump velocity to take effect
                self.y += self.velocity
            self.rect.topleft = (self.x + (self.width - self.rect.width) // 2, self.y)
            return
        if self.is_frozen:
            return
        self.velocity += self.gravity
        self.y += self.velocity
        if self.y > self.ground_position:
            self.y = self.ground_position
            self.velocity = 0
        self.rect.topleft = (self.x + (self.width - self.rect.width) // 2, self.y)
    
    
    def jump(self):
        if self.y >= self.ground_position:
            if self.is_frozen:
                self.unfreeze()  # Temporarily unfreeze to allow jump
            self.velocity = self.jump_strength

    def draw(self, screen):
        screen.blit(self.image, (self.x, int(self.y)))
    
    def reset(self, x, y):
        self.x = x
        self.y = y
        self.velocity = 0
        hitbox_scale = 0.75
        hitbox_width = int(160 * hitbox_scale)
        hitbox_height = int(160 * hitbox_scale)
        self.rect = pygame.Rect(x, y, hitbox_width, hitbox_height)
        self.ground_position = 500

class Enemy:
    def __init__(self, x, y, screen_width, level):
        self.image = pygame.Surface((60, 80))
        self.image.fill((200, 0, 200))
        self.rect = self.image.get_rect(topleft=(x, y))
        self.defeat_start_time = None
        self.defeat_duration = 10 if level == 3 else 5 if level == 2 else 3  # 3s for Level 1, 5s for Level 2, 10s for Level 3
        self.timeout = 30 if level == 3 else 25 if level == 2 else 20  # Adjusted timeouts
        self.active = False
        self.activation_time = 0
        self.level = level
    
    def activate(self):
        self.active = True
        self.defeat_start_time = None
        self.activation_time = time.time()
    
    def update(self, keys):
        if not self.active:
            return False
        
        if keys[pygame.K_q]:
            if self.defeat_start_time is None:
                self.defeat_start_time = time.time()
                print("Started holding Q")
            elif time.time() - self.defeat_start_time >= self.defeat_duration:
                self.active = False
                print(f"Enemy defeated successfully in Level {self.level}")
                return True
        else:
            self.defeat_start_time = None
        
        if time.time() - self.activation_time >= self.timeout:
            print("Enemy timeout reached")
            return "timeout"
        
        return False
    
    def draw(self, screen):
        if self.active:
            screen.blit(self.image, self.rect)
    
    def reset(self, x, y, level):
        self.rect.topleft = (x, y)
        self.active = False
        self.defeat_start_time = None
        self.activation_time = 0
        self.level = level
        self.defeat_duration = 10 if level == 3 else 5 if level == 2 else 3
