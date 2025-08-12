# import cv2
# import torch

# class VideoCamera:
#     def __init__(self):
#         print("[INFO] Loading YOLOv5...")
#         self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', trust_repo=True)
#         self.model.eval()
#         self.video = cv2.VideoCapture("rtsp://admin:admin@123@192.168.100.11:554/0")

#     def get_frame(self):
#         success, frame = self.video.read()
#         if not success or frame is None:
#             return None

#         results = self.model(frame)
#         annotated = results.render()[0]

#         for det in results.xyxy[0]:
#             cls_id = int(det[5])
#             conf = float(det[4])
#             if conf > 0.5:
#                 label = self.model.names[cls_id]
#                 print(f"[ALERT] {label} detected ({conf:.2f})")

#         ret, jpeg = cv2.imencode('.jpg', annotated)
#         return jpeg.tobytes() if ret else None

#     def __del__(self):
#         print("[INFO] Releasing video stream...")
#         if self.video.isOpened():
#             self.video.release()














# import cv2
# import torch
# import os
# import numpy as np
# import threading
# import time
# from datetime import datetime
# from pymongo import MongoClient

# class VideoCamera:
#     def __init__(self, socketio=None):
#         print("[INFO] Loading YOLOv5...")
#         self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', trust_repo=True)
#         self.model.eval()
#         self.video = cv2.VideoCapture("rtsp://admin:admin@123@192.168.100.11:554/0")

#         self.SAVE_PATH = "public/images"
#         os.makedirs(self.SAVE_PATH, exist_ok=True)

#         self.mongo_client = MongoClient("mongodb://localhost:27017/")
#         self.db = self.mongo_client["intrusion_db"]
#         self.collection = self.db["detections"]

#         self.frame_count = 0
#         self.roi_coords = (50, 100, 700, 500)
#         self.socketio = socketio

#     def handle_detection_async(self, full_frame, x1, y1, x2, y2, label, conf):
#         def worker():
#             timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#             filename = f"{label}_{timestamp}.jpg"
#             filepath = os.path.join(self.SAVE_PATH, filename)

#             # Annotate and save frame
#             annotated_frame = full_frame.copy()
#             cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
#             cv2.putText(annotated_frame, f"{label} {conf:.2f}", (x1, y1 - 10),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
#             cv2.imwrite(filepath, annotated_frame)

#             description = "⚠️ Detected a person. Description generation service unavailable."

#             record = {
#                 "label": label,
#                 "confidence": float(conf),
#                 "timestamp": timestamp,
#                 "image": f"/images/{filename}",
#                 "msg": description
#             }

#             # Save to MongoDB
#             insert_result = self.collection.insert_one(record)

#             # Remove _id before emitting
#             record.pop("_id", None)

#             print(f"[INFO] Detection saved and emitted: {record}")

#             if self.socketio:
#                 self.socketio.emit('new_detection', record)

#         threading.Thread(target=worker, daemon=True).start()

#     def person_inside_roi(self, x1, y1, x2, y2):
#         roi_x1, roi_y1, roi_x2, roi_y2 = self.roi_coords
#         cx = (x1 + x2) // 2
#         cy = (y1 + y2) // 2
#         return (roi_x1 <= cx <= roi_x2) and (roi_y1 <= cy <= roi_y2)

#     def get_frame(self):
#         success, frame = self.video.read()
#         if not success or frame is None:
#             return None

#         annotated = frame.copy()
#         roi_x1, roi_y1, roi_x2, roi_y2 = self.roi_coords
#         cv2.rectangle(annotated, (roi_x1, roi_y1), (roi_x2, roi_y2), (0, 255, 255), 2)
#         cv2.putText(annotated, "ROI Area", (roi_x1, roi_y1 - 10),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

#         if self.frame_count % 10 == 0:
#             results = self.model(frame)
#             detections = results.xyxy[0]

#             for det in detections:
#                 cls_id = int(det[5])
#                 conf = float(det[4])
#                 if conf > 0.5:
#                     label = self.model.names[cls_id]
#                     x1, y1, x2, y2 = map(int, det[:4])

#                     if label == "person" and self.person_inside_roi(x1, y1, x2, y2):
#                         print(f"[ALERT] {label} in ROI ({conf:.2f})")
#                         self.handle_detection_async(frame, x1, y1, x2, y2, label, conf)

#             annotated = results.render()[0]

#         self.frame_count += 1
#         ret, jpeg = cv2.imencode('.jpg', annotated)
#         return jpeg.tobytes() if ret else None

