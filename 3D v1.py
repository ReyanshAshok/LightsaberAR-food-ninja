import cv2
import numpy as np
import time
import random
from datetime import datetime

class R2D2HologramEffect:
    def __init__(self):
        self.cap = None
        self.frame_count = 0
        self.glitch_frame = 0
        self.noise_offset = 0
        self.scanline_offset = 0
        
        # Hologram colors (BGR format for OpenCV)
        self.hologram_blue = (255, 255, 0)  # Cyan/Blue
        self.hologram_dark = (60, 20, 0)    # Dark blue
        self.error_red = (0, 0, 255)        # Red
        
        # Window settings
        self.window_name = "R2-D2 Holographic Projector"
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
    
    def add_scanlines(self, frame):
        """Add horizontal scanline effect"""
        height, width = frame.shape[:2]
        scanlines = np.zeros_like(frame)
        
        # Create moving scanlines
        for y in range(0, height, 3):
            line_y = (y + self.scanline_offset) % height
            if line_y < height - 1:
                scanlines[line_y:line_y+1, :] = self.hologram_blue
        
        # Blend scanlines with frame
        result = cv2.addWeighted(frame, 0.85, scanlines, 0.15, 0)
        self.scanline_offset = (self.scanline_offset + 1) % 3
        
        return result
    
    def add_noise(self, frame):
        """Add digital noise effect"""
        height, width = frame.shape[:2]
        
        # Create random noise
        noise = np.random.randint(0, 50, (height, width, 3), dtype=np.uint8)
        
        # Apply noise with low intensity
        noisy_frame = cv2.addWeighted(frame, 0.9, noise, 0.1, 0)
        
        return noisy_frame
    
    def add_glitch_effect(self, frame):
        """Add occasional glitch effect"""
        if self.frame_count % 90 == 0:  # Glitch every 3 seconds at 30fps
            self.glitch_frame = 5  # Glitch for 5 frames
        
        if self.glitch_frame > 0:
            height, width = frame.shape[:2]
            
            # Create horizontal displacement
            glitch_intensity = random.randint(5, 20)
            
            # Randomly displace some horizontal strips
            for i in range(5):
                y_start = random.randint(0, height - 50)
                y_end = min(y_start + random.randint(10, 30), height)
                displacement = random.randint(-glitch_intensity, glitch_intensity)
                
                if displacement > 0:
                    frame[y_start:y_end, displacement:] = frame[y_start:y_end, :-displacement]
                    frame[y_start:y_end, :displacement] = self.hologram_blue
                elif displacement < 0:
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
        for corner in [(15, 15), (width-35, 15), (15, height-35), (width-35, height-35)]:
            cv2.line(frame, corner, (corner[0]+corner_size, corner[1]), self.hologram_blue, 2)
            cv2.line(frame, corner, (corner[0], corner[1]+corner_size), self.hologram_blue, 2)
        
        # Add header text
        current_time = datetime.now().strftime("%H:%M:%S")
        header_text = f"R2-D2 HOLOGRAPHIC PROJECTOR v2.1 - {current_time}"
        cv2.putText(frame, header_text, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.hologram_blue, 1)
        
        # Add status text
        status_text = "STATUS: ACTIVE PROJECTION"
        cv2.putText(frame, status_text, (20, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.hologram_blue, 1)
        
        # Add bottom status bar
        cv2.rectangle(frame, (15, height-40), (width-15, height-15), self.hologram_dark, -1)
        cv2.rectangle(frame, (15, height-40), (width-15, height-15), self.hologram_blue, 1)
        
        # Add technical readouts
        tech_text = f"FRAME: {self.frame_count:06d} | RES: {width}x{height} | FREQ: 30Hz"
        cv2.putText(frame, tech_text, (25, height-25), cv2.FONT_HERSHEY_SIMPLEX, 0.35, self.hologram_blue, 1)
        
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
        
        # Apply hologram effects in sequence
        frame = self.apply_hologram_filter(frame)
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
            "HOLOGRAM PROJECTION FAILED",
            "CAMERA ACCESS REQUIRED",
            "CHECK CAMERA CONNECTION",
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
        print("Initializing R2-D2 Holographic Projector...")
        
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
            print("Camera initialized successfully!")
            print("Controls:")
            print("  'q' or ESC - Quit")
            print("  's' - Save screenshot")
            
            # Main processing loop
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to read frame from camera")
                    break
                
                # Process the frame with hologram effects
                hologram_frame = self.process_frame(frame)
                
                # Display the frame
                cv2.imshow(self.window_name, hologram_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == 27:  # 'q' or ESC
                    break
                elif key == ord('s'):  # Save screenshot
                    filename = f"hologram_capture_{int(time.time())}.png"
                    cv2.imwrite(filename, hologram_frame)
                    print(f"Screenshot saved as {filename}")
                
                self.frame_count += 1
        
        # Cleanup
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        print("R2-D2 Holographic Projector shutdown complete.")

"""Main function to run the hologram effect"""
try:
    hologram = R2D2HologramEffect()
    hologram.run()
except KeyboardInterrupt:
    print("\nShutdown requested by user")
except Exception as e:
    print(f"An error occurred: {e}")