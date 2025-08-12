# from flask import Flask, render_template, Response, jsonify
# from flask_socketio import SocketIO
# from camera import VideoCamera
# from pymongo import MongoClient

# app = Flask(__name__)
# socketio = SocketIO(app)
# camera = VideoCamera(socketio)

# # MongoDB setup
# mongo_client = MongoClient("mongodb://localhost:27017/")
# db = mongo_client["intrusion_db"]
# collection = db["detections"]

# @app.route('/')
# def index():
#     return render_template('index.html')

# def gen(camera):
#     while True:
#         frame = camera.get_frame()
#         if frame is None:
#             continue
#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')

# @app.route('/video_feed')
# def video_feed():
#     return Response(gen(camera),
#                     mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_detections')
# def get_detections():
#     data = list(collection.find().sort("timestamp", -1).limit(20))
#     for item in data:
#         item["_id"] = str(item["_id"])
#     return jsonify(data)

# if __name__ == '__main__':
#     try:
#         socketio.run(app, host='0.0.0.0', port=5000)
#     except KeyboardInterrupt:
#         print("\n[INFO] Shutting down gracefully...")
#         del camera

import eventlet
eventlet.monkey_patch()
from flask import Flask, render_template, Response, jsonify
from flask_socketio import SocketIO
from camera import VideoCamera
from pymongo import MongoClient

app = Flask(__name__, static_url_path='/images', static_folder='public/images')
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")
camera = VideoCamera(socketio=socketio)

# MongoDB Setup
client = MongoClient("mongodb://localhost:27017/")
db = client["intrusion_db"]
collection = db["detections"]

@app.route('/')
def index():
    return render_template('index.html')  # index.html must call both /video_feed and /detections

@app.route('/video_feed')
def video_feed():
    def gen(camera):
        while True:
            frame = camera.get_frame()
            if frame:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')
    return Response(gen(camera), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/detections')
def get_detections():
    docs = collection.find().sort("timestamp", -1).limit(20)
    data = []
    for doc in docs:
        data.append({
            "label": doc.get("label", ""),
            "confidence": doc.get("confidence", 0),
            "timestamp": doc.get("timestamp", ""),
            "image": doc.get("image", ""),  # like /images/person_XXXX.jpg
            "msg": doc.get("msg", "No description")
        })
    return jsonify(data)

# if __name__ == '__main__':
#     app.run(debug=True)

if __name__ == '__main__':
    socketio.run(app, debug=True)