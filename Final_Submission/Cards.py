"""
Cards.py - Card Recognition System
ECE 2390 Image Processing Final Project

Detects and identifies playing cards using computer vision.
Functions are ordered in the sequence they're called during detection.
"""

import numpy as np
import cv2

# ============================================================================
# SETTINGS
# ============================================================================
BACKGROUND_THRESHOLD = 60
CARD_CORNER_THRESHOLD = 30
MIN_CARD_SIZE = 25000
MAX_CARD_SIZE = 120000
CORNER_W, CORNER_H = 32, 84
RANK_W, RANK_H = 70, 125
SUIT_W, SUIT_H = 70, 100
MAX_RANK_DIFFERENCE = 2000
MAX_SUIT_DIFFERENCE = 700


# ============================================================================
# DATA CLASSES
# ============================================================================
class DetectedCard:
    """Info about a detected card"""
    def __init__(self):
        self.outline = []
        self.w = self.h = 0
        self.corners = []
        self.center_x = self.center_y = 0
        self.flattened = []
        self.rank_image = []
        self.suit_image = []
        self.identified_rank = ""
        self.identified_suit = ""
        self.rank_score = self.suit_score = 0


class ReferenceRank:
    """Template for a rank"""
    def __init__(self):
        self.template = []
        self.label = ""


class ReferenceSuit:
    """Template for a suit"""
    def __init__(self):
        self.template = []
        self.label = ""


# ============================================================================
# STEP 1: LOAD REFERENCE IMAGES (Run once at startup)
# ============================================================================
def setup_rank_references(folder_path):
    """Load all 13 rank templates"""
    ranks = []
    for name in ['Ace', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven',
                 'Eight', 'Nine', 'Ten', 'Jack', 'Queen', 'King']:
        ref = ReferenceRank()
        ref.label = name
        ref.template = cv2.imread(folder_path + name + '.jpg', cv2.IMREAD_GRAYSCALE)
        ranks.append(ref)
    return ranks


def setup_suit_references(folder_path):
    """Load all 4 suit templates"""
    suits = []
    for name in ['Spades', 'Diamonds', 'Clubs', 'Hearts']:
        ref = ReferenceSuit()
        ref.label = name
        ref.template = cv2.imread(folder_path + name + '.jpg', cv2.IMREAD_GRAYSCALE)
        suits.append(ref)
    return suits


# ============================================================================
# STEP 2: CONVERT IMAGE TO BINARY (Preprocessing)
# ============================================================================
def convert_to_binary(image):
    """Convert color image to black/white binary"""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Adaptive threshold based on lighting
    h, w = image.shape[:2]
    bg_sample = gray[int(h / 100), int(w / 2)]
    thresh_val = int(bg_sample) + BACKGROUND_THRESHOLD
    _, binary = cv2.threshold(blurred, thresh_val, 255, cv2.THRESH_BINARY)
    
    return binary


# ============================================================================
# STEP 3: FIND CARDS (Contour detection)
# ============================================================================
def locate_cards_in_image(binary_image):
    """Find all card-shaped contours"""
    # Find contours
    contours, hierarchy = _find_contours(binary_image)
    
    if len(contours) == 0:
        return [], []
    
    # Calculate size limits
    h, w = binary_image.shape[:2]
    min_area = max(MIN_CARD_SIZE, int(h * w * 0.01))
    max_area = max(min_area + 1, int(h * w * 0.35))
    
    # Sort by size
    sorted_idx = sorted(range(len(contours)), 
                       key=lambda i: cv2.contourArea(contours[i]), 
                       reverse=True)
    
    sorted_contours = [contours[i] for i in sorted_idx]
    sorted_hier = [hierarchy[0][i] for i in sorted_idx]
    is_card = np.zeros(len(contours), dtype=int)
    
    # Check which are cards
    for i, cnt in enumerate(sorted_contours):
        area = cv2.contourArea(cnt)
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.01 * peri, True)
        
        if (min_area < area < max_area and 
            len(approx) == 4 and 
            sorted_hier[i][3] == -1):
            is_card[i] = 1
    
    return sorted_contours, is_card


