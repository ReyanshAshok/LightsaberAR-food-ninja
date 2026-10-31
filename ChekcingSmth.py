import cv2
import mediapipe as mp
import pygame
import numpy as np
import math
import random

# Initialize pygame
pygame.init()
window_size = (800, 600)
screen = pygame.display.set_mode(window_size)
pygame.display.set_caption("AR Lightsaber - May the Force be with you!")

# Initialize sound mixer
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

# Mediapipe hands setup
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7, 
    min_tracking_confidence=0.7
)

# Webcam setup
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# Lightsaber colors (RGB)
SABER_COLORS = {
    'blue': [(0, 100, 255), (100, 200, 255), (200, 230, 255)],
    'green': [(0, 255, 0), (100, 255, 100), (200, 255, 200)],
    'red': [(255, 0, 0), (255, 100, 100), (255, 200, 200)],
    'purple': [(255, 0, 255), (255, 100, 255), (255, 200, 255)]
}

current_color = 'blue'
color_index = 0

gravity = 0.5 

explosion_group = pygame.sprite.Group()
class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, size):
        pygame.sprite.Sprite.__init__(self)
        self.images = []
        for i in range(1, 6):
            img = pygame.image.load(f"exp{i}.png")
            self.images.append(img)
        self.index = 0
        self.image = self.images[self.index]
        self.rect = self.image.get_rect()
        self.rect.center = [x, y]
        self.counter = 0

    def update(self):
        explosion_speed = 3
        self.counter += 1
        if self.counter >= explosion_speed and self.index < len(self.images) - 1:
            self.counter = 0
            self.index += 1
            self.image = self.images[self.index]
        if self.index >= len(self.images) - 1 and self.counter >= explosion_speed:
            self.kill()


class Fruit:
    def __init__(self, x, y, image):
        self.x = x
        self.y = y
        self.image = image
        self.width = image.get_width()
        self.height = image.get_height()
        self.vx = random.uniform(-7,7)
        self.vy = random.uniform(-25, -20)  # launch height

    def update(self):
        self.vy += 0.5  # gravity
        self.x += self.vx
        self.y += self.vy

    def draw(self, surface):
        # Draw the image centered
        surface.blit(self.image, (int(self.x - self.width / 2), int(self.y - self.height / 2)))

fruits = []
fruit_images = [
    pygame.image.load("Baby Yoda.png").convert_alpha(),
    pygame.image.load("clone trooper.png").convert_alpha(),
    pygame.image.load("Darth Vader.png").convert_alpha(),
    pygame.image.load("storm trooper.png").convert_alpha()
]
fruit_images = [pygame.transform.scale(img, (60, 60)) for img in fruit_images]

def spawn_fruit():
    x = random.randint(100, 700)
    y = 600  # bottom of screen
    image = random.choice(fruit_images)
    fruits.append(Fruit(x, y, image))


# Sound effects (simple beeps - in a real implementation you'd load .wav files)
def create_hum_sound():
    """Generate a simple hum sound effect"""
    duration = 0.1
    sample_rate = 22050
    frames = int(duration * sample_rate)
    arr = np.zeros((frames, 2))
    
    for i in range(frames):
        wave = 0.3 * np.sin(2 * np.pi * 200 * i / sample_rate)
        arr[i] = [wave, wave]
    
    return (arr * 32767).astype(np.int16)

# Create sound
hum_sound = pygame.sndarray.make_sound(create_hum_sound())

