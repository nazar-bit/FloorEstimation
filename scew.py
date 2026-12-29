import cv2
import numpy as np

s = 13.5    #metre/px ratio

# Returns scewed and cropped image
def scew(img, W, H, facade_coords, gen_img_name=None): #Real life Width(metres), Height(metres)
    
    #In image facade coordinates
    u1, v1 = facade_coords[0, :]
    u2, v2 = facade_coords[1, :]
    u3, v3 = facade_coords[2, :]
    u4, v4 = facade_coords[3, :]

    #Exprected facade corner coordinates
    u1_, v1_ = 0, 0
    u2_, v2_ = W*s, 0
    u3_, v3_ = W*s, H*s 
    u4_, v4_ = 0, H*s

    #Calculation of skewing matrix
    A = np.array(
        [
            [u1, v1, 1, 0, 0, 0, -u1*u1_, -v1*u1_],
            [0, 0, 0, u1, v1, 1, -u1*v1_, -v1*v1_],
            [u2, v2, 1, 0, 0, 0, -u2*u2_, -v2*u2_],
            [0, 0, 0, u2, v2, 1, -u2*v2_, -v2*v2_],
            [u3, v3, 1, 0, 0, 0, -u3*u3_, -v3*u3_],
            [0, 0, 0, u3, v3, 1, -u3*v3_, -v3*v3_],
            [u4, v4, 1, 0, 0, 0, -u4*u4_, -v4*u4_],
            [0, 0, 0, u4, v4, 1, -u4*v4_, -v4*v4_]
        ]
    )

    d = np.array(
        [u1_, v1_, u2_, v2_, u3_, v3_, u4_, v4_]
    )

    h = np.linalg.solve(A, d)
    h = np.append(h, [1])

    #Application of skewing matrix
    M = h.reshape(3, 3)
    dst_width = int(W * s)
    dst_height = int(H * s)

    skewed_img = cv2.warpPerspective(img, M, (dst_width, dst_height))
    if gen_img_name is not None:
        cv2.imwrite(gen_img_name, skewed_img)

    return skewed_img





#Testing
if __name__ == "__main__":
    img = cv2.imread(r"D:\FloorEstimation\sikme_snimky\SLS\uzemi01\skupina01\23PHJCC_050_074954_073_Forward - Copy.jpg")
    scew(img, 8.232521363413884, 29.804000000000002, 
         np.array([[11414,  5067], [11545,  5095], [11506,  5438,], [11376,  5410]]),
         gen_img_name="skewed3.jpg")
    
#     #Real life Width(metres), Height(metres)
#     W = 24.912
#     H = 29.804

#     #In image facade coordinates
#     u1, v1 = 218, 421
#     u2, v2 = 641, 505
#     u3, v3 = 599, 853
#     u4, v4 = 181, 760

#     #Exprected facade corner coordinates
#     u1_, v1_ = 0, 0
#     u2_, v2_ = W*s, 0
#     u3_, v3_ = W*s, H*s 
#     u4_, v4_ = 0, H*s

#     #Calculation of skewing matrix
#     A = np.array(
#         [
#             [u1, v1, 1, 0, 0, 0, -u1*u1_, -v1*u1_],
#             [0, 0, 0, u1, v1, 1, -u1*v1_, -v1*v1_],
#             [u2, v2, 1, 0, 0, 0, -u2*u2_, -v2*u2_],
#             [0, 0, 0, u2, v2, 1, -u2*v2_, -v2*v2_],
#             [u3, v3, 1, 0, 0, 0, -u3*u3_, -v3*u3_],
#             [0, 0, 0, u3, v3, 1, -u3*v3_, -v3*v3_],
#             [u4, v4, 1, 0, 0, 0, -u4*u4_, -v4*u4_],
#             [0, 0, 0, u4, v4, 1, -u4*v4_, -v4*v4_]
#         ]
#     )

#     d = np.array(
#         [u1_, v1_, u2_, v2_, u3_, v3_, u4_, v4_]
#     )

#     h = np.linalg.solve(A, d)
#     h = np.append(h, [1])
#     print(h)



#     #Application of skewing matrix
#     img = cv2.imread(r"D:\FloorEstimation\sikme_snimky\SLS\uzemi01\skupina01\test2.jpg")
#     rows, cols = img.shape[:2]

#     M = h.reshape(3, 3)
#     dst_width = int(W * s)
#     dst_height = int(H * s)

#     skewed_img = cv2.warpPerspective(img, M, (dst_width, dst_height))
#     cv2.imwrite("skewed_test2.jpg", skewed_img)


