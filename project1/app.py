from flask import Flask, render_template, request, send_file, redirect, url_for, flash
import os
import uuid
import threading
import time
import yt_dlp
import shutil

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Safe downloads folder
DOWNLOAD_FOLDER = os.path.join(os.getcwd(), "downloads")
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def auto_delete(filepath, delay=60):
    """Delete file after delay seconds."""
    time.sleep(delay)
    if os.path.exists(filepath):
        os.remove(filepath)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        url = request.form.get("url")
        req_format = request.form.get("format")
        resolution = request.form.get("resolution", "720p")
        temp_id = str(uuid.uuid4())
        outtmpl = os.path.join(DOWNLOAD_FOLDER, f"{temp_id}.%(ext)s")

        # Map resolution to height
        height_map = {
            "480p": "480",
            "720p": "720",
            "1080p": "1080",
            "1440p": "1440",
            "2160p": "2160"
        }
        height = height_map.get(resolution, "720")

        ydl_opts = {
            "outtmpl": outtmpl,
            "quiet": True
        }

        if req_format == "mp3":
            ydl_opts.update({
                "format": "bestaudio/best",
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }]
            })
        elif req_format == "mp4":
            ydl_opts["format"] = f"bestvideo[height<={height}]+bestaudio/best"

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(url, download=True)

                if req_format == "mp3":
                    # Audio-only MP3 file path
                    final_file = os.path.join(DOWNLOAD_FOLDER, f"{temp_id}.mp3")
                else:
                    # Use original extension from downloaded file
                    downloaded_file = ydl.prepare_filename(info_dict)
                    ext = os.path.splitext(downloaded_file)[1]
                    final_file = os.path.join(DOWNLOAD_FOLDER, f"{temp_id}{ext}")
                    shutil.move(downloaded_file, final_file)

            if not os.path.exists(final_file):
                flash("Error: Final file not found after processing!")
                return redirect(url_for("index"))

            threading.Thread(target=auto_delete, args=(final_file,)).start()
            return send_file(final_file, as_attachment=True)

        except Exception as e:
            flash(f"Download failed! Reason: {e}")
            return redirect(url_for("index"))

    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)