# ============================================================================
# STEP 4: EXTRACT CARD INFO (Get rank/suit regions)
# ============================================================================
def extract_card_info(contour, image):
    """Extract rank and suit from card contour"""
    card = DetectedCard()
    card.outline = contour
    
    # Get corners
    peri = cv2.arcLength(contour, True)
    approx = cv2.approxPolyDP(contour, 0.01 * peri, True)
    card.corners = np.float32(approx)
    
    # Get dimensions
    x, y, w, h = cv2.boundingRect(contour)
    card.w, card.h = w, h
    
    # Get center
    avg = np.sum(card.corners, axis=0) / len(card.corners)
    card.center_x = int(avg[0][0])
    card.center_y = int(avg[0][1])
    
    # Flatten card
    card.flattened = _straighten_card(image, card.corners, w, h)
    
    # Get corner region
    corner = card.flattened[0:CORNER_H, 0:CORNER_W]
    corner_zoom = cv2.resize(corner, (0, 0), fx=4, fy=4)
    
    # Threshold corner
    white = corner_zoom[15, int((CORNER_W * 4) / 2)]
    thresh = max(1, white - CARD_CORNER_THRESHOLD)
    _, corner_bin = cv2.threshold(corner_zoom, thresh, 255, cv2.THRESH_BINARY_INV)
    
    # Split into rank and suit
    rank_region = corner_bin[20:185, 0:128]
    suit_region = corner_bin[186:336, 0:128]
    
    # Extract rank
    rank_cnts, _ = _find_contours(rank_region)
    if rank_cnts:
        rank_cnts = sorted(rank_cnts, key=cv2.contourArea, reverse=True)
        x1, y1, w1, h1 = cv2.boundingRect(rank_cnts[0])
        rank_crop = rank_region[y1:y1+h1, x1:x1+w1]
        card.rank_image = cv2.resize(rank_crop, (RANK_W, RANK_H))
    
    # Extract suit
    suit_cnts, _ = _find_contours(suit_region)
    if suit_cnts:
        suit_cnts = sorted(suit_cnts, key=cv2.contourArea, reverse=True)
        x2, y2, w2, h2 = cv2.boundingRect(suit_cnts[0])
        suit_crop = suit_region[y2:y2+h2, x2:x2+w2]
        card.suit_image = cv2.resize(suit_crop, (SUIT_W, SUIT_H))
    
    return card


# ============================================================================
# STEP 5: IDENTIFY CARD (Match against templates)
# ============================================================================
def identify_card(card, rank_refs, suit_refs):
    """Match card to reference templates"""
    best_rank = ""
    best_suit = ""
    best_rank_diff = 10000
    best_suit_diff = 10000
    
    if len(card.rank_image) > 0 and len(card.suit_image) > 0:
        # Match rank
        for ref in rank_refs:
            diff = cv2.absdiff(card.rank_image, ref.template)
            score = int(np.sum(diff) / 255)
            if score < best_rank_diff:
                best_rank_diff = score
                best_rank = ref.label
        
        # Match suit
        for ref in suit_refs:
            diff = cv2.absdiff(card.suit_image, ref.template)
            score = int(np.sum(diff) / 255)
            if score < best_suit_diff:
                best_suit_diff = score
                best_suit = ref.label
    
    # Check thresholds
    if best_rank_diff >= MAX_RANK_DIFFERENCE:
        best_rank = ""
    if best_suit_diff >= MAX_SUIT_DIFFERENCE:
        best_suit = ""
    
    return best_rank, best_suit, best_rank_diff, best_suit_diff


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
def _find_contours(img, mode=cv2.RETR_TREE, method=cv2.CHAIN_APPROX_SIMPLE):
    """OpenCV version-safe contour finder"""
    result = cv2.findContours(img, mode, method)
    return (result[0], result[1]) if len(result) == 2 else (result[1], result[2])


def _straighten_card(image, corners, w, h):
    """Flatten card using perspective transform"""
    ordered = np.zeros((4, 2), dtype="float32")
    
    # Find corner positions
    sums = np.sum(corners, axis=2)
    diffs = np.diff(corners, axis=-1)
    tl = corners[np.argmin(sums)]
    br = corners[np.argmax(sums)]
    tr = corners[np.argmin(diffs)]
    bl = corners[np.argmax(diffs)]
    
    # Order based on orientation
    ratio = w / h
    if ratio <= 0.8:  # Vertical
        ordered[0], ordered[1], ordered[2], ordered[3] = tl, tr, br, bl
    elif ratio >= 1.2:  # Horizontal
        ordered[0], ordered[1], ordered[2], ordered[3] = bl, tl, tr, br
    else:  # Diagonal
        if corners[1][0][1] <= corners[3][0][1]:
            ordered[0] = corners[1][0]
            ordered[1] = corners[0][0]
            ordered[2] = corners[3][0]
            ordered[3] = corners[2][0]
        else:
            ordered[0] = corners[0][0]
            ordered[1] = corners[3][0]
            ordered[2] = corners[2][0]
            ordered[3] = corners[1][0]
    
    # Transform to 200x300
    dst = np.array([[0, 0], [199, 0], [199, 299], [0, 299]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(ordered, dst)
    warped = cv2.warpPerspective(image, M, (image.shape[0], image.shape[1]))
    return cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)


# Old names for compatibility
Query_card = DetectedCard
Train_ranks = ReferenceRank
Train_suits = ReferenceSuit