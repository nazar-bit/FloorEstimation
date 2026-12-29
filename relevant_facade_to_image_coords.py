import os
import cv2
import numpy as np
import shapefile                    

from find_relevant_facades import find_relevant_facades
from scew import scew
from find_details_image import find_floors


IMAGE_WIDTH_PX = 14192
IMAGE_HEIGHT_PX = 10640

FOOTPRINT_Z = 251




def load_footprints(group_dir):
    sf = shapefile.Reader(os.path.join(group_dir, "footprints.shp"))
    result = {}
    for rec, shp in zip(sf.records(), sf.shapes()):
        name = rec["Filename"]               
        corners = np.array(shp.points[:4])    
        result[name] = corners
    return result


#Rebuild a pinhole camera from the 4 ground corners of one image.
def camera_from_footprint(corners, ground_z=FOOTPRINT_Z, w=IMAGE_WIDTH_PX, h=IMAGE_HEIGHT_PX):
    img_corners = np.array([(0, h), (0, 0), (w, 0), (w, h)], np.float32)

    origin = np.array([*corners.mean(axis=0), ground_z])    
    H = cv2.getPerspectiveTransform((corners - origin[:2]).astype(np.float32), img_corners)

    cx, cy = w / 2, h / 2
    a = H.copy()
    a[0] -= cx * a[2]            
    a[1] -= cy * a[2]
    f = np.sqrt(-(a[0, 0] * a[0, 1] + a[1, 0] * a[1, 1]) / (a[2, 0] * a[2, 1]))   
    a[:2] /= f                  
    a /= (np.linalg.norm(a[:, 0]) + np.linalg.norm(a[:, 1])) / 2                   
    if a[2, 2] < 0:              
        a = -a

    r1, r2, t = a[:, 0], a[:, 1], a[:, 2]
    R = np.column_stack([r1, r2, np.cross(r1, r2)])
    U, _, Vt = np.linalg.svd(R)
    R = U @ Vt                   

    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    return {
        "P": K @ np.column_stack([R, t]),      
        "origin": origin,
        "position": origin - R.T @ t,          
    }


def project(cam, points):
    X = np.atleast_2d(points) - cam["origin"]
    x = cam["P"] @ np.column_stack([X, np.ones(len(X))]).T
    return (x[:2] / x[2]).T


# Oblique image that looks most straight at the facade.
def best_image(facade, normal, footprints):
    center = np.mean(facade, axis=0)
    best = None
    for name, corners in footprints.items():
        if "Nadir" in name:                    
            continue
        cam = camera_from_footprint(corners)
        uv = project(cam, facade)
        if uv.min() < 0 or uv[:, 0].max() > IMAGE_WIDTH_PX or uv[:, 1].max() > IMAGE_HEIGHT_PX:
            continue                          

        to_cam = cam["position"][:2] - center[:2]
        score = np.dot(normal, to_cam / np.linalg.norm(to_cam))   
        if score > 0 and (best is None or score > best[0]):
            best = (score, name, cam)

    return None if best is None else best[1:]


def facade_image_coords(facade, normal, group_dir):
    found = best_image(facade, normal, load_footprints(group_dir))
    if found is None:
        return None
    name, cam = found
    return name, project(cam, np.asarray(facade, dtype=float))


def scew_input(uv, facade):
    pts = np.asarray(facade, dtype=float)

    c = pts - pts.mean(axis=0)
    n = sum(np.cross(c[i], c[(i + 1) % len(c)]) for i in range(len(c)))[:2]
    right = np.array([-n[1], n[0]])          
    along = pts[:, :2] @ right

    by_z = np.argsort(pts[:, 2])
    bottom = by_z[:2][np.argsort(along[by_z[:2]])]    
    top = by_z[2:][np.argsort(along[by_z[2:]])]

    W = np.linalg.norm(pts[bottom[1], :2] - pts[bottom[0], :2])    
    H = pts[top, 2].mean() - pts[bottom, 2].mean()
    return uv[[top[0], top[1], bottom[1], bottom[0]]], W, H





#TESTING
if __name__ == "__main__":
    group_dir = r"D:\FloorEstimation\sikme_snimky\SLS\uzemi01\skupina01"
    model_file = r"D:\FloorEstimation\Budovy_3D\Prah_7-4.gml"

    # Projection only (no street search): facade from the old test
    # facade = [(-743732.421, -1048373.846, 263.539), (-743732.421, -1048373.846, 243.43),
    #           (-743725.45, -1048391.473, 243.43), (-743725.45, -1048391.473, 263.539)]
    facade = [(-743926.742, -1048864.466, 232.098), (-743926.742, -1048864.466, 202.294),
            (-743924.300, -1048856.604, 202.294), (-743924.300, -1048856.604, 232.098)]
    name, uv = facade_image_coords(facade, np.array([-0.92992128, -0.36775862]), group_dir)
    uv, W, H = scew_input(uv.round(), facade)
    print(name)
    print(uv)
    print(W)
    print(H)


    
