############## Cards.py ###############
#
# Author: Evan Juras (adapted)
# Date: 2025
# Description: USB-only card detector with live camera feed.
# Detects cards in real-time, isolates rank and suit, matches them,
# and overlays the results on the video feed.

import cv2
import numpy as np
import time
import os
import threading
import queue

### Constants ###
BKG_THRESH = 60
CARD_THRESH = 30

CORNER_WIDTH = 32
CORNER_HEIGHT = 84

RANK_WIDTH = 70
RANK_HEIGHT = 125

SUIT_WIDTH = 70
SUIT_HEIGHT = 100

RANK_DIFF_MAX = 2000
SUIT_DIFF_MAX = 700

CARD_MAX_AREA = 120000
CARD_MIN_AREA = 25000

font = cv2.FONT_HERSHEY_SIMPLEX

### Helper for OpenCV 3/4 contours ###
def _find_contours(img, mode=cv2.RETR_TREE, method=cv2.CHAIN_APPROX_SIMPLE):
    res = cv2.findContours(img, mode, method)
    return (res[0], res[1]) if len(res) == 2 else (res[1], res[2])

### Structures to hold query card and train card information ###
class Query_card:
    def __init__(self):
        self.contour = []
        self.width, self.height = 0, 0
        self.corner_pts = []
        self.center = []
        self.warp = []
        self.rank_img = []
        self.suit_img = []
        self.best_rank_match = "Unknown"
        self.best_suit_match = "Unknown"
        self.rank_diff = 0
        self.suit_diff = 0

class Train_ranks:
    def __init__(self):
        self.img = []
        self.name = "Placeholder"

class Train_suits:
    def __init__(self):
        self.img = []
        self.name = "Placeholder"

### Load training images ###
def load_ranks(filepath):
    train_ranks = []
    for i, Rank in enumerate(['Ace','Two','Three','Four','Five','Six','Seven',
                 'Eight','Nine','Ten','Jack','Queen','King']):
        tr = Train_ranks()
        tr.name = Rank
        tr.img = cv2.imread(os.path.join(filepath, Rank + '.jpg'), cv2.IMREAD_GRAYSCALE)
        train_ranks.append(tr)
    return train_ranks

def load_suits(filepath):
    train_suits = []
    for i, Suit in enumerate(['Spades','Diamonds','Clubs','Hearts']):
        ts = Train_suits()
        ts.name = Suit
        ts.img = cv2.imread(os.path.join(filepath, Suit + '.jpg'), cv2.IMREAD_GRAYSCALE)
        train_suits.append(ts)
    return train_suits

### Preprocess full camera image ###
def preprocess_image(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray,(5,5),0)
    h, w = image.shape[:2]
    bkg_level = gray[int(h/100), int(w/2)]
    thresh_level = int(bkg_level) + BKG_THRESH
    _, thresh = cv2.threshold(blur, thresh_level, 255, cv2.THRESH_BINARY)
    return thresh

### Find card contours ###
def find_cards(thresh_image):
    cnts, hier = _find_contours(thresh_image, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    H, W = thresh_image.shape[:2]
    frame_area = H * W
    min_area = max(CARD_MIN_AREA, int(frame_area * 0.010))
    max_area = max(min_area + 1, int(frame_area * 0.35))

    index_sort = sorted(range(len(cnts)), key=lambda i: cv2.contourArea(cnts[i]), reverse=True)

    if len(cnts) == 0:
        return [], []

    cnts_sort = []
    hier_sort = []
    cnt_is_card = np.zeros(len(cnts), dtype=int)

    for i in index_sort:
        cnts_sort.append(cnts[i])
        hier_sort.append(hier[0][i])

    for i in range(len(cnts_sort)):
        size = cv2.contourArea(cnts_sort[i])
        peri = cv2.arcLength(cnts_sort[i], True)
        approx = cv2.approxPolyDP(cnts_sort[i], 0.01*peri, True)
        if (size < max_area) and (size > min_area) and (hier_sort[i][3] == -1) and (len(approx) == 4):
            cnt_is_card[i] = 1

    return cnts_sort, cnt_is_card

### Flatten a card image ###
def flattener(image, pts, w, h):
    temp_rect = np.zeros((4,2), dtype="float32")
    s = np.sum(pts, axis=2)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    diff = np.diff(pts, axis=-1)
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]

    if w <= 0.8*h: # vertical
        temp_rect[0] = tl; temp_rect[1] = tr; temp_rect[2] = br; temp_rect[3] = bl
    elif w >= 1.2*h: # horizontal
        temp_rect[0] = bl; temp_rect[1] = tl; temp_rect[2] = tr; temp_rect[3] = br
    else: # diamond
        if pts[1][0][1] <= pts[3][0][1]:
            temp_rect[0] = pts[1][0]; temp_rect[1] = pts[0][0]; temp_rect[2] = pts[3][0]; temp_rect[3] = pts[2][0]
        else:
            temp_rect[0] = pts[0][0]; temp_rect[1] = pts[3][0]; temp_rect[2] = pts[2][0]; temp_rect[3] = pts[1][0]

    maxWidth = 200
    maxHeight = 300
    dst = np.array([[0,0],[maxWidth-1,0],[maxWidth-1,maxHeight-1],[0,maxHeight-1]], np.float32)
    M = cv2.getPerspectiveTransform(temp_rect, dst)
    warp = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    warp = cv2.cvtColor(warp, cv2.COLOR_BGR2GRAY)
    return warp

