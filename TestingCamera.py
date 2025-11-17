import cv2
import os
import time
import numpy as np
from collections import Counter

# -------------------------------
# Configuration
# -------------------------------
TEMPLATE_FOLDER = "Cards"  # folder with 52 cropped corner images
ROI = (200, 100, 200, 300)         # x, y, w, h for card placement
CORNER_PERCENT = 0.35               # 35% of card size for top-left corner
DETECTION_DURATION = 5              # seconds to accumulate guesses
ORB_FEATURES = 1000                 # ORB keypoints

# -------------------------------
# Load templates
# -------------------------------
def load_templates(folder):
    templates = {}
    orb = cv2.ORB_create(nfeatures=ORB_FEATURES)
    for file in os.listdir(folder):
        if file.lower().endswith((".png", ".jpg", ".jpeg")):
            name = os.path.splitext(file)[0]
            img = cv2.imread(os.path.join(folder, file), cv2.IMREAD_GRAYSCALE)
            kp, des = orb.detectAndCompute(img, None)
            if des is not None:
                templates[name] = {"img": img, "kp": kp, "des": des}
    return templates

# -------------------------------
# Format card name
# -------------------------------
def format_card_name(code):
    rank = code[:-1]
    suit = code[-1]
    suits_map = {"S": "Spades", "H": "Hearts", "C": "Clubs", "D": "Diamonds"}
    return f"{rank} of {suits_map.get(suit, '?')}"

# -------------------------------
# Warp card from ROI
# -------------------------------
def warp_card(frame, roi):
    x, y, w, h = roi
    roi_frame = frame[y:y+h, x:x+w]
    gray = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5,5), 0)
    edges = cv2.Canny(blur, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    largest = max(contours, key=cv2.contourArea)
    peri = cv2.arcLength(largest, True)
    approx = cv2.approxPolyDP(largest, 0.02*peri, True)
    if len(approx) != 4:
        return None
    pts = approx.reshape(4,2)
    rect = np.zeros((4,2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    dst = np.array([[0,0],[200-1,0],[200-1,300-1],[0,300-1]], dtype="float32")
    M = cv2.getPerspectiveTransform(rect, dst)
    warp = cv2.warpPerspective(roi_frame, M, (200,300))
    return warp

# -------------------------------
# Crop top-left corner
# -------------------------------
def get_top_left_corner(warped, percent=CORNER_PERCENT):
    h, w = warped.shape[:2]
    size = int(min(h, w) * percent)
    corner = warped[0:size, 0:size]
    gray = cv2.cvtColor(corner, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)
    return thresh

# -------------------------------
# ORB matching
# -------------------------------
def match_card(corner_img, templates):
    orb = cv2.ORB_create(nfeatures=ORB_FEATURES)
    kp1, des1 = orb.detectAndCompute(corner_img, None)
    if des1 is None:
        return None
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    best_match = None
    max_matches = 0
    for name, data in templates.items():
        kp2, des2 = data["kp"], data["des"]
        if des2 is None:
            continue
        matches = bf.match(des1, des2)
        if len(matches) > max_matches:
            max_matches = len(matches)
            best_match = name
    return best_match

# -------------------------------
# Main detection loop
# -------------------------------
def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Cannot open camera.")
        return

    templates = load_templates(TEMPLATE_FOLDER)
    print(f"Loaded {len(templates)} templates")

    started = False
    detecting = False
    detection_results = []
    detection_start_time = None

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        x, y, w, h = ROI
        cv2.rectangle(frame, (x,y), (x+w, y+h), (0,255,0), 2)

        if not started:
            cv2.putText(frame, "Press 1 to start detection", (50,50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
        else:
            if detecting:
                warped = warp_card(frame, ROI)
                if warped is not None:
                    corner = get_top_left_corner(warped)
                    detected = match_card(corner, templates)
                    if detected:
                        detection_results.append(detected)

                elapsed = time.time() - detection_start_time
                cv2.putText(frame, f"Detecting... {elapsed:.1f}s", (50,50),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)

                if elapsed >= DETECTION_DURATION:
                    if detection_results:
                        most_common = Counter(detection_results).most_common(1)[0][0]
                        readable_name = format_card_name(most_common)
                        cv2.putText(frame, f"Final: {readable_name}", (x, y-10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
                        print(f"Final decision: {readable_name}")
                    else:
                        cv2.putText(frame, "No card detected", (x, y-10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

                    detecting = False
                    detection_results.clear()

        cv2.imshow("Webcam", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('1'):
            started = True
            detecting = True
            detection_start_time = time.time()
            detection_results.clear()

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
