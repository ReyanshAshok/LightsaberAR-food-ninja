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

# Lightsaber colors (RGB)
SABER_COLORS = {
    'blue': [(0, 100, 255), (100, 200, 255), (200, 230, 255)],
    'green': [(0, 255, 0), (100, 255, 100), (200, 255, 200)],
    'red': [(255, 0, 0), (255, 100, 100), (255, 200, 200)],
    'purple': [(255, 0, 255), (255, 100, 255), (255, 200, 255)]
}

current_color = 'blue'
color_index = 0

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
    """Draw a glowing lightsaber blade with multiple layers"""
    # Draw outer glow (largest, most transparent)
    for i, color in enumerate(reversed(color_set)):
        width = base_width + (len(color_set) - i - 1) * 6
        pygame.draw.line(surface, color, start_pos, end_pos, width)

def draw_lightsaber_hilt(surface, pos, angle, handedness):
    """Draw a simple lightsaber hilt"""
    hilt_length = 60
    hilt_width = 30
    
    # Calculate hilt end position
    end_x = pos[0] - hilt_length * math.cos(angle)
    end_y = pos[1] - hilt_length * math.sin(angle)
    
    # Draw hilt body
    pygame.draw.line(surface, (80, 80, 80), pos, (end_x, end_y), hilt_width)
    pygame.draw.line(surface, (120, 120, 120), pos, (end_x, end_y), hilt_width - 2)
    
    # Draw activation button
    button_x = pos[0] - (hilt_length * 0.3) * math.cos(angle)
    button_y = pos[1] - (hilt_length * 0.3) * math.sin(angle)
    pygame.draw.circle(surface, (255, 0, 0), (int(button_x), int(button_y)), 3)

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

    # Process hand landmarks
    if results.multi_hand_landmarks and results.multi_handedness:
        for hand_landmarks, hand_handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            handedness = hand_handedness.classification[0].label
            hand_id = f"{handedness}_{hand_handedness.classification[0].index}"
            
            # Check if hand is in fist position (gripping lightsaber)
            is_gripping = is_fist_closed(hand_landmarks)
            
            if is_gripping:
                # Calculate hilt position (wrist area)
                x_wrist = 800-hand_landmarks.landmark[0].x * window_size[0]
                y_wrist = hand_landmarks.landmark[0].y * window_size[1]
                x_index = 800-hand_landmarks.landmark[5].x * window_size[0]
                y_index = hand_landmarks.landmark[5].y * window_size[1]
                x_pinky = 800-hand_landmarks.landmark[17].x * window_size[0]
                y_pinky = hand_landmarks.landmark[17].y * window_size[1]

                wrist_x = int((x_wrist + x_index + x_pinky) / 3)
                wrist_y = int((y_wrist + y_index + y_pinky) / 3)
                
                # Get blade direction
                dx, dy = calculate_blade_direction_from_knuckles(hand_landmarks, handedness)

    
                    # For left hand, flip the perpendicular direction
                dx = -dx
                
                # Calculate angle for hilt drawing
                angle = math.atan2(dy, dx) + math.pi

                # Hilt position (slightly offset from wrist)
                hilt_offset = 10
                hilt_x = int(wrist_x + hilt_offset * dx)
                hilt_y = int(wrist_y + hilt_offset * dy)
                
                # Blade extends from hilt
                blade_length = 400
                blade_end_x = int(hilt_x + blade_length * math.cos(angle))
                blade_end_y = int(hilt_y + blade_length * math.sin(angle))
                
                # Draw lightsaber hilt
                draw_lightsaber_hilt(screen, (hilt_x, hilt_y), angle, handedness)
                
                # Draw glowing lightsaber blade
                colors = SABER_COLORS[current_color]
                draw_glowing_line(screen, colors, (hilt_x, hilt_y), (blade_end_x, blade_end_y))
                
                # Add some sparkle effects

                for _ in range(3):
                    spark_t = random.random()
                    spark_x = int(hilt_x + (blade_end_x - hilt_x) * spark_t + random.randint(-5, 5))
                    spark_y = int(hilt_y + (blade_end_y - hilt_y) * spark_t + random.randint(-5, 5))
                    pygame.draw.circle(screen, colors[2], (spark_x, spark_y), 2)
                
                # Mark saber as active
                saber_active[hand_id] = True
                
                # Play hum sound occasionally
                if frame_count % 30 == 0:  # Every 30 frames (~1 second at 30fps)
                    hum_sound.play()
            else:
                # Saber is deactivated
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
    clock.tick(30)  # 30 FPS
    frame_count += 1

# Cleanup
cap.release()
pygame.quit()