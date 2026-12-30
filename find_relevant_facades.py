import logging
from lxml import etree
import numpy as np
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Point
from functools import lru_cache  


logger = logging.getLogger(__name__)

NAME_COLUMN = "MKN"     

NS = {
    "bldg": "http://www.opengis.net/citygml/building/2.0",
    "gml": "http://www.opengis.net/gml",
    "gen": "http://www.opengis.net/citygml/generics/2.0",
}
GML_ID = "{http://www.opengis.net/gml}id"

STREET_FILE = r"D:\FloorEstimation\DOP_CUR_DOP_TSK_ULICUSPAKOM_L\DOP_TSK_UlicUsPAKOM_l.shp"
STREETS = gpd.read_file(STREET_FILE)  

MAX_DISTANCE_TO_STREET = 500
MAX_ANGLE = 10   
FLAT_ROOF_MAX_SLOPE = 20      # degrees, roofs flatter than this are flat
SLOPED_ROOF_MAX_SLOPE = 60    # degrees, roofs steeper than this are not counted as roofs
RIDGE_TOLERANCE = 0.5         # m, the 2 top points of a usable roof must be this level (skips triangular hip ends)
MIN_FACADE_AREA = 60          # m2, smaller facades are discarded 



@lru_cache(maxsize=1)
def load_gml(model_file):
    return etree.parse(model_file)

# Get geometry of one building according to kind (Walls/Roofs)
def surfaces(building, kind):
    """kind: 'WallSurface', 'RoofSurface' or 'GroundSurface'.
    Returns a list of polygons, each a list of (x, y, z) points."""
    polys = []
    for surf in building.iterfind(f".//bldg:{kind}", NS):
        for pl in surf.iterfind(".//gml:exterior//gml:posList", NS):
            v = [float(n) for n in pl.text.split()]

            polys.append( wall_rectangle( [tuple(v[i:i + 3]) for i in range(0, len(v), 3)] ) )
    return polys


# Transform n-shaped surface into 4-shaped
# def to_four_points(points):
#     pts = [np.array(p) for p in points]

#     # drop the closing point 
#     if np.allclose(pts[0], pts[-1]):
#         pts = pts[:-1]

#     # only 3 points (inserts 4th point at the middle of the longest edge for better spacing)
#     if len(pts) == 3:
#         lengths = [np.linalg.norm(pts[(i + 1) % 3] - pts[i]) for i in range(3)]
#         i = int(np.argmax(lengths))
#         pts.insert(i + 1, (pts[i] + pts[(i + 1) % 3]) / 2)

#     # more than 4 points
#     # Visvalingam–Whyatt line simplification
#     while len(pts) > 4:
#         n = len(pts)
#         importance = []
#         for i in range(n):
#             a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
#             importance.append(np.linalg.norm(np.cross(b - a, c - a)))
#         del pts[int(np.argmin(importance))]

#     return np.array(pts)



def wall_rectangle(points):
    pts = np.array(points)
    normal = facade_normal(pts)
    right = np.array([-normal[1], normal[0]])
    along = pts[:, :2] @ right

    x1, y1 = pts[np.argmin(along), :2]      
    x2, y2 = pts[np.argmax(along), :2]      
    bottom, top = pts[:, 2].min(), pts[:, 2].max()

    return np.array([(x1, y1, bottom), (x2, y2, bottom), (x2, y2, top), (x1, y1, top)])


# Newell's method
def newell(pts):
    pts = pts - pts.mean(axis=0)              
    n = np.zeros(3)
    for i in range(len(pts)):
        n += np.cross(pts[i], pts[(i + 1) % len(pts)])
    return n


# Find facade's normal vector
def facade_normal(wall):
    n = newell(wall)
    n_xy = n[:2]
    return n_xy / np.linalg.norm(n_xy)


# Discard facades whose area is smaller than min_area (m2)
def discard_small_facades(facades, min_area=MIN_FACADE_AREA):
    kept = []
    for wall, normal in facades:
        area = np.linalg.norm(newell(wall)) / 2
        if area >= min_area:
            kept.append((wall, normal))
        else:
            logger.info("Discarded small facade, area %.1f m2", area)
    return kept


def bottom_midpoint(wall):
    two_lowest = wall[np.argsort(wall[:, 2])[:2]]   
    return two_lowest.mean(axis=0)[:2]            


def distance_to_street(wall, normal, street, max_dist=MAX_DISTANCE_TO_STREET):
    start = bottom_midpoint(wall)             

    ray = LineString([start, start + normal * max_dist])
    hit = ray.intersection(street)
    if hit.is_empty:
        return None
    return Point(start).distance(hit)


