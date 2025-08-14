import os
import tempfile
import subprocess
from flask import Flask, render_template, request, send_file, flash, redirect, url_for
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}
MAX_MB = 200
MAX_CONTENT_LENGTH = MAX_MB * 1024 * 1024

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

app = Flask(__name__)
app.secret_key = "change-me"
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", max_mb=MAX_MB, allowed=", ".join(sorted(ALLOWED_EXTENSIONS)))

@app.route("/convert", methods=["POST"])
def convert():
    if "video" not in request.files:
        flash("No file part in the request")
        return redirect(url_for("index"))

    file = request.files["video"]
    target_format = request.form.get("format", "mp4").lower()

    if file.filename == "":
        flash("No selected file")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash("File type not allowed")
        return redirect(url_for("index"))

    if target_format not in ALLOWED_EXTENSIONS:
        flash("Target format not supported")
        return redirect(url_for("index"))

    with tempfile.TemporaryDirectory() as tmpdir:
        in_name = secure_filename(file.filename)
        in_path = os.path.join(tmpdir, in_name)
        file.save(in_path)

        base_name = os.path.splitext(in_name)[0]
        out_path = os.path.join(tmpdir, f"{base_name}.{target_format}")

        cmd = ["ffmpeg", "-y", "-i", in_path, out_path]
        try:
            subprocess.run(cmd, capture_output=True, text=True, check=True)
        except subprocess.CalledProcessError as e:
            print("FFmpeg failed:", e.stderr[:5000])
            flash("Conversion failed. Please try a different file or format.")
            return redirect(url_for("index"))

        return send_file(out_path, as_attachment=True, download_name=os.path.basename(out_path))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
