# Auto Passport Photo Maker

Minimal setup instructions for macOS (zsh).

Dependencies

- Python 3.11+ (you have 3.13)
- pip

Install dependencies into the same Python used to run the script. Replace /usr/local/bin/python3 with your Python if different.

```bash
/usr/local/bin/python3 -m pip install --upgrade pip
/usr/local/bin/python3 -m pip install rembg onnxruntime opencv-python pillow pyqt5
```

Run

```bash
/usr/local/bin/python3 passport_photo_auto.py
```

Notes

- Camera access may require macOS permissions.
- If `rembg` needs additional model files or GPU support, consult rembg docs.