# Sloped roofs of the building that face the same way as its street facades.
def find_relevant_roofs(model_file, target_id, normal_facade):
    tree = load_gml(model_file)
    building = tree.xpath("//bldg:Building[@gml:id=$id]", namespaces=NS, id=target_id)[0]

    min_cos = np.cos(np.radians(MAX_ANGLE))
    relevant = []
    for surf in building.iterfind(".//bldg:RoofSurface", NS):
        steepness = float(surf.find("gen:doubleAttribute[@name='Steepness']/gen:value", NS).text)   # degrees
        if not FLAT_ROOF_MAX_SLOPE <= steepness <= SLOPED_ROOF_MAX_SLOPE:
            continue       # flat, or too steep to be a sloped roof

        for pl in surf.iterfind(".//gml:exterior//gml:posList", NS):
            v = [float(n) for n in pl.text.split()]
            roof = wall_rectangle([tuple(v[i:i + 3]) for i in range(0, len(v), 3)])
            roof_normal = facade_normal(roof)
            if np.dot(roof_normal, normal_facade) < min_cos:
                continue                      # does not face the street
            z = np.sort(roof[:, 2])
            if z[3] - z[2] > RIDGE_TOLERANCE:
                continue                      # triangle (skewing will be broken)
            relevant.append((roof, roof_normal))

    logger.debug("Detected relevant roofs: %d", len(relevant))
    return discard_small_facades(relevant)



# Finds relevant facades
# Returns [( np.array( () ), np.array() )]
def find_relevant_facades(street_name, model_file, target_id):
    found = STREETS[STREETS[NAME_COLUMN].str.contains(street_name, case=False, na=False)]
    if found.empty:
        logger.error("Street '%s' not found in the street file", street_name)
        return None
    street = found.geometry.union_all()

    tree = load_gml(model_file)

    found_buildings = tree.xpath("//bldg:Building[@gml:id=$id]", namespaces=NS, id=target_id)
    if not found_buildings:
        logger.error("Building %s not found in %s", target_id, model_file)
        return None
    building = found_buildings[0]
    walls = surfaces(building, "WallSurface")   #type  [np.array( () )]
    #roofs = surfaces(building, "RoofSurface")

    normals = []
    potentials = []
    closest = MAX_DISTANCE_TO_STREET
    closest_normal = None
    for idx, wall in enumerate(walls):
        normals.append(facade_normal(wall))
        dist = distance_to_street(wall, normals[-1], street)
        if dist:
            if dist < closest:
                closest = dist
                closest_normal = normals[-1]
            logger.debug("Wall %s, distance to street %.1f m", wall, dist)
            potentials.append(idx)

    facades = []

    if closest_normal is not None:
        min_cos = np.cos(np.radians(MAX_ANGLE))
        relevant = [idx for idx in potentials if np.dot(normals[idx], closest_normal) >= min_cos]
        logger.debug("Detected relevant facades: %s", relevant)
        for idx in relevant:
            facades.append((walls[idx], normals[idx]))
    else:
        logger.error("No facade reaches the street")
        return None

    return discard_small_facades(facades)











#Testing
if __name__ == "__main__":
    STREET_NAME = "Nad Kostelem"      

    found = STREETS[STREETS[NAME_COLUMN].str.contains(STREET_NAME, case=False, na=False)]
    print(len(found), "street pieces found")   
    street = found.geometry.union_all()

    model_file = r"D:\FloorEstimation\Budovy_3D\Prah_7-4.gml"
    target_id = "_165873"

    tree = load_gml(model_file)

    building = tree.xpath("//bldg:Building[@gml:id=$id]", namespaces=NS, id=target_id)[0]
    walls = surfaces(building, "WallSurface")
    roofs = surfaces(building, "RoofSurface")

    print(walls)

    all_points = np.array([p for wall in walls for p in wall])
    building_center = all_points.mean(axis=0)[:2]

    normals = []
    potentials = []
    closest = MAX_DISTANCE_TO_STREET
    closest_normal = None
    for idx, wall in enumerate(walls):
        normals.append(facade_normal(wall))
        dist = distance_to_street(wall, normals[-1], building_center, street)
        if dist:
            if dist < closest:
                closest = dist
                closest_normal = normals[-1]
            print(wall, dist)
            potentials.append(idx)



    print("----------------------")


    if closest_normal is not None:
        min_cos = np.cos(np.radians(MAX_ANGLE))
        relevant = [idx for idx in potentials if np.dot(normals[idx], closest_normal) >= min_cos]
        print("Detected relevant facades:", relevant)
        for idx in relevant:
            print(walls[idx], normals[idx])
    else:
        print("No facade reaches the street")


