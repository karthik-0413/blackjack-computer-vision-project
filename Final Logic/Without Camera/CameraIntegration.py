import cv2
import os
import time
import Cards

# ---------- Config ----------
CAM_INDEX = 0          # camera index
IM_WIDTH = 1920        # desired width
IM_HEIGHT = 1080
CARD_IMGS_DIR = os.path.join(os.path.dirname(__file__), "Card_Imgs")
# ----------------------------

# Global Variable for Current Card Detected
current_card = None

def detect_single_card():
    """
    Continuous card detection.
    Press 'c' to confirm the first detected card and return (rank, suit).
    Press 'q' to quit without returning anything.
    """
    # Load templates
    train_ranks = Cards.load_ranks(CARD_IMGS_DIR + os.sep)
    train_suits = Cards.load_suits(CARD_IMGS_DIR + os.sep)

    # Open camera
    cap = cv2.VideoCapture(CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, IM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, IM_HEIGHT)
    if not cap.isOpened():
        raise SystemExit(f"[ERROR] Could not open camera index {CAM_INDEX}.")

    print("[INFO] Press 'c' to confirm a card, or 'q' to quit.")
    
    t0, fcount = time.time(), 0
    fps = 0.0          # Initialize FPS
    detected_card = None

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[WARN] Failed to read frame")
                continue

            display = frame.copy()
            thresh = Cards.preprocess_image(frame)
            cnts_sort, cnt_is_card = Cards.find_cards(thresh)

            # Process detected cards
            for i, cnt in enumerate(cnts_sort):
                if cnt_is_card[i] != 1:
                    continue

                qCard = Cards.preprocess_card(cnt, frame)

                rank, suit, rdiff, sdiff = Cards.match_card(qCard, train_ranks, train_suits)
                qCard.best_rank_match = rank
                qCard.best_suit_match = suit
                qCard.rank_diff = rdiff
                qCard.suit_diff = sdiff

                # Draw results
                display = Cards.draw_results(display, qCard)
                cv2.drawContours(display, [cnt], -1, (0, 255, 0), 2)

                # Store first detected card
                if detected_card is None:
                    detected_card = (rank, suit)

                # Check for 'c' to confirm
                key = cv2.waitKey(1) & 0xFF
                if key == ord('c') and detected_card is not None:
                    print(f"[INFO] Confirmed card: {qCard.best_rank_match} of {qCard.best_suit_match}")
                    current_card[0] = rank
                    current_card[1] = suit


            fcount += 1
            if fcount % 10 == 0:
                dt = time.time() - t0
                fps = fcount / dt if dt > 0 else 0

            cv2.putText(display, f"FPS: {fps:.1f}", (12, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2, cv2.LINE_AA)

            # Show the frame
            cv2.imshow("Card Detector (Confirm Card)", display)

    finally:
        cap.release()
        cv2.destroyAllWindows()
        
def obtain_card_value():
    if current_card is not None:
        return current_card

if __name__ == "__main__":
    rank, suit = detect_single_card()
    if rank:
        print(f"Detected card: {rank} of {suit}")
