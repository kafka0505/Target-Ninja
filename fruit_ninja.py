import pygame
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import urllib.request
import random
import math
import os
import sys

def main():
    pygame.init()

    # Constants
    WIDTH, HEIGHT = 1280, 720
    FPS = 60
    GRAVITY = 0.5
    
    # Setup Display
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Webcam Fruit Ninja")
    clock = pygame.time.Clock()

    # Setup OpenCV and MediaPipe
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    # Automatic download of model file if not present
    model_path = "hand_landmarker.task"
    if not os.path.exists(model_path):
        print("Downloading hand_landmarker.task model...")
        model_url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
        try:
            urllib.request.urlretrieve(model_url, model_path)
            print("Download complete!")
        except Exception as e:
            print(f"Error downloading model: {e}")
            print("Please download hand_landmarker.task manually and place it in the same directory.")
            sys.exit(1)

    base_options = python.BaseOptions(model_asset_path=model_path)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5
    )
    detector = vision.HandLandmarker.create_from_options(options)

    # ---------------------------------------------------------
    # ASSET LOADING & INSTRUCTIONS
    # ---------------------------------------------------------
    # Place your custom PNG assets in the 'assets' folder next to this script.
    # The script expects the following files:
    # 
    # Whole fruits:
    # - assets/banana.png
    # - assets/apple.png
    # - assets/orange.png
    # - assets/mango.png
    # - assets/grape.png
    #
    # Sliced fruits (Should be the fruit split apart in a single image):
    # - assets/banana_sliced.png
    # - assets/apple_sliced.png
    # - assets/orange_sliced.png
    # - assets/mango_sliced.png
    # - assets/grape_sliced.png
    # ---------------------------------------------------------
    FRUIT_TYPES = ['banana', 'apple', 'orange', 'mango', 'grape']
    FRUIT_COLORS = {
        'banana': (255, 255, 0),
        'apple': (255, 0, 0),
        'orange': (255, 165, 0),
        'mango': (255, 204, 0),
        'grape': (128, 0, 128)
    }

    assets = {}
    
    # Automatically create the assets directory if it doesn't exist
    os.makedirs("assets", exist_ok=True)

    for f_type in FRUIT_TYPES:
        whole_path = os.path.join("assets", f"{f_type}.png")
        sliced_path = os.path.join("assets", f"{f_type}_sliced.png")
        
        whole_img = None
        sliced_img = None
        
        try:
            if os.path.exists(whole_path):
                whole_img = pygame.image.load(whole_path).convert_alpha()
                # Scale images appropriately to ~100x100
                whole_img = pygame.transform.scale(whole_img, (100, 100))
            if os.path.exists(sliced_path):
                sliced_img = pygame.image.load(sliced_path).convert_alpha()
                # Scale sliced images appropriately
                sliced_img = pygame.transform.scale(sliced_img, (120, 100))
        except Exception as e:
            print(f"Warning: Could not load images for {f_type}: {e}")
            
        assets[f_type] = {'whole': whole_img, 'sliced': sliced_img}

    # Particle System for Visual Juice
    class Particle:
        def __init__(self, x, y, color):
            self.x = x
            self.y = y
            self.vx = random.uniform(-8, 8)
            self.vy = random.uniform(-8, 8)
            self.radius = random.uniform(4, 10)
            self.color = color
            self.life = 255
            self.decay = random.uniform(8, 15)

        def update(self):
            self.x += self.vx
            self.y += self.vy
            self.vy += GRAVITY * 0.5  # Particles also have slight gravity
            self.life -= self.decay

        def draw(self, surface):
            if self.life > 0:
                # Create a small surface with per-pixel alpha for fading
                surf = pygame.Surface((int(self.radius * 2), int(self.radius * 2)), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*self.color, int(self.life)), (int(self.radius), int(self.radius)), int(self.radius))
                surface.blit(surf, (int(self.x - self.radius), int(self.y - self.radius)))

    class Fruit:
        def __init__(self):
            self.type = random.choice(FRUIT_TYPES)
            self.radius = 50
            self.x = random.randint(200, WIDTH - 200)
            self.y = HEIGHT + self.radius
            
            # Launch towards the upper-middle part of the screen
            target_x = WIDTH / 2 + random.randint(-300, 300)
            self.vx = (target_x - self.x) / 60.0
            self.vy = random.uniform(-22, -28)
            
            self.state = "WHOLE"
            self.sliced_timer = 0
            self.color = FRUIT_COLORS[self.type]
            
            # Attributes for the split halves
            self.left_x = self.x
            self.left_y = self.y
            self.left_vx = 0
            self.left_vy = 0
            
            self.right_x = self.x
            self.right_y = self.y
            self.right_vx = 0
            self.right_vy = 0

            # Rotation dynamics
            self.angle = 0
            self.angular_velocity = random.uniform(-6, 6)
            self.left_angle = 0
            self.right_angle = 0

        def slice_it(self):
            self.state = "SLICED"
            self.left_x, self.left_y = self.x, self.y
            self.right_x, self.right_y = self.x, self.y
            
            # Apply an impulse to fly apart in opposite horizontal directions
            self.left_vx = self.vx - random.uniform(3, 8)
            self.left_vy = self.vy
            self.right_vx = self.vx + random.uniform(3, 8)
            self.right_vy = self.vy
            
            self.left_angle = self.angle
            self.right_angle = self.angle

        def update(self):
            if self.state == "WHOLE":
                self.x += self.vx
                self.y += self.vy
                self.vy += GRAVITY
                self.angle += self.angular_velocity
            elif self.state == "SLICED":
                self.left_x += self.left_vx
                self.left_y += self.left_vy
                self.left_vy += GRAVITY
                self.left_angle += self.angular_velocity - 2
                
                self.right_x += self.right_vx
                self.right_y += self.right_vy
                self.right_vy += GRAVITY
                self.right_angle += self.angular_velocity + 2
                
                self.sliced_timer += 1

        def draw(self, surface):
            if self.state == "WHOLE":
                img = assets[self.type]['whole']
                if img:
                    rotated_img = pygame.transform.rotate(img, self.angle)
                    rect = rotated_img.get_rect(center=(int(self.x), int(self.y)))
                    surface.blit(rotated_img, rect.topleft)
                else:
                    # Fallback geometry if image is missing
                    pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
                    pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), self.radius, 3)
            elif self.state == "SLICED":
                img = assets[self.type]['sliced']
                if img:
                    # Dynamically crop the user's sliced image exactly in half
                    half_width = img.get_width() // 2
                    left_surf = img.subsurface((0, 0, half_width, img.get_height()))
                    right_surf = img.subsurface((half_width, 0, half_width, img.get_height()))
                    
                    rot_left = pygame.transform.rotate(left_surf, self.left_angle)
                    rect_left = rot_left.get_rect(center=(int(self.left_x), int(self.left_y)))
                    surface.blit(rot_left, rect_left.topleft)
                    
                    rot_right = pygame.transform.rotate(right_surf, self.right_angle)
                    rect_right = rot_right.get_rect(center=(int(self.right_x), int(self.right_y)))
                    surface.blit(rot_right, rect_right.topleft)
                else:
                    # Fallback geometry for sliced parts
                    pygame.draw.circle(surface, self.color, (int(self.left_x), int(self.left_y)), self.radius, draw_bottom_left=True, draw_top_left=True)
                    pygame.draw.circle(surface, self.color, (int(self.right_x), int(self.right_y)), self.radius, draw_bottom_right=True, draw_top_right=True)


    def check_slice(prev_pos, curr_pos, fruit):
        """
        Calculates if the line segment (finger_prev, finger_curr) intersects
        the circular bounding box of the fruit.
        """
        if prev_pos is None or curr_pos is None:
            return False
        
        px, py = fruit.x, fruit.y
        x1, y1 = prev_pos
        x2, y2 = curr_pos
        
        line_mag = math.hypot(x2 - x1, y2 - y1)
        if line_mag < 0.0001:
            dist = math.hypot(px - x1, py - y1)
            return dist < fruit.radius
            
        # Projection of point onto line segment
        u = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / (line_mag ** 2)
        if u < 0:
            closest_x, closest_y = x1, y1
        elif u > 1:
            closest_x, closest_y = x2, y2
        else:
            closest_x = x1 + u * (x2 - x1)
            closest_y = y1 + u * (y2 - y1)
            
        dist = math.hypot(px - closest_x, py - closest_y)
        return dist < fruit.radius

    # Game State Variables
    trail_points = []
    TRAIL_LENGTH = 15

    score = 0
    lives = 3
    
    font = pygame.font.SysFont(None, 64)
    small_font = pygame.font.SysFont(None, 36)

    fruits = []
    particles = []
    spawn_timer = 0

    running = True
    prev_finger_pos = None

    while running:
        # 1. Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    
        # 2. Camera Capture & MediaPipe Processing
        ret, frame = cap.read()
        if not ret:
            clock.tick(FPS)
            continue
            
        # Mirror the webcam feed to feel natural to the player
        frame = cv2.flip(frame, 1)
        # Ensure it fits our Pygame window resolution
        frame = cv2.resize(frame, (WIDTH, HEIGHT))
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # OPTIMIZATION: Run MediaPipe Hand tracking on a significantly smaller frame
        # This prevents Massive Input lag while still maintaining normalized landmarks!
        small_frame = cv2.resize(frame_rgb, (320, 180))
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=small_frame)
        results = detector.detect(mp_image)
        
        curr_finger_pos = None
        if results.hand_landmarks:
            for hand_landmarks in results.hand_landmarks:
                # Landmark 8 is the Index Finger Tip
                index_tip = hand_landmarks[8]
                # Normalized coordinates map perfectly back to the original WIDTH/HEIGHT
                curr_finger_pos = (int(index_tip.x * WIDTH), int(index_tip.y * HEIGHT))
                break  # Just track the first detected hand
                
        # Update glowing slice trail
        if curr_finger_pos:
            trail_points.append(curr_finger_pos)
            if len(trail_points) > TRAIL_LENGTH:
                trail_points.pop(0)
        else:
            # Fade trail if finger disappears
            if trail_points:
                trail_points.pop(0)
                
        # 3. Game Logic
        if lives > 0:
            spawn_timer += 1
            if spawn_timer > 50:  # Spawn interval
                fruits.append(Fruit())
                spawn_timer = 0
                
            for fruit in fruits[:]:
                fruit.update()
                
                # Check for successful slice
                if fruit.state == "WHOLE" and prev_finger_pos and curr_finger_pos:
                    if check_slice(prev_finger_pos, curr_finger_pos, fruit):
                        fruit.slice_it()
                        score += 10
                        # Spawn Visual Juice Particles
                        for _ in range(15):
                            particles.append(Particle(fruit.x, fruit.y, fruit.color))
                        
                # Kill fruit if it drops off screen
                if fruit.state == "WHOLE" and fruit.y > HEIGHT + 100 and fruit.vy > 0:
                    lives -= 1
                    fruits.remove(fruit)
                elif fruit.state == "SLICED" and fruit.sliced_timer > 100:
                    fruits.remove(fruit)

            # Update particles
            for p in particles[:]:
                p.update()
                if p.life <= 0:
                    particles.remove(p)
                    
        # 4. Rendering Phase
        # Lightning-fast conversion from OpenCV RGB to Pygame Surface (No loop iterations)
        frame_surface = pygame.image.frombuffer(frame_rgb.tobytes(), (WIDTH, HEIGHT), 'RGB')
        screen.blit(frame_surface, (0, 0))
        
        # Draw fruits
        for fruit in fruits:
            fruit.draw(screen)
            
        # Draw particles
        for p in particles:
            p.draw(screen)
            
        # Draw slicing trail (Aesthetic blade curve)
        if len(trail_points) > 1:
            for i in range(1, len(trail_points)):
                thickness = int((i / len(trail_points)) * 14)
                # Cyan blade color
                pygame.draw.line(screen, (0, 255, 255), trail_points[i-1], trail_points[i], thickness)
                
        # Draw User Interface
        score_shadow = font.render(f"Score: {score}", True, (0, 0, 0))
        score_text = font.render(f"Score: {score}", True, (255, 255, 255))
        screen.blit(score_shadow, (22, 22))
        screen.blit(score_text, (20, 20))
        
        lives_shadow = font.render(f"Lives: {'O ' * lives}", True, (0, 0, 0))
        lives_text = font.render(f"Lives: {'O ' * lives}", True, (255, 50, 50))
        screen.blit(lives_shadow, (WIDTH - 250 + 2, 22))
        screen.blit(lives_text, (WIDTH - 250, 20))
        
        # Game Over Screen Overlay
        if lives <= 0:
            game_over_shadow = font.render("GAME OVER", True, (0, 0, 0))
            game_over_text = font.render("GAME OVER", True, (255, 0, 0))
            text_rect = game_over_text.get_rect(center=(WIDTH/2, HEIGHT/2))
            
            screen.blit(game_over_shadow, (text_rect.x + 4, text_rect.y + 4))
            screen.blit(game_over_text, text_rect)
            
            restart_text = small_font.render("Press ESC to exit", True, (255, 255, 255))
            restart_rect = restart_text.get_rect(center=(WIDTH/2, HEIGHT/2 + 60))
            screen.blit(restart_text, restart_rect)
            
        # Swap buffers & enforce framerate
        pygame.display.flip()
        clock.tick(FPS)
        
        prev_finger_pos = curr_finger_pos

    cap.release()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