def draw_glowing_line(surface, color_set, start_pos, end_pos, base_width=8):
    """Draw a glowing lightsaber with smooth gradient and a fully blended tip"""
    core_color = color_set[0]
    
    # Create a transparent surface for the blade
    blade_surf = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

    # Outer glow layers (from largest to smallest)
    for i in range(4, 0, -1):
        width = base_width + i * 6
        alpha = int(60 + i * 30)  # gradually stronger toward the core
        color = (*core_color, alpha)
        pygame.draw.line(blade_surf, color, start_pos, end_pos, width)
        # Draw tip as a circle at the end to blend with line
        pygame.draw.circle(blade_surf, color, (int(end_pos[0]), int(end_pos[1])), width // 2)

    # Core line
    pygame.draw.line(blade_surf, core_color, start_pos, end_pos, base_width)
    
    # Core tip
    pygame.draw.circle(blade_surf, core_color, (int(end_pos[0]), int(end_pos[1])), base_width // 2)

    # Blit the blade surface onto the main screen
    surface.blit(blade_surf, (0, 0))



def draw_lightsaber_hilt(surface, pos, angle, handedness):
    """Draw a more detailed lightsaber hilt"""
    hilt_length = 80
    hilt_width = 18
    
    # Calculate end point of hilt
    end_x = pos[0] - hilt_length * math.cos(angle)
    end_y = pos[1] - hilt_length * math.sin(angle)
    
    # Base hilt (dark metallic outer body)
    pygame.draw.line(surface, (70, 70, 70), pos, (end_x, end_y), hilt_width)
    
    # Inner metallic highlight (to fake gradient)   
    pygame.draw.line(surface, (160, 160, 160), pos, (end_x, end_y), int(hilt_width * 0.4))
    
    # Grip section (black band near bottom)
    grip_x = pos[0] - (hilt_length * 0.7) * math.cos(angle)
    grip_y = pos[1] - (hilt_length * 0.7) * math.sin(angle)
    grip_end_x = pos[0] - (hilt_length * 0.9) * math.cos(angle)
    grip_end_y = pos[1] - (hilt_length * 0.9) * math.sin(angle)
    pygame.draw.line(surface, (20, 20, 20), (grip_x, grip_y), (grip_end_x, grip_end_y), hilt_width + 4)
    
    # Emitter section (lighter band near blade)
    emitter_x = pos[0] - (hilt_length * 0.1) * math.cos(angle)
    emitter_y = pos[1] - (hilt_length * 0.1) * math.sin(angle)
    emitter_end_x = pos[0] - (hilt_length * 0.2) * math.cos(angle)
    emitter_end_y = pos[1] - (hilt_length * 0.2) * math.sin(angle)
    pygame.draw.line(surface, (200, 200, 200), (emitter_x, emitter_y), (emitter_end_x, emitter_end_y), hilt_width + 6)
    
    # Red activation button
    button_x = pos[0] - (hilt_length * 0.4) * math.cos(angle)
    button_y = pos[1] - (hilt_length * 0.4) * math.sin(angle)
    pygame.draw.circle(surface, (200, 30, 30), (int(button_x), int(button_y)), 4)


def calculate_blade_direction_from_knuckles(hand_landmarks, handedness):
    """Calculate blade direction based on knuckle alignment"""
    # Get knuckle positions (MCP joints)
    index_mcp = hand_landmarks.landmark[5]    # Index finger MCP
  # Ring finger MCP
    pinky_mcp = hand_landmarks.landmark[17]   # Pinky MCP
    
    # Create a line through the knuckles using index and pinky MCP
    # This gives us the orientation of the knuckle line
    dx = pinky_mcp.x - index_mcp.x
    dy = pinky_mcp.y - index_mcp.y
    
    # The blade should be perpendicular to the knuckle line
    # Rotate 90 degrees: (dx, dy) -> (-dy, dx)
    # dx = -dy_knuckles
    # dy = dx_knuckles
    
    # Normalize the direction vector
    length = math.sqrt(dx*dx + dy*dy)
    if length > 0:
        dx /= length
        dy /= length
    
    return dx, dy

def is_fist_closed(hand_landmarks):
    """Detect if the hand is making a fist (lightsaber grip)"""
    # Check if fingertips are below their respective PIP joints
    fingers_down = 0
    
    # Index finger (landmarks 8 and 6)
    if hand_landmarks.landmark[8].y > hand_landmarks.landmark[6].y:
        fingers_down += 1
    
    # Middle finger (landmarks 12 and 10)
    if hand_landmarks.landmark[12].y > hand_landmarks.landmark[10].y:
        fingers_down += 1
    
    # Ring finger (landmarks 16 and 14)
    if hand_landmarks.landmark[16].y > hand_landmarks.landmark[14].y:
        fingers_down += 1
    
    # Pinky finger (landmarks 20 and 18)
    if hand_landmarks.landmark[20].y > hand_landmarks.landmark[18].y:
        fingers_down += 1
    
    # Thumb (landmarks 4 and 3) - different check
    if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
        fingers_down += 1
    
    return fingers_down >= 3  # At least 3 fingers in fist position

# Game loop variables
clock = pygame.time.Clock()
running = True
frame_count = 0
saber_active = {}  # Track active sabers per hand

fruits = []  # List of active fruits

# Instructions text
font = pygame.font.Font(None, 36)

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_c:
                # Change lightsaber color
                colors = list(SABER_COLORS.keys())
                color_index = (color_index + 1) % len(colors)
                current_color = colors[color_index]
            elif event.key == pygame.K_SPACE:
                # Play activation sound
                hum_sound.play()

    # Capture frame
    success, frame = cap.read()
    if not success:
        continue

    # Flip frame for selfie-view and convert to RGB
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)

    # Resize frame to match window size
    frame_resized = cv2.resize(rgb, window_size)
    frame_surface = pygame.surfarray.make_surface(np.rot90(frame_resized))

    # Draw the camera feed
    screen.blit(frame_surface, (0, 0))

        # --- FRUIT LOGIC ---
    if frame_count % 60 == 0:
        spawn_fruit()

    for fruit in fruits[:]:
        fruit.update()
        fruit.draw(screen)

    explosion_group.update()
    explosion_group.draw(screen)
    # --- HAND / SABER LOGIC ---
    if results.multi_hand_landmarks and results.multi_handedness:
        for hand_landmarks, hand_handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            handedness = hand_handedness.classification[0].label
            hand_id = f"{handedness}_{hand_handedness.classification[0].index}"
            
            # Check if hand is in fist position (gripping lightsaber)
            is_gripping = is_fist_closed(hand_landmarks)
            
            if is_gripping:
                # Calculate hilt position (wrist area)
                x_wrist = 800 - hand_landmarks.landmark[0].x * window_size[0]
                y_wrist = hand_landmarks.landmark[0].y * window_size[1]
                x_index = 800 - hand_landmarks.landmark[5].x * window_size[0]
                y_index = hand_landmarks.landmark[5].y * window_size[1]
                x_pinky = 800 - hand_landmarks.landmark[17].x * window_size[0]
                y_pinky = hand_landmarks.landmark[17].y * window_size[1]

                wrist_x = int((x_wrist + x_index + x_pinky) / 3)
                wrist_y = int((y_wrist + y_index + y_pinky) / 3)
                
                # Get blade direction
                dx, dy = calculate_blade_direction_from_knuckles(hand_landmarks, handedness)
                dx = -dx  # Flip for left hand
                
                # Calculate angle for hilt drawing
                angle = math.atan2(dy, dx) + math.pi

                # Hilt position (slightly offset from wrist)
                hilt_offset = 0
                hilt_x = int(wrist_x + hilt_offset * dx)+50
                hilt_y = int(wrist_y + hilt_offset * dy)-20
                
                # Blade extends from hilt
                blade_length = 400
                blade_end_x = int(hilt_x + blade_length * math.cos(angle))
                blade_end_y = int(hilt_y + blade_length * math.sin(angle))
                
                # Draw lightsaber hilt
                draw_lightsaber_hilt(screen, (hilt_x, hilt_y), angle, handedness)
                
                # Draw glowing lightsaber blade
                colors = SABER_COLORS[current_color]
                draw_glowing_line(screen, colors, (hilt_x, hilt_y), (blade_end_x, blade_end_y))
                
                # Spark effects
                for _ in range(3):
                    spark_t = random.random()
                    spark_x = int(hilt_x + (blade_end_x - hilt_x) * spark_t + random.randint(-5, 5))
                    spark_y = int(hilt_y + (blade_end_y - hilt_y) * spark_t + random.randint(-5, 5))
                    pygame.draw.circle(screen, colors[2], (spark_x, spark_y), 2)
                
                # Mark saber as active
                saber_active[hand_id] = True
              # picks a random PNG
            saber_vec = pygame.math.Vector2(blade_end_x - hilt_x, blade_end_y - hilt_y)
            saber_len = saber_vec.length()
            saber_dir = saber_vec.normalize() if saber_len > 0 else pygame.math.Vector2()

            for fruit in fruits[:]:
                fruit_vec = pygame.math.Vector2(fruit.x - hilt_x, fruit.y - hilt_y)
                proj_len = fruit_vec.dot(saber_dir)

                if 0 <= proj_len <= saber_len:
                    closest_point = pygame.math.Vector2(hilt_x, hilt_y) + saber_dir * proj_len
                    dist = (pygame.math.Vector2(fruit.x, fruit.y) - closest_point).length()

                    if dist < fruit.image.get_width() // 2:
                        explosion = Explosion(fruit.x, fruit.y, fruit.image.get_width())
                        explosion_group.add(explosion)
                        fruits.remove(fruit)

                
                # Play hum sound occasionally
                if frame_count % 30 == 0:
                    hum_sound.play()
            else:
                saber_active[hand_id] = False

    # Draw instructions
    instructions = [
        "Make a fist to activate lightsaber",
        f"Press 'C' to change color (Current: {current_color.upper()})",
        "Press SPACE for sound effect",
        "May the Force be with you!"
    ]
    
    for i, instruction in enumerate(instructions):
        text_surface = font.render(instruction, True, (255, 255, 255))
        screen.blit(text_surface, (10, 10 + i * 30))

    # Update display
    pygame.display.flip()
    clock.tick(60)
    frame_count += 1

# Cleanup
cap.release()
pygame.quit()
