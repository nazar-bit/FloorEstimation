import logging
import numpy as np
import cv2
import os
from functools import lru_cache 

from find_relevant_facades import find_relevant_facades
from find_relevant_facades import find_relevant_roofs
from relevant_facade_to_image_coords import facade_image_coords
from relevant_facade_to_image_coords import scew_input
from scew import scew
from unite_facades import unite_facades
from find_details_image import find_floors


s = 13.5


CITY_GML_FOLDER = "Budovy_3D/"
OBLIQUE_IMGS_FOLDER = "sikme_snimky/SLS/"
DEBUG_IMGS_FOLDER_NAME = "DEBUG_IMGS/"

SKEWED_FACADE_IMG_NAME = "skewed"
UNITED_FACADE_IMG_NAME = "united"
DETAILS_FACADE_IMG_NAME = "details"

SKEWED_ROOF_IMG_NAME = "skewed_roof"
UNITED_ROOF_IMG_NAME = "united_roofs"
DETAILS_ROOF_IMG_NAME = "details_roofs"

logger = logging.getLogger(__name__)




@lru_cache(maxsize=2)
def load_photo(path):
    return cv2.imread(path)


def estimate_floors(street_name, model_file, target_id, group_dir, debug_imgs=False,
                    save_united_facades=False, save_united_roofs=False):
    facades = find_relevant_facades(street_name, model_file, target_id)
    if not facades:
        return None, None

    united_facade_name = None
    details_facade_name = None
    united_roof_name = None
    details_roof_name = None

    if debug_imgs is not False:
        united_facade_name = DEBUG_IMGS_FOLDER_NAME + UNITED_FACADE_IMG_NAME+".jpg"
        details_facade_name = DEBUG_IMGS_FOLDER_NAME + DETAILS_FACADE_IMG_NAME+".jpg"
        united_roof_name = DEBUG_IMGS_FOLDER_NAME + UNITED_ROOF_IMG_NAME+".jpg"
        details_roof_name = DEBUG_IMGS_FOLDER_NAME + DETAILS_ROOF_IMG_NAME+".jpg"

    if save_united_facades:
        united_facade_name = DEBUG_IMGS_FOLDER_NAME + UNITED_FACADE_IMG_NAME + target_id + ".jpg"
    if save_united_roofs:
        united_roof_name = DEBUG_IMGS_FOLDER_NAME + UNITED_ROOF_IMG_NAME + target_id + ".jpg"

    idx = 0
    skewed_facade_imgs = []
    visible_facades = []
    for facade in facades:
        logger.debug("Facade")
        found = facade_image_coords(facade[0], facade[1], group_dir)
        if found is None:
            logger.error("%s: no photo sees one of the facades, skipping it", target_id)
            continue
        name, uv = found
        uv, W, H = scew_input(uv.round(), facade[0])

        relevant_img = load_photo(os.path.join(group_dir, name + ".jpg"))
        skewed_name = None
        if debug_imgs is not False:
            idx += 1
            skewed_name = DEBUG_IMGS_FOLDER_NAME + SKEWED_FACADE_IMG_NAME + str(idx) + ".jpg"
        visible_facades.append(facade) 
        skewed_facade_imgs.append(scew(relevant_img, W, H, uv, gen_img_name=skewed_name))

    if not visible_facades:                 
        logger.error("%s: no photo sees any of the facades", target_id)
        return None, None
    united_img = unite_facades(skewed_facade_imgs, visible_facades, gen_img_name=united_facade_name)
    floors = find_floors(united_img, s, gen_img_name=details_facade_name)
    logger.info("%s: floors: %d", target_id, floors)

    roofs = find_relevant_roofs(model_file, target_id, facades[0][1])
    if not roofs:
        logger.info("%s: roof floors: 0 (no sloped roofs facing the street)", target_id)
        return floors, 0
    
    idx = 0
    skewed_roof_imgs = []
    for roof in roofs:
        logger.debug("Roof")
        found = facade_image_coords(roof[0], roof[1], group_dir)
        if found is None:
            logger.error("%s: no photo sees one of the roofs", target_id)
            return floors, None
        name, uv = found
        uv, W, H = scew_input(uv.round(), roof[0])

        relevant_img = load_photo(os.path.join(group_dir, name + ".jpg"))
        skewed_name = None
        if debug_imgs is not False:
            idx += 1
            skewed_name = DEBUG_IMGS_FOLDER_NAME + SKEWED_ROOF_IMG_NAME + str(idx) + ".jpg"
        skewed_roof_imgs.append(scew(relevant_img, W, H, uv, gen_img_name=skewed_name))
    
    united_roofs_img = unite_facades(skewed_roof_imgs, roofs, gen_img_name=united_roof_name)
    roof_floors = find_floors(united_roofs_img, s, gen_img_name=details_roof_name)
    logger.info("%s: roof floors: %d", target_id, roof_floors)
    return floors, roof_floors

    
   


#TESTING
if __name__ == "__main__":
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

    log_file = logging.FileHandler(os.path.join(os.path.dirname(os.path.abspath(__file__)), "floor_estimation.log"),
                                   mode="w", encoding="utf-8")
    log_file.setLevel(logging.DEBUG)
    log_file.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))

    logging.basicConfig(level=logging.DEBUG, handlers=[console, log_file])



    # target_id = "_172030"
    # street_name = "Nad Strouhou"
    # group_dir = OBLIQUE_IMGS_FOLDER + "uzemi01/skupina01"
    # model_file = CITY_GML_FOLDER + "Prah_7-4.gml"

    target_id = "_79420"
    street_name = "Náměstí republiky"
    group_dir = OBLIQUE_IMGS_FOLDER + "uzemi02/skupina01"
    model_file = CITY_GML_FOLDER + "Prah_6-1.gml"


    estimate_floors(street_name, model_file, target_id, group_dir, debug_imgs=True)