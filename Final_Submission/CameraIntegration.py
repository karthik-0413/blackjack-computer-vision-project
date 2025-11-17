"""
CameraIntegration.py - Real-time Card Detection System
ECE 2390 Image Processing Final Project
Author: Student
Date: Fall 2024

Handles the camera feed and detects cards in real-time.
Uses split-screen approach: dealer cards on left, player cards on right.
Press 'C' to confirm detected cards, 'Q' to cancel.
"""

import cv2
import os
import time
import Cards

# Camera settings - adjust if your camera is different
CAMERA_ID = 0          # 0 for built-in webcam, 1 for external
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
TRAINING_IMAGES_PATH = os.path.join(os.path.dirname(__file__), "Card_Imgs")

# Global variables to keep camera open between detections
_active_camera = None
_loaded_rank_templates = None
_loaded_suit_templates = None


def start_camera_system():
    """
    Initialize the camera and load training images
    Only runs once, then camera stays open for speed
    """
    global _active_camera, _loaded_rank_templates, _loaded_suit_templates
    
    # Don't initialize if already done
    if _active_camera is not None:
        return
    
    # Load the training templates first
    _loaded_rank_templates = Cards.setup_rank_references(TRAINING_IMAGES_PATH + os.sep)
    _loaded_suit_templates = Cards.setup_suit_references(TRAINING_IMAGES_PATH + os.sep)
    
    # Open camera
    _active_camera = cv2.VideoCapture(CAMERA_ID)
    _active_camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    _active_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    
    # Try backup camera if first one doesn't work
    if not _active_camera.isOpened():
        print(f"[ERROR] Camera {CAMERA_ID} not available, trying camera 1...")
        _active_camera = cv2.VideoCapture(1)
        if not _active_camera.isOpened():
            raise Exception("No camera found! Make sure your webcam is connected.")
    
    print("[SUCCESS] Camera system initialized")


def stop_camera_system():
    """Clean up and release camera when done"""
    global _active_camera
    if _active_camera is not None:
        _active_camera.release()
        _active_camera = None
    cv2.destroyAllWindows()


