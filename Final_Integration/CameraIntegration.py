import cv2
import os
import time
import Cards

# ---------- Config ----------
CAM_INDEX = 0          # camera index (change to 1 if default doesn't work)
IM_WIDTH = 1920        # desired width
IM_HEIGHT = 1080       # desired height
CARD_IMGS_DIR = os.path.join(os.path.dirname(__file__), "Card_Imgs")
# ----------------------------

# Global camera and training data (persistent across calls)
_camera = None
_train_ranks = None
_train_suits = None

def initialize_camera():
    """Initialize camera and load training images once"""
    global _camera, _train_ranks, _train_suits
    
    if _camera is not None:
        return  # Already initialized
    
    # Load templates
    _train_ranks = Cards.load_ranks(CARD_IMGS_DIR + os.sep)
    _train_suits = Cards.load_suits(CARD_IMGS_DIR + os.sep)

    # Open camera
    _camera = cv2.VideoCapture(CAM_INDEX)
    _camera.set(cv2.CAP_PROP_FRAME_WIDTH, IM_WIDTH)
    _camera.set(cv2.CAP_PROP_FRAME_HEIGHT, IM_HEIGHT)
    
    if not _camera.isOpened():
        print(f"[ERROR] Could not open camera index {CAM_INDEX}.")
        print("[INFO] Trying alternate camera index 1...")
        _camera = cv2.VideoCapture(1)
        if not _camera.isOpened():
            raise SystemExit(f"[ERROR] Could not open any camera.")
    
    print("[INFO] Camera initialized successfully")

def close_camera():
    """Close the camera and clean up"""
    global _camera
    if _camera is not None:
        _camera.release()
        _camera = None
    cv2.destroyAllWindows()