### Preprocess individual card ###
def preprocess_card(contour, image):
    qCard = Query_card()
    qCard.contour = contour
    peri = cv2.arcLength(contour, True)
    approx = cv2.approxPolyDP(contour, 0.01*peri, True)
    pts = np.float32(approx)
    qCard.corner_pts = pts
    x,y,w,h = cv2.boundingRect(contour)
    qCard.width, qCard.height = w, h
    average = np.sum(pts, axis=0)/len(pts)
    qCard.center = [int(average[0][0]), int(average[0][1])]
    qCard.warp = flattener(image, pts, w, h)

    Qcorner = qCard.warp[0:CORNER_HEIGHT, 0:CORNER_WIDTH]
    Qcorner_zoom = cv2.resize(Qcorner, (0,0), fx=4, fy=4)
    white_level = Qcorner_zoom[15,int((CORNER_WIDTH*4)/2)]
    thresh_level = max(1, white_level - CARD_THRESH)
    _, query_thresh = cv2.threshold(Qcorner_zoom, thresh_level, 255, cv2.THRESH_BINARY_INV)

    Qrank = query_thresh[20:185, 0:128]
    Qsuit = query_thresh[186:336, 0:128]

    Qrank_cnts, _ = _find_contours(Qrank, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if len(Qrank_cnts) != 0:
        x1,y1,w1,h1 = cv2.boundingRect(sorted(Qrank_cnts, key=cv2.contourArea, reverse=True)[0])
        qCard.rank_img = cv2.resize(Qrank[y1:y1+h1, x1:x1+w1], (RANK_WIDTH, RANK_HEIGHT))

    Qsuit_cnts, _ = _find_contours(Qsuit, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if len(Qsuit_cnts) != 0:
        x2,y2,w2,h2 = cv2.boundingRect(sorted(Qsuit_cnts, key=cv2.contourArea, reverse=True)[0])
        qCard.suit_img = cv2.resize(Qsuit[y2:y2+h2, x2:x2+w2], (SUIT_WIDTH, SUIT_HEIGHT))

    return qCard

### Match query card to training images ###
def match_card(qCard, train_ranks, train_suits):
    best_rank_diff = 10000
    best_suit_diff = 10000
    best_rank_name = "Unknown"
    best_suit_name = "Unknown"

    if len(qCard.rank_img) != 0 and len(qCard.suit_img) != 0:
        for Trank in train_ranks:
            diff = cv2.absdiff(qCard.rank_img, Trank.img)
            rank_diff = int(np.sum(diff)/255)
            if rank_diff < best_rank_diff:
                best_rank_diff = rank_diff
                best_rank_name = Trank.name

        for Tsuit in train_suits:
            diff = cv2.absdiff(qCard.suit_img, Tsuit.img)
            suit_diff = int(np.sum(diff)/255)
            if suit_diff < best_suit_diff:
                best_suit_diff = suit_diff
                best_suit_name = Tsuit.name

    if best_rank_diff < RANK_DIFF_MAX:
        qCard.best_rank_match = best_rank_name
        qCard.rank_diff = best_rank_diff
    if best_suit_diff < SUIT_DIFF_MAX:
        qCard.best_suit_match = best_suit_name
        qCard.suit_diff = best_suit_diff

    return qCard

### Draw results on image ###
def draw_results(image, qCard):
    x = qCard.center[0]
    y = qCard.center[1]
    cv2.circle(image, (x,y), 5, (255,0,0), -1)

    cv2.putText(image, f"{qCard.best_rank_match} of", (x-60,y-10), font, 1, (0,0,0), 3, cv2.LINE_AA)
    cv2.putText(image, f"{qCard.best_rank_match} of", (x-60,y-10), font, 1, (50,200,200), 2, cv2.LINE_AA)

    cv2.putText(image, qCard.best_suit_match, (x-60,y+25), font, 1, (0,0,0), 3, cv2.LINE_AA)
    cv2.putText(image, qCard.best_suit_match, (x-60,y+25), font, 1, (50,200,200), 2, cv2.LINE_AA)

    return image

qCard_queue = queue.Queue()

### Live USB camera stream ###
def start_camera(train_ranks, train_suits):
    cap = cv2.VideoCapture(1)
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        thresh = preprocess_image(frame)
        cnts, cnt_is_card = find_cards(thresh)
        for i, is_card in enumerate(cnt_is_card):
            if is_card:
                qCard = preprocess_card(cnts[i], frame)
                qCard = match_card(qCard, train_ranks, train_suits)
                frame = draw_results(frame, qCard)
                # Push the detected card to the queue
                if qCard is not None:
                    qCard_queue.put(qCard)

        cv2.imshow("Card Detector", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    img_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Card_Imgs')
    train_ranks = load_ranks(img_path)
    train_suits = load_suits(img_path)
    start_camera(train_ranks, train_suits)
