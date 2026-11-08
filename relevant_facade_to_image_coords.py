import numpy as np
from pyproj import Transformer


HEADING = 83
IMAGE_WIDTH_PX = 14192
IMAGE_HEIGHT_PX = 10640
GROUND_Z = 243


def facade_direction(normal, heading=HEADING):
    h = np.radians(heading)
    forward = np.array([np.sin(h), np.cos(h)])   
    right = np.array([np.cos(h), -np.sin(h)])     

    look = -np.asarray(normal)
    along = np.dot(look, forward)
    across = np.dot(look, right)

    if abs(along) >= abs(across):
        return "Forward" if along > 0 else "Backward"
    else:
        return "Right" if across > 0 else "Left"


def R_opk(om, ph, ka):  
    Rw = np.array([[1,0,0],[0,np.cos(om),np.sin(om)],[0,-np.sin(om),np.cos(om)]])
    Rp = np.array([[np.cos(ph),0,-np.sin(ph)],[0,1,0],[np.sin(ph),0,np.cos(ph)]])
    Rk = np.array([[np.cos(ka),np.sin(ka),0],[-np.sin(ka),np.cos(ka),0],[0,0,1]])
    return Rk @ Rp @ Rw


def project(pts, O, om, ph, ka, heading, f_px, cx, cy):
    Rz = np.array([[np.cos(heading),-np.sin(heading),0],
                   [np.sin(heading), np.cos(heading),0],[0,0,1]])
    R = R_opk(om, ph, ka) @ Rz
    d = (pts - O) @ R.T                      
    u = f_px * d[:,0] / d[:,2] + cx
    v = f_px * d[:,1] / d[:,2] + cy
    return u, v, d[:,2] > 0          



if __name__ == "__main__":
    print(facade_direction([-0.92992128, -0.36775862]))

    pts = np.array( [(np.float64(-743732.421), np.float64(-1048373.846), np.float64(263.539)), (np.float64(-743732.421), np.float64(-1048373.846), np.float64(243.43)), (np.float64(-743725.45), np.float64(-1048391.473), np.float64(243.43)), (np.float64(-743725.45), np.float64(-1048391.473), np.float64(263.539))] )
    
    f_px = 1.0 * IMAGE_WIDTH_PX
    H = f_px * 608 / IMAGE_HEIGHT_PX
    t = Transformer.from_crs("EPSG:4326", "EPSG:5514", always_xy=True)
    Xo, Yo = t.transform(14.416975, 50.03631)     
    O = np.array([Xo, Yo, GROUND_Z + H])

    u, v, in_front = project(
    pts, O,
    om=np.radians(225), ph=0, ka=0,  
    heading=np.radians(90),
    f_px=f_px, cx=IMAGE_WIDTH_PX/2, cy=IMAGE_HEIGHT_PX/2)

    print(u, v, in_front)