#     def __del__(self):
#         print("[INFO] Releasing video stream...")
#         if self.video.isOpened():
#             self.video.release()










import cv2
import torch
import os
import numpy as np
import threading
import time
import json
from datetime import datetime
from pymongo import MongoClient
import base64
import requests

class VideoCamera:
    def __init__(self, socketio=None):
        print("[INFO] Loading YOLOv5...")
        self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', trust_repo=True)
        self.model.eval()
        self.video = cv2.VideoCapture("rtsp://admin:admin@123@192.168.100.11:554/0")

        self.SAVE_PATH = "public/images"
        os.makedirs(self.SAVE_PATH, exist_ok=True)

        self.mongo_client = MongoClient("mongodb://localhost:27017/")
        self.db = self.mongo_client["intrusion_db"]
        self.collection = self.db["detections"]

        self.frame_count = 0
        self.roi_coords = (50, 100, 700, 500)
        self.socketio = socketio

    def handle_detection_async(self, full_frame, x1, y1, x2, y2, label, conf):
        def worker():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{label}_{timestamp}.jpg"
            filepath = os.path.join(self.SAVE_PATH, filename)

            # Annotate and save frame
            annotated_frame = full_frame.copy()
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(annotated_frame, f"{label} {conf:.2f}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
            cv2.imwrite(filepath, annotated_frame)

            # Generate description using Ollama
            try:
                with open(filepath, "rb") as img_file:
                    img_base64 = base64.b64encode(img_file.read()).decode('utf-8')

                ollama_response = requests.post(
                    "http://localhost:11434/api/generate",
                    json={
                        "model": "llava",
                        "prompt": "Describe the image briefly",
                        "images": [img_base64]
                    },
                    timeout=60,
                    stream=True  # Enable streaming mode
                )

                if ollama_response.ok:
                    description_parts = []
                    for line in ollama_response.iter_lines():
                        if line:
                            try:
                                line_data = json.loads(line.decode("utf-8"))
                                chunk = line_data.get("response", "")
                                description_parts.append(chunk)
                            except Exception as e:
                                print("[ERROR] Failed to parse streaming line:", e)

                    description = "".join(description_parts).strip() or "⚠️ Description not available."
                else:
                    print("[ERROR] Ollama API failed:", ollama_response.status_code, ollama_response.text)
                    description = "⚠️ Description service failed."

            except Exception as e:
                print("[ERROR] Exception during Ollama API call:", str(e))
                description = "⚠️ Could not generate description."

            # Save to MongoDB
            record = {
                "label": label,
                "confidence": float(conf),
                "timestamp": timestamp,
                "image": f"/images/{filename}",
                "msg": description
            }

            insert_result = self.collection.insert_one(record)
            record.pop("_id", None)

            print(f"[INFO] Detection saved and emitted: {record}")

            if self.socketio:
                self.socketio.emit('new_detection', record)

        threading.Thread(target=worker, daemon=True).start()

    def person_inside_roi(self, x1, y1, x2, y2):
        roi_x1, roi_y1, roi_x2, roi_y2 = self.roi_coords
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2
        return (roi_x1 <= cx <= roi_x2) and (roi_y1 <= cy <= roi_y2)

    def get_frame(self):
        success, frame = self.video.read()
        if not success or frame is None:
            return None

        annotated = frame.copy()
        roi_x1, roi_y1, roi_x2, roi_y2 = self.roi_coords
        cv2.rectangle(annotated, (roi_x1, roi_y1), (roi_x2, roi_y2), (0, 255, 255), 2)
        cv2.putText(annotated, "ROI Area", (roi_x1, roi_y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        if self.frame_count % 10 == 0:
            results = self.model(frame)
            detections = results.xyxy[0]

            for det in detections:
                cls_id = int(det[5])
                conf = float(det[4])
                if conf > 0.5:
                    label = self.model.names[cls_id]
                    x1, y1, x2, y2 = map(int, det[:4])

                    if label == "person" and self.person_inside_roi(x1, y1, x2, y2):
                        print(f"[ALERT] {label} in ROI ({conf:.2f})")
                        self.handle_detection_async(frame, x1, y1, x2, y2, label, conf)

            annotated = results.render()[0]

        self.frame_count += 1
        ret, jpeg = cv2.imencode('.jpg', annotated)
        return jpeg.tobytes() if ret else None

    def __del__(self):
        print("[INFO] Releasing video stream...")
        if self.video.isOpened():
            self.video.release()
