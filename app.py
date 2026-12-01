
from pathlib import Path
from threading import Lock
import time

import cv2 as cv

from flask import (
    Flask,
    Response,
    jsonify,
    send_from_directory,
    abort
)


# ========================================
# BACKEND CONFIGURATION
# ========================================

ROOT = Path(__file__).resolve().parent

app = Flask(__name__, static_folder=None)

CAMERA_INDEX = 0

camera_lock = Lock()

AUDIO_EXTENSIONS = {
    '.mp3',
    '.wav',
    '.ogg',
    '.m4a',
    '.flac',
    '.aac',
    '.opus',
    '.webm'
}


# ========================================
# OPENCV FACE DETECTION
# ========================================

cascade_path = ROOT / 'haarcascade_frontalface_alt.xml'

# Use OpenCV's built-in copy if the XML file is missing.

if not cascade_path.is_file():

    cascade_path = (
        Path(cv.data.haarcascades)
        / 'haarcascade_frontalface_alt.xml'
    )

face_cascade = cv.CascadeClassifier(str(cascade_path))


# ========================================
# SERVING THE HOMEPAGE
# ========================================

@app.get('/')
def home():

    return send_from_directory(ROOT, 'index.html')


# ========================================
# SERVING WEBSITE FILES
# ========================================

@app.get('/<page>')
def page_file(page):

    allowed = {
        'index.html',
        'contact.html',
        'run.html',
        'styles.css',
        'script.js',
        'run.css',
        'run.js'
    }

    if page not in allowed:
        abort(404)

    return send_from_directory(ROOT, page)


# ========================================
# SERVING IMAGES AND ARTWORK
# ========================================

@app.get('/assets/<path:filename>')
def asset(filename):

    return send_from_directory(
        ROOT / 'assets',
        filename
    )


# ========================================
# GETTING THE SONG LIST
# ========================================

@app.get('/api/songs')
def songs():

    folder = ROOT / 'songs'

    folder.mkdir(exist_ok=True)

    tracks = []

    for path in sorted(
        folder.iterdir(),
        key=lambda p: p.name.casefold()
    ):

        if (
            path.is_file()
            and path.suffix.lower() in AUDIO_EXTENSIONS
        ):

            artist, sep, title = path.stem.partition(' - ')

            tracks.append({
                'file': path.name,

                'title': title if sep else path.stem,

                'artist': artist if sep else 'Local audio'
            })

    return jsonify(tracks)


# ========================================
# DELIVERING AUDIO FILES
# ========================================

@app.get('/songs/<path:filename>')
def song_file(filename):

    if Path(filename).suffix.lower() not in AUDIO_EXTENSIONS:
        abort(404)

    return send_from_directory(
        ROOT / 'songs',
        filename
    )


# ========================================
# OPENCV CAMERA STREAM
# ========================================

def generate_frames(capture):

    # Camera preview only.
    # No serial or physical hardware commands.

    try:

        while True:

            ret, frame = capture.read()

            if not ret:
                break

            gray = cv.cvtColor(
                frame,
                cv.COLOR_BGR2GRAY
            )

            faces = face_cascade.detectMultiScale(
                gray,
                1.3,
                5
            )

            for x, y, w, h in faces:

                cv.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (255, 255, 0),
                    3
                )


            # Convert the OpenCV frame to a JPEG image

            ok, jpeg = cv.imencode('.jpg', frame)

            if ok:

                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n'
                    + jpeg.tobytes()
                    + b'\r\n'
                )

            time.sleep(0.03)

    finally:

        capture.release()

        camera_lock.release()


# ========================================
# CAMERA FEED URL
# ========================================

@app.get('/video_feed')
def video_feed():

    if face_cascade.empty():

        return 'Could not load face detection cascade.', 500


    # Allow a previous stream time to disconnect.

    if not camera_lock.acquire(timeout=2):

        return 'Camera is already in use.', 409

    try:

        capture = cv.VideoCapture(CAMERA_INDEX)

    except Exception:

        camera_lock.release()

        return 'Camera could not be opened.', 503


    if not capture.isOpened():

        capture.release()

        camera_lock.release()

        return 'Camera could not be opened.', 503


    return Response(

        generate_frames(capture),

        mimetype='multipart/x-mixed-replace; boundary=frame',

        headers={'Cache-Control': 'no-store'}

    )


# ========================================
# START THE FLASK SERVER
# ========================================

if __name__ == '__main__':

    app.run(
        host='127.0.0.1',
        port=5000,
        debug=False,
        threaded=True
    )