def detect_cards_in_zones(num_cards=1, zone="player"):
    """
    Detect one or more cards in a specific zone of the camera feed.
    
    Args:
        num_cards: Number of cards to detect (1 or 2)
        zone: "player" (right half) or "dealer" (left half)
    
    Returns:
        list of tuples: [(rank, suit, value), ...] or None if cancelled
    """
    global _camera, _train_ranks, _train_suits
    
    # Initialize camera if needed
    initialize_camera()
    
    zone_name = "DEALER" if zone == "dealer" else "PLAYER"
    card_text = "card" if num_cards == 1 else f"{num_cards} cards"
    print(f"[INFO] Show {card_text} in {zone_name} zone. Press 'c' to confirm, or 'q' to quit.")
    
    t0, fcount = time.time(), 0
    fps = 0.0
    last_good_detection = []

    try:
        while True:
            ok, frame = _camera.read()
            if not ok:
                print("[WARN] Failed to read frame")
                time.sleep(0.1)
                continue

            display = frame.copy()
            h, w = frame.shape[:2]
            
            # Draw vertical zone divider line
            mid_x = w // 2
            cv2.line(display, (mid_x, 0), (mid_x, h), (0, 255, 255), 3)
            
            # Add zone labels
            cv2.putText(display, "DEALER", (mid_x // 2 - 80, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3, cv2.LINE_AA)
            cv2.putText(display, "PLAYER", (mid_x + mid_x // 2 - 80, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3, cv2.LINE_AA)
            
            # Create zone mask based on which zone we're detecting
            if zone == "dealer":
                # Left half only
                zone_frame = frame[:, 0:mid_x]
                zone_x_offset = 0
            else:  # player
                # Right half only
                zone_frame = frame[:, mid_x:w]
                zone_x_offset = mid_x
            
            # Detect cards in the selected zone
            thresh = Cards.preprocess_image(zone_frame)
            cnts_sort, cnt_is_card = Cards.find_cards(thresh)

            detected_cards = []
            
            # Process detected cards in this zone
            for i, cnt in enumerate(cnts_sort):
                if cnt_is_card[i] != 1:
                    continue
                if len(detected_cards) >= num_cards:
                    break  # Only process the number of cards we need

                qCard = Cards.preprocess_card(cnt, zone_frame)
                rank, suit, rdiff, sdiff = Cards.match_card(qCard, _train_ranks, _train_suits)
                
                qCard.best_rank_match = rank
                qCard.best_suit_match = suit
                qCard.rank_diff = rdiff
                qCard.suit_diff = sdiff

                # Adjust contour coordinates for display (add zone offset)
                adjusted_cnt = cnt.copy()
                adjusted_cnt[:, :, 0] += zone_x_offset
                
                # Draw results on display
                # Adjust center point for zone offset
                center_x = qCard.center[0] + zone_x_offset
                center_y = qCard.center[1]
                
                cv2.circle(display, (center_x, center_y), 5, (255, 0, 0), -1)
                cv2.drawContours(display, [adjusted_cnt], -1, (0, 255, 0), 3)
                
                # Draw card name
                cv2.putText(display, f"{rank} of", (center_x - 60, center_y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(display, f"{rank} of", (center_x - 60, center_y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 200, 200), 2, cv2.LINE_AA)
                cv2.putText(display, suit, (center_x - 60, center_y + 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(display, suit, (center_x - 60, center_y + 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 200, 200), 2, cv2.LINE_AA)

                # Store the detected card
                if rank != "Unknown" and suit != "Unknown":
                    detected_cards.append((rank, suit))

            # Update last good detection if we have the right number of cards
            if len(detected_cards) == num_cards:
                last_good_detection = detected_cards

            # Update FPS counter
            fcount += 1
            if fcount % 10 == 0:
                dt = time.time() - t0
                fps = fcount / dt if dt > 0 else 0.0

            # Display instructions and FPS
            cv2.putText(display, f"FPS: {fps:.1f}", (12, h - 120),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2, cv2.LINE_AA)
            
            status_text = f"Show {card_text} in {zone_name} zone"
            cv2.putText(display, status_text, (12, h - 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
            
            if len(detected_cards) == num_cards:
                cv2.putText(display, f"Detected {num_cards}! Press 'C' to CONFIRM", (12, h - 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
            else:
                cv2.putText(display, f"Waiting ({len(detected_cards)}/{num_cards} cards)...", (12, h - 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2, cv2.LINE_AA)
            
            cv2.putText(display, "Press 'Q' to quit", (12, h - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2, cv2.LINE_AA)

            # Show the frame
            cv2.imshow("Card Detector - Split Screen", display)

            # Check for key presses
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('c') or key == ord('C'):
                if len(last_good_detection) == num_cards:
                    # Convert to full card data with values
                    result = []
                    for rank, suit in last_good_detection:
                        value = card_value(rank)
                        result.append((rank, suit, value))
                        print(f"[INFO] Confirmed: {rank} of {suit} (value: {value})")
                    return result
                else:
                    print(f"[WARN] Need {num_cards} cards detected. Currently have {len(last_good_detection)}.")
            
            elif key == ord('q') or key == ord('Q'):
                print("[INFO] Detection cancelled by user.")
                return None

    except Exception as e:
        print(f"[ERROR] Exception in detect_cards_in_zones: {e}")
        return None

def detect_single_card(zone="player"):
    """
    Detect a single card using persistent camera in specified zone.
    
    Args:
        zone: "player" (bottom half) or "dealer" (top half)
    
    Returns:
        tuple: (rank, suit, value) or None if cancelled
    """
    result = detect_cards_in_zones(num_cards=1, zone=zone)
    if result:
        return result[0]  # Return first (and only) card
    return None


def card_value(rank):
    """
    Convert card rank to blackjack value.
    
    Args:
        rank: The rank string (e.g., "Ace", "Two", "King")
    
    Returns:
        int: The blackjack value of the card
    """
    if rank in ["Jack", "Queen", "King"]:
        return 10
    elif rank == "Ace":
        return 11
    elif rank == "Ten":
        return 10
    else:
        rank_map = {
            "Two": 2, "Three": 3, "Four": 4, "Five": 5,
            "Six": 6, "Seven": 7, "Eight": 8, "Nine": 9
        }
        return rank_map.get(rank, 0)


def obtain_card_value(zone="player"):
    """
    Wrapper function that detects a single card and returns it in the format
    expected by the blackjack game: (rank, suit, value)
    
    Args:
        zone: "player" (bottom half) or "dealer" (top half)
    
    Returns:
        tuple: (rank, suit, value) or None if cancelled
    """
    return detect_single_card(zone=zone)

def obtain_multiple_cards(num_cards=2, zone="player"):
    """
    Detect multiple cards at once in the specified zone.
    
    Args:
        num_cards: Number of cards to detect (typically 2 for initial deal)
        zone: "player" (bottom half) or "dealer" (top half)
    
    Returns:
        list of tuples: [(rank, suit, value), ...] or None if cancelled
    """
    return detect_cards_in_zones(num_cards=num_cards, zone=zone)


if __name__ == "__main__":
    print("Testing card detection...")
    try:
        result = detect_single_card()
        if result:
            rank, suit, value = result
            print(f"\nFinal result: {rank} of {suit} with value {value}")
        else:
            print("\nNo card detected.")
    finally:
        close_camera()