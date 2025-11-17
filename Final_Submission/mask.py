import cv2
import os

input_folder = "Cards"
output_folder = "Card_Img"

# Create output folder if it doesn't exist
os.makedirs(output_folder, exist_ok=True)

# Get list of JPG/JPEG images inside Cards folder
image_files = [f for f in os.listdir(input_folder)
               if f.lower().endswith(('.jpg', '.jpeg'))]

for filename in image_files:
    img_path = os.path.join(input_folder, filename)

    # Read image
    img = cv2.imread(img_path)
    if img is None:
        print(f"Could not read {img_path}")
        continue

    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    print(img.shape)
    
    # Inverted mask
    _, mask = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)

    # Output filename (force .jpg)
    base_name = os.path.splitext(filename)[0]  # remove extension
    output_name = f"mask_{base_name}.jpg"
    # save_path = os.path.join(output_folder, output_name)

    # Save mask
    # cv2.imwrite(save_path, mask)

    # print(f"Saved: {save_path}")

print("Done!")