def detect_multiple_cards(how_many=1, which_zone="player"):
    """
    Main detection function - finds cards in split-screen view
    
    Args:
        how_many: Number of cards to detect (1 or 2)
        which_zone: "player" (right side) or "dealer" (left side)
    
    Returns:
        List of (rank, suit, value) tuples, or None if cancelled
    """
    global _active_camera, _loaded_rank_templates, _loaded_suit_templates
    
    # Make sure camera is ready
    start_camera_system()
    
    zone_label = "DEALER" if which_zone == "dealer" else "PLAYER"
    print(f"[INFO] Looking for {how_many} card(s) in {zone_label} zone...")
    
    # Variables for FPS calculation
    frame_count = 0
    start_time = time.time()
    current_fps = 0.0
    
    # Store the best detection we've seen
    confirmed_cards = []
    
    try:
        while True:
            # Read frame from camera
            success, frame = _active_camera.read()
            if not success:
                print("[WARNING] Couldn't read frame, retrying...")
                time.sleep(0.1)
                continue
            
            # Make a copy to draw on
            display_frame = frame.copy()
            frame_height, frame_width = frame.shape[:2]
            
            # Draw the divider line down the middle
            light_green = (144, 238, 144)
            middle_x = frame_width // 2
            cv2.line(display_frame, (middle_x, 0), (middle_x, frame_height), light_green, 3)
            
            # Add zone labels at top
            cv2.putText(display_frame, "DEALER", (middle_x // 2 - 80, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.5, light_green, 3)
            cv2.putText(display_frame, "PLAYER", (middle_x + middle_x // 2 - 80, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.5, light_green, 3)
            
            # Crop to just the zone we care about
            if which_zone == "dealer":
                zone_frame = frame[:, 0:middle_x]  # Left half
                x_offset = 0
            else:  # player
                zone_frame = frame[:, middle_x:frame_width]  # Right half
                x_offset = middle_x
            
            # Process the zone to find cards
            binary_image = Cards.convert_to_binary(zone_frame)
            card_contours, is_card = Cards.locate_cards_in_image(binary_image)
            
            cards_found = []
            
            # Look through contours for valid cards
            for i, contour in enumerate(card_contours):
                if is_card[i] != 1:
                    continue  # Not a card
                if len(cards_found) >= how_many:
                    break  # Already found enough
                
                # Extract card information
                card_data = Cards.extract_card_info(contour, zone_frame)
                
                # Try to identify it
                rank, suit, r_score, s_score = Cards.identify_card(
                    card_data, _loaded_rank_templates, _loaded_suit_templates
                )
                
                card_data.identified_rank = rank
                card_data.identified_suit = suit
                card_data.rank_score = r_score
                card_data.suit_score = s_score
                
                # Draw on display (need to adjust x coordinate)
                adjusted_contour = contour.copy()
                adjusted_contour[:, :, 0] += x_offset
                
                center_x = card_data.center_x + x_offset
                center_y = card_data.center_y
                
                # Draw circle at center
                # cv2.circle(display_frame, (center_x, center_y), 5, (255, 0, 0), -1)
                # Draw card outline
                # cv2.drawContours(display_frame, [adjusted_contour], -1, (0, 255, 0), 3)
                
                # Draw card name
                cv2.putText(display_frame, f"{rank} of", (center_x - 60, center_y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 0), 3)
                cv2.putText(display_frame, f"{rank} of", (center_x - 60, center_y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 0), 2)
                cv2.putText(display_frame, suit, (center_x - 60, center_y + 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 0), 3)
                cv2.putText(display_frame, suit, (center_x - 60, center_y + 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 0), 2)
                
                # Store if valid
                if rank != "Unknown" and suit != "Unknown":
                    cards_found.append((rank, suit))
            
            # Update confirmed cards if we found the right amount
            if len(cards_found) == how_many:
                confirmed_cards = cards_found
            
            # Calculate FPS every 10 frames
            frame_count += 1
            if frame_count % 10 == 0:
                elapsed = time.time() - start_time
                current_fps = frame_count / elapsed if elapsed > 0 else 0.0
            
            # Draw UI elements at bottom
            ui_y = frame_height - 120
            # cv2.putText(display_frame, f"FPS: {current_fps:.1f}", (12, ui_y),
            #            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            
            ui_y += 30
            status = f"Show {how_many} card(s) in {zone_label} zone"
            cv2.putText(display_frame, status, (12, ui_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            ui_y += 30
            if len(cards_found) == how_many:
                cv2.putText(display_frame, f"Detected {how_many}! Press 'C' to CONFIRM", (12, ui_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            else:
                cv2.putText(display_frame, f"Waiting ({len(cards_found)}/{how_many} cards)...", (12, ui_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
            
            ui_y += 30
            cv2.putText(display_frame, "Press 'Q' to quit", (12, ui_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
            
            # Show the frame
            cv2.imshow("Card Detector - Split Screen", display_frame)
            
            # Check for keypresses
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('c') or key == ord('C'):
                # User wants to confirm
                if len(confirmed_cards) == how_many:
                    # Convert to full card data with blackjack values
                    result = []
                    for rank, suit in confirmed_cards:
                        value = calculate_blackjack_value(rank)
                        result.append((rank, suit, value))
                        print(f"[CONFIRMED] {rank} of {suit} (value: {value})")
                    return result
                else:
                    print(f"[WARNING] Need {how_many} cards, only have {len(confirmed_cards)}")
            
            elif key == ord('q') or key == ord('Q'):
                print("[INFO] User cancelled detection")
                return None
    
    except Exception as error:
        print(f"[ERROR] Something went wrong: {error}")
        return None


def get_single_card(which_zone="player"):
    """
    Simplified function to get just one card
    
    Args:
        which_zone: "player" or "dealer"
    
    Returns:
        Single (rank, suit, value) tuple or None
    """
    result = detect_multiple_cards(how_many=1, which_zone=which_zone)
    if result:
        return result[0]  # Return just the first card
    return None


def calculate_blackjack_value(rank):
    """
    Convert card rank to blackjack value
    Face cards = 10, Ace = 11, numbers = face value
    """
    if rank in ["Jack", "Queen", "King"]:
        return 10
    elif rank == "Ace":
        return 11
    elif rank == "Ten":
        return 10
    else:
        # Number cards
        value_map = {
            "Two": 2, "Three": 3, "Four": 4, "Five": 5,
            "Six": 6, "Seven": 7, "Eight": 8, "Nine": 9
        }
        return value_map.get(rank, 0)

# # Test the system if run directly
if __name__ == "__main__":
    print("Testing card detection system...")
    print("="*50)
    try:
        result = get_single_card()
        if result:
            rank, suit, value = result
            print(f"\n✓ Success! Detected: {rank} of {suit} (value: {value})")
        else:
            print("\n✗ No card detected or cancelled")
    finally:
        stop_camera_system()
        print("Camera closed")