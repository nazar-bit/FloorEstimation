import cv2
import numpy as np

from scew import s   # px/metre ratio


def unite_facades(skewed_imgs, facades, gen_img_name=None):
    n = np.asarray(facades[0][1], dtype=float)[:2]
    n /= np.linalg.norm(n)
    right = np.array([-n[1], n[0]])     

    boxes = []
    for wall, _ in facades:
        pts = np.asarray(wall, dtype=float)
        along = pts[:, :2] @ right
        boxes.append((along.min(), along.max(), pts[:, 2].max(), pts[:, :2].mean(axis=0) @ n))
    boxes = np.array(boxes)

    left0 = boxes[:, 0].min()
    top0 = boxes[:, 2].max()
    bottom0 = min(np.asarray(wall, dtype=float)[:, 2].min() for wall, _ in facades)
    canvas = np.zeros((int(round((top0 - bottom0) * s)), int(round((boxes[:, 1].max() - left0) * s)), 3), np.uint8)

    for i in np.argsort(boxes[:, 3]):
        img = skewed_imgs[i]
        x = int(round((boxes[i, 0] - left0) * s))
        y = int(round((top0 - boxes[i, 2]) * s))
        h = min(img.shape[0], canvas.shape[0] - y)
        w = min(img.shape[1], canvas.shape[1] - x)
        canvas[y:y + h, x:x + w] = img[:h, :w]

    if gen_img_name is not None:
        cv2.imwrite(gen_img_name, canvas)
    return canvas










#TESTING
if __name__ == "__main__":
    from find_relevant_facades import find_relevant_facades

    facades = find_relevant_facades("Nad Kostelem", r"D:\FloorEstimation\Budovy_3D\Prah_7-4.gml", "_165873")
    imgs = [cv2.imread(f"skewed{i + 1}.jpg") for i in range(len(facades))]     # made by estimate_floors
    unite_facades(imgs, facades, gen_img_name="united.jpg")
