# CardDetector.py (Windows/DroidCam version)
# Requires: opencv-python, numpy
# Relies on: Cards.py and Card_Imgs/ produced by Rank_Suit_Isolator.py

import cv2
import numpy as np
import os
import time
import Cards

# ---------- Config ----------
CAM_INDEX = 0          # your DroidCam index
IM_WIDTH  = 1920       # request; backend may clamp
IM_HEIGHT = 1080
CARD_IMGS_DIR = os.path.join(os.path.dirname(__file__), "Card_Imgs")
# ----------------------------

def main():
    # Load templates
    train_ranks = Cards.load_ranks(CARD_IMGS_DIR + os.sep)
    train_suits = Cards.load_suits(CARD_IMGS_DIR + os.sep)

    # Open USB camera (DroidCam)
    cap = cv2.VideoCapture(CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, IM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, IM_HEIGHT)
    if not cap.isOpened():
        raise SystemExit(f"[ERROR] Could not open camera index {CAM_INDEX}. Try 0/1/2.")

    print("[INFO] Press 'q' to quit.")
    t0, fcount = time.time(), 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[WARN] Failed to read frame")
                break

            display = frame.copy()

            # 1) Threshold image to find cards
            thresh = Cards.preprocess_image(frame)

            # 2) Find card-like contours
            cnts_sort, cnt_is_card = Cards.find_cards(thresh)

            # 3) For each detected card, isolate rank/suit, match, and draw
            if len(cnts_sort) != 0:
                for i in range(len(cnts_sort)):
                    if cnt_is_card[i] == 1:
                        qCard = Cards.preprocess_card(cnts_sort[i], frame)
                        rank, suit, rdiff, sdiff = Cards.match_card(qCard, train_ranks, train_suits)

                        # fill the qCard for draw_results
                        qCard.best_rank_match = rank
                        qCard.best_suit_match = suit
                        qCard.rank_diff = rdiff
                        qCard.suit_diff = sdiff

                        # The parameters to the draw_results function is what we need to incorporate into our current BL logic and UI
                        # display = the image of the frame that contains the card
                        # qCard = the detected card with the best rank and suit matches
                        #####################################################
                        display = Cards.draw_results(display, qCard)
                        #####################################################  
                        
                        cv2.drawContours(display, [cnts_sort[i]], -1, (0, 255, 0), 2)

            # FPS
            fcount += 1
            if fcount % 10 == 0:
                dt = time.time() - t0
                fps = fcount / dt if dt > 0 else 0
            try:
                fps
            except NameError:
                fps = 0.0
            cv2.putText(display, f"FPS: {fps:.1f}", (12, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,0), 2, cv2.LINE_AA)

            cv2.imshow("Card Detector (USB/DroidCam)", display)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
