import cv2
import time
import numpy as np
import onnxruntime as ort
import config as cf

def angle_interpolate(Q0_angle, target_pos, left = True):
    angle = int(Q0_angle - cf.app_configs["scoring"]["angle_interpolation"]*(target_pos-8.5)) if left else int(Q0_angle + cf.app_configs["scoring"]["angle_interpolation"]*(target_pos-8.5))
    return angle

def shoot_offset_calculate(aperture):
    offset = cf.app_configs["scoring"]["offset_distance"]
    return offset * aperture

def letterbox(im, new_shape=(640, 640), color=(114, 114, 114)):
    shape = im.shape[:2]  # current shape [height, width]
    r = min(new_shape[0] / shape[0], new_shape[1] / shape[1])
    new_unpad = int(round(shape[1] * r)), int(round(shape[0] * r))
    dw, dh = new_shape[1] - new_unpad[0], new_shape[0] - new_unpad[1]
    dw /= 2  # divide padding into 2 sides
    dh /= 2

    if shape[::-1] != new_unpad:
        im = cv2.resize(im, new_unpad, interpolation=cv2.INTER_LINEAR)
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    im = cv2.copyMakeBorder(im, top, bottom, left, right, cv2.BORDER_CONSTANT, value=color)
    return im, r, dw, dh

def preprocess(image, input_size=(640, 640)):
    img_letterbox, r, dw, dh = letterbox(image, input_size, color=(0, 0, 0))
    img = cv2.cvtColor(img_letterbox, cv2.COLOR_BGR2RGB)
    img = img.astype(np.float32) / 255.0
    img = np.transpose(img, (2, 0, 1))  # HWC -> CHW
    img = np.expand_dims(img, axis=0)  # NCHW
    return img, r, dw, dh, image.shape[:2]


def postprocess(outputs, r, dw, dh, conf_thres=0.4):
    results = []
    predictions = outputs[0][0]   # (6, 8400)
    predictions = predictions.T   # -> (8400, 6)
    for pred in predictions:
        cx, cy, w, h = pred[0:4]
        class_scores = pred[4:7]
        conf = np.max(class_scores)
        class_id = np.argmax(class_scores)

        if conf < conf_thres:
            continue
        # convert cx, cy, w, h -> x1,y1,x2,y2
        x1 = int((cx - w/2 - dw) / r)
        y1 = int((cy - h/2 - dh) / r)
        x2 = int((cx + w/2 - dw) / r)
        y2 = int((cy + h/2 - dh) / r)
        results.append((x1, y1, x2, y2, conf, class_id))
    return results


def inference(session, image):
    input_tensor, r, dw, dh, orig_shape = preprocess(image)
    input_name = session.get_inputs()[0].name
    outputs = session.run(None, {input_name: input_tensor})
    results = postprocess(outputs, r, dw, dh)
    center = get_center(results)
    return center

def get_center(results):
    for object in results:
        x1, y1, x2, y2, conf, cls = object[:6]
        if cls == 0:
            center = (int(0.7*x1 + 0.3*x2), (y1 + y2) // 2)
            print("class: 0 ", " New bbox:", x1, y1, x2, y2)
            return center, object[:4]
        
    for object in results:
        x1, y1, x2, y2, conf, cls = object[:6]
        if cls == 1:
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            h = y2 - y1
            center = (cx, int(cy+1.2*h))
            print("class: 1 ", " New bbox:", x1, y1, x2, y2)
            return center, object[:4]
    return None, None


if __name__ == "__main__":
    class_names = ["flighter", "sign"]
    ort_session = ort.InferenceSession("best.onnx")
    cap = cv2.VideoCapture(1)
    while True:
        ret, frame = cap.read()
        # print(frame.shape)
        if not ret:
            break
        center, bbox = inference(ort_session, frame)
        if center is not None:
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
            cv2.circle(frame, center, 5, (0, 0, 255), -1)
        cv2.imshow("Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cv2.destroyAllWindows()
    cap.release()
