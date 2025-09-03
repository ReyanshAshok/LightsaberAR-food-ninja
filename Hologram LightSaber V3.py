import cv2
import numpy as np
import time
import random
import math
from datetime import datetime
import mediapipe as mp

class R2D2HologramLightsaber:
    def __init__(self):
        self.cap = None
        self.frame_count = 0
        self.glitch_frame = 0
        self.noise_offset = 0
        self.scanline_offset = 0
        
        # Initialize MediaPipe hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Hologram colors (BGR format for OpenCV)
        self.hologram_blue = (255, 255, 0)  # Cyan/Blue
        self.hologram_dark = (60, 20, 0)    # Dark blue
        self.error_red = (0, 0, 255)        # Red
        
        # Lightsaber colors (BGR format for OpenCV)
        self.saber_colors = {
            'blue': [(255, 100, 0), (255, 200, 100), (255, 230, 200)],
            'green': [(0, 255, 0), (100, 255, 100), (200, 255, 200)],
            'red': [(0, 0, 255), (100, 100, 255), (200, 200, 255)],
            'purple': [(255, 0, 255), (255, 100, 255), (255, 200, 255)]
        }
        
        self.current_color = 'blue'
        self.color_index = 0
        self.saber_active = {}
        
        # Window settings
        self.window_name = "R2-D2 Holographic Lightsaber Training"
        self.window_width = 800
        self.window_height = 600
        
    def initialize_camera(self):
        """Initialize the camera capture"""
        try:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                print("Error: Could not access camera")
                return False
                
            # Set camera properties for better quality
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            return True
        except Exception as e:
            print(f"Camera initialization error: {e}")
            return False
    
    def apply_hologram_filter(self, frame):
            """Apply the main hologram color filter effect"""
            # Convert to HSV for better color manipulation
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # Shift hue towards blue/cyan
            hsv[:,:,0] = np.clip(hsv[:,:,0] + 90, 0, 179)  # Hue shift
            hsv[:,:,1] = np.clip(hsv[:,:,1] * 1.5, 0, 255)  # Increase saturation
            hsv[:,:,2] = np.clip(hsv[:,:,2] * 0.8, 0, 255)  # Reduce brightness slightly
            
            # Convert back to BGR
            hologram_frame = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            
            # Add blue tint overlay
            blue_overlay = np.full_like(frame, self.hologram_dark, dtype=np.uint8)
            hologram_frame = cv2.addWeighted(hologram_frame, 0.7, blue_overlay, 0.3, 0)
            
            return hologram_frame
    
    def is_fist_closed(self, hand_landmarks):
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
        
        # Thumb (landmarks 4 and 3) - different check for left/right hand
        thumb_closed = False
        if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
            thumb_closed = True
        elif hand_landmarks.landmark[4].x > hand_landmarks.landmark[3].x:
            thumb_closed = True
            
        if thumb_closed:
            fingers_down += 1
        
        return fingers_down >= 3  # At least 3 fingers in fist position
    
    def calculate_blade_direction_from_knuckles(self, hand_landmarks, handedness):
        """Calculate blade direction based on knuckle alignment"""
        # Get knuckle positions (MCP joints)
        index_mcp = hand_landmarks.landmark[5]    # Index finger MCP
        pinky_mcp = hand_landmarks.landmark[17]   # Pinky MCP
        
        # Create a line through the knuckles
        dx = pinky_mcp.x - index_mcp.x
        dy = pinky_mcp.y - index_mcp.y
        
        # The blade should be perpendicular to the knuckle line
        # Rotate 90 degrees: (dx, dy) -> (-dy, dx)
        blade_dx = -dy
        blade_dy = dx
        
        # Normalize the direction vector
        length = math.sqrt(blade_dx*blade_dx + blade_dy*blade_dy)
        if length > 0:
            blade_dx /= length
            blade_dy /= length
        
        return blade_dx, blade_dy
    
    def draw_glowing_line(self, frame, color_set, start_pos, end_pos, base_width=8):
        """Draw a glowing lightsaber blade with multiple layers"""
        # Draw outer glow (largest, most transparent)
        for i, color in enumerate(reversed(color_set)):
            width = base_width + (len(color_set) - i - 1) * 6
            cv2.line(frame, start_pos, end_pos, color, width)
    
    def draw_lightsaber_hilt(self, frame, pos, angle, handedness):
        """Draw a simple lightsaber hilt"""
        hilt_length = 60
        hilt_width = 15
        
        # Calculate hilt end position
        end_x = int(pos[0] - hilt_length * math.cos(angle))
        end_y = int(pos[1] - hilt_length * math.sin(angle))
        
        # Draw hilt body
        cv2.line(frame, pos, (end_x, end_y), (80, 80, 80), hilt_width)
        cv2.line(frame, pos, (end_x, end_y), (120, 120, 120), hilt_width - 4)
        
        # Draw activation button
        button_x = int(pos[0] - (hilt_length * 0.3) * math.cos(angle))
        button_y = int(pos[1] - (hilt_length * 0.3) * math.sin(angle))
        cv2.circle(frame, (button_x, button_y), 3, (0, 0, 255), -1)
    
    def add_lightsaber_effects(self, frame, results):
        window_size = (800, 600)
        """Process hand detection and draw lightsabers"""
        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, hand_handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                handedness = hand_handedness.classification[0].label
                hand_id = f"{handedness}_{hand_handedness.classification[0].index}"
                
                # Check if hand is in fist position (gripping lightsaber)
                is_gripping = self.is_fist_closed(hand_landmarks)
                
                if is_gripping:
                    x_wrist = 800-hand_landmarks.landmark[0].x * window_size[0]
                    y_wrist = hand_landmarks.landmark[0].y * window_size[1]
                    x_index = 800-hand_landmarks.landmark[5].x * window_size[0]
                    y_index = hand_landmarks.landmark[5].y * window_size[1]
                    x_pinky = 800-hand_landmarks.landmark[17].x * window_size[0]
                    y_pinky = hand_landmarks.landmark[17].y * window_size[1]

                   
                    
                    # Calculate hilt position (center of hand)
                    hilt_x = int((x_wrist + x_index + x_pinky) / 3)
                    hilt_y = int((y_wrist + y_index + y_pinky) / 3)
                    
                    # Get blade direction
                    dx, dy = self.calculate_blade_direction_from_knuckles(hand_landmarks, handedness)
                    
                    # Adjust direction for handedness
                    if handedness == "Left":
                        dx = -dx
                    
                    # Calculate angle for hilt drawing
                    angle = math.atan2(dy, dx) + math.pi
                    
                    # Blade extends from hilt
                    blade_length = 300
                    blade_end_x = int(hilt_x + blade_length * math.cos(angle))
                    blade_end_y = int(hilt_y + blade_length * math.sin(angle))
                    
                    # Apply hologram effect to lightsaber colors
                    hologram_saber_colors = []
                    for color in self.saber_colors[self.current_color]:
                        # Shift colors towards blue/cyan for hologram effect
                        b, g, r = color
                        # Increase blue component, reduce others slightly
                        holo_b = min(255, int(b * 1.2))
                        holo_g = min(255, int(g * 0.9))
                        holo_r = min(255, int(r * 0.7))
                        hologram_saber_colors.append((holo_b, holo_g, holo_r))
                    
                    # Draw lightsaber hilt
                    self.draw_lightsaber_hilt(frame, (hilt_x, hilt_y), angle, handedness)
                    
                    # Draw glowing lightsaber blade
                    self.draw_glowing_line(frame, hologram_saber_colors, 
                                         (hilt_x, hilt_y), (blade_end_x, blade_end_y))
                    
                    # Add sparkle effects along the blade
                    for _ in range(5):
                        spark_t = random.random()
                        spark_x = int(hilt_x + (blade_end_x - hilt_x) * spark_t + random.randint(-3, 3))
                        spark_y = int(hilt_y + (blade_end_y - hilt_y) * spark_t + random.randint(-3, 3))
                        cv2.circle(frame, (spark_x, spark_y), 2, hologram_saber_colors[2], -1)
                    
                    # Mark saber as active
                    self.saber_active[hand_id] = True
                else:
                    # Saber is deactivated
                    if hand_id in self.saber_active:
                        self.saber_active[hand_id] = False
        
        return frame
    
    def add_scanlines(self, frame):
        """Add horizontal scanline effect"""
        height, width = frame.shape[:2]
        
        # Create moving scanlines
        for y in range(0, height, 3):
            line_y = (y + self.scanline_offset) % height
            if line_y < height - 1:
                cv2.line(frame, (0, line_y), (width, line_y), self.hologram_blue, 1)
        
        self.scanline_offset = (self.scanline_offset + 1) % 3
        return frame
    
    def add_noise(self, frame):
        """Add digital noise effect"""
        height, width = frame.shape[:2]
        
        # Create random noise
        noise = np.random.randint(0, 30, (height, width, 3), dtype=np.uint8)
        
        # Apply noise with low intensity
        noisy_frame = cv2.addWeighted(frame, 0.6, noise, 0.5, 0)
        
        return noisy_frame
    
    def add_glitch_effect(self, frame):
        """Add occasional glitch effect"""
        if self.frame_count % 90 == 0:  # Glitch every 3 seconds at 30fps
            self.glitch_frame = 5  # Glitch for 5 frames
        
        if self.glitch_frame > 0:
            height, width = frame.shape[:2]
            
            # Create horizontal displacement
            glitch_intensity = random.randint(5, 15)
            
            # Randomly displace some horizontal strips
            for i in range(3):
                y_start = random.randint(0, height - 50)
                y_end = min(y_start + random.randint(10, 30), height)
                displacement = random.randint(-glitch_intensity, glitch_intensity)
                
                if displacement > 0 and displacement < width:
                    frame[y_start:y_end, displacement:] = frame[y_start:y_end, :-displacement]
                    frame[y_start:y_end, :displacement] = self.hologram_blue
                elif displacement < 0 and abs(displacement) < width:
                    frame[y_start:y_end, :displacement] = frame[y_start:y_end, -displacement:]
                    frame[y_start:y_end, displacement:] = self.hologram_blue
            
            self.glitch_frame -= 1
        
        return frame
    
    def add_border_and_ui(self, frame):
        """Add holographic UI border and text overlays"""
        height, width = frame.shape[:2]
        
        # Add border
        cv2.rectangle(frame, (10, 10), (width-10, height-10), self.hologram_blue, 2)
        
        # Add corner details
        corner_size = 20
        corners = [(15, 15), (width-35, 15), (15, height-35), (width-35, height-35)]
        for corner in corners:
            cv2.line(frame, corner, (corner[0]+corner_size, corner[1]), self.hologram_blue, 2)
            cv2.line(frame, corner, (corner[0], corner[1]+corner_size), self.hologram_blue, 2)
        
        # Add header text
        current_time = datetime.now().strftime("%H:%M:%S")
        header_text = f"R2-D2 JEDI TRAINING HOLOGRAM v3.0 - {current_time}"
        cv2.putText(frame, header_text, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.hologram_blue, 1)
        
        # Add status text
        active_sabers = sum(1 for active in self.saber_active.values() if active)
        status_text = f"STATUS: {active_sabers} LIGHTSABER(S) ACTIVE"
        cv2.putText(frame, status_text, (20, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.hologram_blue, 1)
        
        # Add instructions
        instructions = [
            "MAKE FIST TO ACTIVATE LIGHTSABER",
            f"PRESS 'C' TO CHANGE COLOR: {self.current_color.upper()}",
            "PRESS 'Q' TO EXIT TRAINING",
            "MAY THE FORCE BE WITH YOU"
        ]
        
        for i, instruction in enumerate(instructions):
            y_pos = 80 + (i * 20)
            cv2.putText(frame, instruction, (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.35, self.hologram_blue, 1)
        
        # Add bottom status bar
        cv2.rectangle(frame, (15, height-40), (width-15, height-15), self.hologram_dark, -1)
        cv2.rectangle(frame, (15, height-40), (width-15, height-15), self.hologram_blue, 1)
        
        # Add technical readouts
        tech_text = f"FRAME: {self.frame_count:06d} | FORCE SENSITIVITY: HIGH | MIDI-CHLORIANS: 20000+"
        cv2.putText(frame, tech_text, (25, height-25), cv2.FONT_HERSHEY_SIMPLEX, 0.3, self.hologram_blue, 1)
        
        return frame
    
    def add_flicker_effect(self, frame):
        """Add subtle flicker effect"""
        # Random brightness variation
        flicker_intensity = random.uniform(0.85, 1.0)
        flickered = cv2.convertScaleAbs(frame, alpha=flicker_intensity, beta=0)
        return flickered
    
    def process_frame(self, frame):
        """Apply all hologram effects to a frame"""
        # Resize frame to fit window
        frame = cv2.resize(frame, (self.window_width-40, self.window_height-40))
        
        # Flip frame for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process hand detection
        results = self.hands.process(rgb_frame)
        
        # Apply hologram effects in sequence
        frame = self.apply_hologram_filter(frame)
        frame = self.add_lightsaber_effects(frame, results)
        frame = self.add_scanlines(frame)
        frame = self.add_noise(frame)
        frame = self.add_glitch_effect(frame)
        frame = self.add_flicker_effect(frame)
        frame = self.add_border_and_ui(frame)
        
        return frame
    
    def show_error_screen(self):
        """Display error screen when camera is not available"""
        error_frame = np.zeros((self.window_height, self.window_width, 3), dtype=np.uint8)
        error_frame[:] = (20, 20, 20)  # Dark background
        
        # Add border
        cv2.rectangle(error_frame, (10, 10), (self.window_width-10, self.window_height-10), self.error_red, 2)
        
        # Error messages
        messages = [
            "JEDI TRAINING HOLOGRAM FAILED",
            "CAMERA ACCESS REQUIRED",
            "CHECK YOUR EQUIPMENT, YOUNG PADAWAN",
            "",
            "Press 'q' to quit"
        ]
        
        start_y = self.window_height // 2 - 60
        for i, message in enumerate(messages):
            y_pos = start_y + (i * 30)
            text_size = cv2.getTextSize(message, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            x_pos = (self.window_width - text_size[0]) // 2
            
            color = self.error_red if i < 3 else self.hologram_blue
            cv2.putText(error_frame, message, (x_pos, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        
        return error_frame
    
    def run(self):
        """Main execution loop"""
        print("Initializing R2-D2 Jedi Training Hologram...")
        print("===========================================")
        print("Welcome to your Lightsaber training, young Padawan!")
        
        # Create window
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, self.window_width, self.window_height)
        
        # Try to initialize camera
        if not self.initialize_camera():
            print("Failed to initialize camera. Showing error screen.")
            while True:
                error_frame = self.show_error_screen()
                cv2.imshow(self.window_name, error_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # 'q' or ESC
                    break
        else:
            print("Holographic training system online!")
            print("Controls:")
            print("  Make a FIST to activate your lightsaber")
            print("  'c' - Change lightsaber color")
            print("  's' - Save holographic screenshot")
            print("  'q' or ESC - Exit training")
            print("\nMay the Force be with you!")
            
            # Main processing loop
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to read frame from camera")
                    break
                
                # Process the frame with hologram and lightsaber effects
                hologram_frame = self.process_frame(frame)
                
                # Display the frame
                cv2.imshow(self.window_name, hologram_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # 'q' or ESC
                    break
                elif key == ord('c'):  # Change lightsaber color
                    colors = list(self.saber_colors.keys())
                    self.color_index = (self.color_index + 1) % len(colors)
                    self.current_color = colors[self.color_index]
                    print(f"Lightsaber color changed to: {self.current_color.upper()}")
                elif key == ord('s'):  # Save screenshot
                    filename = f"jedi_training_{int(time.time())}.png"
                    cv2.imwrite(filename, hologram_frame)
                    print(f"Holographic memory saved as {filename}")
                
                self.frame_count += 1
        
        # Cleanup
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        if self.cap:
            self.cap.release()
        if hasattr(self, 'hands'):
            self.hands.close()
        cv2.destroyAllWindows()
        print("Training session complete. The Force will be with you, always.")

def main():
    """Main function to run the holographic lightsaber training"""
    try:
        hologram = R2D2HologramLightsaber()
        hologram.run()
    except KeyboardInterrupt:
        print("\nTraining interrupted by user. Until next time, young Jedi.")
    except Exception as e:
        print(f"A disturbance in the Force occurred: {e}")

if __name__ == "__main__":
    # Check if required dependencies are available
    try:
        import cv2
        import numpy as np
        import mediapipe as mp
        print("R2-D2 Jedi Training Hologram System")
        print("===================================")
        main()
    except ImportError as e:
        print("Required dependencies not found!")
        print("Please install the required packages:")
        print("pip install opencv-python numpy mediapipe")
        print(f"Error: {e}")