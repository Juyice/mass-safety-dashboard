from flask import Flask, request
app = Flask(__name__)

gaze_log = []

@app.route('/log_gaze', methods=['POST'])
def log_gaze():
    data = request.json
    gaze_log.append(data)
    return {"status": "ok"}

if __name__ == '__main__':
    app.run(port=5000)