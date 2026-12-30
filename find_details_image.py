import logging
import cv2
import numpy as np
from scipy.signal import find_peaks


logger = logging.getLogger(__name__)

PROMINENCE = 0.1



def find_edges_Prewitt(enhanced):
    kernel_x = np.array([
        [-1, 0, 1],
        [-1, 0, 1],
        [-1, 0, 1]
    ], dtype=np.float32)

    grad_x = cv2.filter2D(enhanced, cv2.CV_32F, kernel_x)
    return np.clip(grad_x, 0, 255).astype(np.uint8)


def find_edges_Canny(enhanced):
    blurred = cv2.GaussianBlur(enhanced, (5, 5), 1.4)
    dx = cv2.Sobel(blurred, cv2.CV_16S, 1, 0, ksize=3)
    dy = np.zeros_like(dx)
    return cv2.Canny(dx, dy, 50, 150)



#Handle outliers
def process_profile(profile):
    p_min = np.min(profile)
    p_max = np.max(profile)
    if p_max > p_min:
        normalized = (profile - p_min) / (p_max - p_min)
    else:
        normalized = profile.astype(float)
        
    noise_threshold = 0.15
    cleaned = np.where(normalized < noise_threshold, 0, normalized)
    return cleaned





def find_floors(skewed_img, s, gen_img_name = None):
    #Contrast Enhancement
    gray = cv2.cvtColor(skewed_img, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    #Find edges according to Canny or Prewitt
    edge_image = find_edges_Canny(enhanced)

    #Save image with edges
    if gen_img_name is not None:
        cv2.imwrite(gen_img_name, edge_image)

    #Convert to binary
    _, binary_edges = cv2.threshold(edge_image, 127, 255, cv2.THRESH_BINARY)
    binary_edges_norm = (binary_edges > 0).astype(np.float32)

    #Summation profiles
    row_profile = np.sum(binary_edges_norm, axis=1)
    col_profile = np.sum(binary_edges_norm, axis=0)

    horizontal_edge_profile = process_profile(row_profile)
    vertical_edge_profile = process_profile(col_profile)

    min_floor_height_pixels = int(2.5 * s)

    peaks, properties = find_peaks(
        horizontal_edge_profile, 
        distance=min_floor_height_pixels,  
        prominence=PROMINENCE                    
    )

    number_of_floors = len(peaks)
    logger.debug("Detected %d floor edges", number_of_floors)
    return number_of_floors








#Testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    img = cv2.imread("skewed3.jpg")
    find_floors(img, 13.5, gen_img_name = "details3.jpg")

    # img = cv2.imread("skewed_test2.jpg")

    # #Contrast Enhancement
    # gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    # enhanced = clahe.apply(gray)

    # #Prewitt
    # kernel_x = np.array([
    #     [-1, 0, 1],
    #     [-1, 0, 1],
    #     [-1, 0, 1]
    # ], dtype=np.float32)

    # grad_x = cv2.filter2D(enhanced, cv2.CV_32F, kernel_x)
    # edge_image = np.clip(grad_x, 0, 255).astype(np.uint8)

    # #Canny
    # blurred = cv2.GaussianBlur(enhanced, (5, 5), 1.4)
    # edge_image = cv2.Canny(blurred, threshold1=50, threshold2=150)


    # #save result for debugging
    # cv2.imwrite("details_test2.jpg", edge_image)



    # #Convert to binary
    # _, binary_edges = cv2.threshold(edge_image, 127, 255, cv2.THRESH_BINARY)
    # binary_edges_norm = (binary_edges > 0).astype(np.float32)

    # #Summation profiles
    # row_profile = np.sum(binary_edges_norm, axis=1)
    # col_profile = np.sum(binary_edges_norm, axis=0)

    # #Estimate num of floors
    # s= 13.5     #px/m

    # horizontal_edge_profile = process_profile(row_profile)
    # vertical_edge_profile = process_profile(col_profile)

    # min_floor_height_pixels = int(2.5 * s)

    # peaks, properties = find_peaks(
    #     horizontal_edge_profile, 
    #     distance=min_floor_height_pixels,  
    #     prominence=0.1                     
    # )

    # number_of_floors = len(peaks)
    # print(f"Estimated number of floors: {number_of_floors}")

