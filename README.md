# Local face attendance system

A local Streamlit app for member enrollment, face verification, attendance check-ins, and leave tracking.

## Requirements

- Python 3.10 or later
- A Windows, macOS, or Linux computer
- A camera for member enrollment and face verification

The app is not supported as an iOS/iPadOS host. It requires desktop Python packages, including OpenCV contrib. The app binds to `127.0.0.1`, so another device such as an iPhone cannot access it over the network. Do not expose it to a network: it has no user authentication and handles sensitive face data.

## Install and run

Run these commands from the project directory. They create a virtual environment, install dependencies, and start the app on `http://127.0.0.1:8501`.

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux terminal

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Stop the server with `Ctrl+C` in the terminal.

## Using the app

1. Open **Members** and choose **Add member**.
2. Obtain the member's consent, enter their name, and provide 3–10 clear, varied images. Each image must contain exactly one visible face. You can upload images or combine uploads with a camera capture.
3. Use **Verify member** to check a captured face. Verification images are not saved.
4. Open **Mark attendance**, capture the person's face, confirm the possible match in person, then select **Confirm and mark present**. A member can be marked once per day.
5. In **Records and leaves**, review attendance dates and check-in times, submit leave requests, and approve or reject pending requests.
6. To remove someone and their data, choose **Remove member** and confirm. This deletes their stored face samples, attendance history, and leave requests.

Face matching uses a basic LBPH model. It has no liveness detection and can make mistakes; it is not proof of identity. Confirm identity in person and do not rely on a face match alone for consequential decisions.

## Local data and Git

By default, the app stores its SQLite database, face samples, and trained model under `data/`. The existing prototype data in `dataset/`, `trainer/`, `images/`, and `attendance/` is also excluded from Git and is not automatically imported into the app. `.gitignore` also excludes `*.bat` and the unused `lesson*.py` learning scripts. These files remain in the project; they are simply not included in normal Git staging.

Before pushing, check `git status --ignored` and confirm local data folders are ignored. `.gitignore` does not untrack files already committed. If sensitive data was committed previously, remove it from Git history before publishing.

To store app data outside the project folder, set `FACE_ATTENDANCE_DATA_DIR` before starting the app:

```powershell
$env:FACE_ATTENDANCE_DATA_DIR = "$env:LOCALAPPDATA\FaceAttendanceData"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

```bash
export FACE_ATTENDANCE_DATA_DIR="$HOME/.local/share/FaceAttendanceData"
python -m streamlit run app.py
```

The `capture_faces.py` and `recognize_face.py` scripts are compatibility launchers for the app. `train_model.py` rebuilds the model from members enrolled in the app.
