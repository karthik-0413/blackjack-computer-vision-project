import cv2

# Load image (replace with your webcam frame instead)
img = cv2.imread("Cards/AS.png")
h, w = img.shape[:2]

# Define regions for rank/suit
corner_size = int(min(h, w) * 0.35)  # 25% of smaller dimension
top_left = img[0:corner_size, 0:corner_size]  # y1:y2, x1:x2
bottom_right = img[h-corner_size:h, w-corner_size:w]

# Show extracted corners
# cv2.imshow("Card", img)
cv2.imshow("Top Left Corner", top_left)
# cv2.imshow("Bottom Right Corner", bottom_right)

cv2.waitKey(0)
cv2.destroyAllWindows()
