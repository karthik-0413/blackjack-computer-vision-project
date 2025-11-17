import cv2
import numpy as np
import os
import time
import Cards

# ---------- Config ----------
CAM_INDEX = 1          # your DroidCam index
IM_WIDTH  = 1920       # request; backend may clamp
IM_HEIGHT = 1080
CARD_IMGS_DIR = os.path.join(os.path.dirname(__file__), "Card_Imgs")
# ----------------------------

def detect_single_card():
    """
    Opens camera feed and waits until one card is clearly detected.
    Returns (rank, suit) once user confirms with 'c'.
    Press 'r' to retry or 'q' to quit without returning anything.
    """
    # Load templates
    train_ranks = Cards.load_ranks(CARD_IMGS_DIR + os.sep)
    train_suits = Cards.load_suits(CARD_IMGS_DIR + os.sep)

    # Start camera
    cap = cv2.VideoCapture(CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, IM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, IM_HEIGHT)

    if not cap.isOpened():
        print(f"[ERROR] Could not open camera index {CAM_INDEX}. Try 0/1/2.")
        return None

    print("[INFO] Hold a card steady in front of the camera.")
    print("Press 'c' to confirm, 'r' to retry, or 'q' to cancel.\n")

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

            # If exactly one card detected
            if len(cnts_sort) == 1 and cnt_is_card[0] == 1:
                qCard = Cards.preprocess_card(cnts_sort[0], frame)
                rank, suit, rdiff, sdiff = Cards.match_card(qCard, train_ranks, train_suits)

                qCard.best_rank_match = rank
                qCard.best_suit_match = suit
                qCard.rank_diff = rdiff
                qCard.suit_diff = sdiff

                detected_card = (rank, suit)

                # Draw results
                display = Cards.draw_results(display, qCard)
                cv2.drawContours(display, [cnts_sort[0]], -1, (0, 255, 0), 2)
                cv2.putText(display, "Press 'c' to confirm, 'r' to retry, or 'q' to quit.",
                            (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
            else:
                cv2.putText(display, "Show ONE card clearly...", (50, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            cv2.imshow("Card Detector (Confirm Card)", display)
            key = cv2.waitKey(1) & 0xFF

            if key == ord('c') and detected_card is not None:
                print(f"[INFO] Confirmed card: {detected_card[0]} of {detected_card[1]}")
                return detected_card

            elif key == ord('r'):
                print("[INFO] Retrying detection...")
                detected_card = None

            elif key == ord('q'):
                print("[INFO] Detection cancelled by user.")
                return None

    finally:
        cap.release()
        cv2.destroyAllWindows()
