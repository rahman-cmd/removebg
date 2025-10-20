import sys
import os
import json
import cv2
import numpy as np
from rembg import remove
from PIL import Image
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFileDialog, QMessageBox, QMenuBar, QAction, QShortcut, QSizePolicy,
    QDialog, QGridLayout, QScrollArea, QFrame, QCheckBox, QButtonGroup, QRadioButton, QSpacerItem, QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QPixmap, QImage, QKeySequence, QColor
from PyQt5.QtCore import Qt, QTimer


class PassportPhotoApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Auto Passport Photo Maker")
        self.setMinimumSize(560, 720)
        self.resize(940, 720)
        self.image_path = None
        self.is_fullscreen = False

        # Modern, clean stylesheet (pixel-perfect to screenshot)
        self.setStyleSheet(
            """
            QWidget { background: #edf2f6; }
            QFrame#headerBar { background: #ffffff; border-radius: 24px; }
            QFrame#panel { background: #ffffff; border-radius: 24px; }
            QLabel#headerTitle { font-size: 18px; font-weight: 600; color: #1f2937; }
            QPushButton#pill, QPushButton#pillActive { font-size: 15px; padding: 14px; border-radius: 24px; text-align: left; }
            QPushButton#pill { background: #eef2f7; color: #0f172a; }
            QPushButton#pill:hover { background: #e2e8f0; }
            QPushButton#pillActive { color: #ffffff; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #00C6FF, stop:1 #0078FF); }
            QCheckBox#lightToggle::indicator { width: 38px; height: 20px; border-radius: 10px; background: #e5e7eb; border: 1px solid #d1d5db; }
            QCheckBox#lightToggle::indicator:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #00C6FF, stop:1 #0078FF); border-color: transparent; }
            QLabel#statusbar { background:#ffffff; border-radius:24px; padding:12px 20px; color:#334155; }
            """
        )

        main = QVBoxLayout()

        # Header bar (matches screenshot style)
        header = QFrame()
        header.setObjectName("headerBar")
        header.setFixedHeight(64)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 10, 16, 10)
        header_layout.setSpacing(12)
        title = QLabel("Passport Photo Studio")
        title.setObjectName("headerTitle")
        title.setAlignment(Qt.AlignLeft)
        header_layout.addWidget(title)
        header_layout.addStretch(1)
        sun = QLabel("☀️")
        sun.setStyleSheet("font-size:16px; color:#9aa1a9;")
        toggle = QCheckBox()
        toggle.setObjectName("lightToggle")
        toggle.setChecked(True)
        toggle.setFixedSize(40, 22)
        header_layout.addWidget(sun)
        header_layout.addWidget(toggle)
        main.addWidget(header)

        # Menubar with cross-platform compatibility
        menubar = QMenuBar(self)
        menubar.setNativeMenuBar(False)  # Ensures menubar is visible on Windows
        file_menu = menubar.addMenu("File")
        edit_menu = menubar.addMenu("Edit")
        view_menu = menubar.addMenu("View")
        help_menu = menubar.addMenu("Help")
        main.addWidget(menubar)

        # Body: three panels
        body = QGridLayout()
        body.setContentsMargins(24, 0, 24, 0)
        body.setHorizontalSpacing(24)
        body.setVerticalSpacing(0)
        main.addLayout(body)

        # Left sidebar panel
        panel_left = QFrame()
        panel_left.setObjectName("panel")
        left_layout = QVBoxLayout(panel_left)
        left_layout.setContentsMargins(22, 22, 22, 22)
        left_layout.setSpacing(16)

        # Hidden Open Photo to keep feature; not shown in UI
        self.btn_open = QPushButton("Open Photo")
        self.btn_open.setVisible(False)
        left_layout.addWidget(self.btn_open)

        self.btn_capture = QPushButton("Capture Photo")
        self.btn_capture.setObjectName("pill")
        left_layout.addWidget(self.btn_capture)

        self.btn_auto_crop = QPushButton("Auto Crop (Face Detect)")
        self.btn_auto_crop.setObjectName("pillActive")
        left_layout.addWidget(self.btn_auto_crop)

        self.btn_remove_bg = QPushButton("Remove Background")
        self.btn_remove_bg.setObjectName("pill")
        left_layout.addWidget(self.btn_remove_bg)

        self.btn_white_bg = QPushButton("Apply White Background")
        self.btn_white_bg.setObjectName("pill")
        left_layout.addWidget(self.btn_white_bg)

        self.btn_save = QPushButton("Save Final Photo")
        self.btn_save.setObjectName("pill")
        left_layout.addWidget(self.btn_save)

        # Hidden buttons preserved for shortcuts and actions
        self.btn_manual_crop = QPushButton("Manual Crop", self)
        self.btn_manual_crop.setVisible(False)
        self.btn_fullscreen = QPushButton("🖥 Full Screen", self)
        self.btn_fullscreen.setVisible(False)

        # Output size options removed as requested for a cleaner UI

        body.addWidget(panel_left, 0, 0)

        # Center preview panel
        panel_center = QFrame()
        panel_center.setObjectName("panel")
        center_layout = QVBoxLayout(panel_center)
        center_layout.setContentsMargins(22, 22, 22, 22)
        center_layout.setSpacing(8)

        preview_row = QHBoxLayout()
        preview_row.setSpacing(0)

        self.preview_before = QLabel()
        self.preview_before.setAlignment(Qt.AlignCenter)
        self.preview_before.setMinimumSize(260, 320)
        self.preview_before.setStyleSheet("background:#ffffff; border-radius:16px;")
        preview_row.addWidget(self.preview_before)

        divider = QFrame()
        divider.setFrameShape(QFrame.VLine)
        divider.setFixedWidth(2)
        divider.setStyleSheet("background:#e5e7eb;")
        preview_row.addWidget(divider)

        self.preview_after = QLabel()
        self.preview_after.setAlignment(Qt.AlignCenter)
        self.preview_after.setMinimumSize(260, 320)
        self.preview_after.setStyleSheet("background:#ffffff; border-radius:16px;")
        preview_row.addWidget(self.preview_after)

        center_layout.addLayout(preview_row)

        labels_row = QHBoxLayout()
        lbl_before = QLabel("Before")
        lbl_before.setStyleSheet("color:#64748b;")
        labels_row.addWidget(lbl_before)
        labels_row.addStretch(1)
        lbl_after = QLabel("After")
        lbl_after.setStyleSheet("color:#64748b;")
        labels_row.addWidget(lbl_after)
        center_layout.addLayout(labels_row)
        # Camera capture button (shown during live preview)
        self.btn_camera_shoot = QPushButton("Capture")
        self.btn_camera_shoot.setObjectName("printButton")
        self.btn_camera_shoot.setVisible(False)
        self.btn_camera_shoot.setToolTip("Live camera: capture current frame")
        self.btn_camera_shoot.clicked.connect(self.camera_capture_frame)
        center_layout.addWidget(self.btn_camera_shoot)

        body.addWidget(panel_center, 0, 1)

        # Right panel removed for a focused two-panel workflow

        # right panel removed

        # Bottom message bar
        self.status = QLabel("Background removed successfully.")
        self.status.setObjectName("statusbar")
        self.status.setAlignment(Qt.AlignLeft)
        main.addWidget(self.status)

        # Shadows for panels
        self._add_shadow(header)
        self._add_shadow(panel_left)
        self._add_shadow(panel_center)
        self._add_shadow(self.status)

        self.setLayout(main)

        # Camera preview state
        self.cam = None
        self.camera_timer = None

        # Connect events
        self.btn_open.clicked.connect(self.open_image)
        self.btn_capture.clicked.connect(self.capture_photo)
        self.btn_auto_crop.clicked.connect(self.auto_crop)
        self.btn_manual_crop.clicked.connect(self.manual_crop)
        self.btn_remove_bg.clicked.connect(self.remove_bg)
        self.btn_white_bg.clicked.connect(self.apply_white_bg)
        self.btn_save.clicked.connect(self.save_final_photo)
        self.btn_fullscreen.clicked.connect(self.toggle_fullscreen)

        # Active pill state on click
        self.btn_capture.clicked.connect(lambda: self.set_active_action(self.btn_capture))
        self.btn_auto_crop.clicked.connect(lambda: self.set_active_action(self.btn_auto_crop))
        self.btn_remove_bg.clicked.connect(lambda: self.set_active_action(self.btn_remove_bg))
        self.btn_white_bg.clicked.connect(lambda: self.set_active_action(self.btn_white_bg))
        self.btn_save.clicked.connect(lambda: self.set_active_action(self.btn_save))

        # Tooltips
        self.btn_open.setToolTip("Open an image from your computer")
        self.btn_capture.setToolTip("Start live camera preview; use Capture button")
        self.btn_auto_crop.setToolTip("Auto crop using face detection")
        self.btn_manual_crop.setToolTip("Manual crop by selecting ROI")
        self.btn_remove_bg.setToolTip("Remove background using AI")
        self.btn_white_bg.setToolTip("Apply clean white background")
        self.btn_save.setToolTip("Save the final processed image")
        self.btn_fullscreen.setToolTip("Toggle full-screen mode (F11)")

        # Shortcuts
        QShortcut(QKeySequence("Ctrl+O"), self).activated.connect(self.open_image)
        QShortcut(QKeySequence("Ctrl+S"), self).activated.connect(self.save_final_photo)
        QShortcut(QKeySequence("F11"), self).activated.connect(self.toggle_fullscreen)
        QShortcut(QKeySequence("Esc"), self).activated.connect(self.exit_fullscreen_if_active)

        # Menubar actions (hidden menubar but actions enabled)
        act_open = QAction("Open", self)
        act_open.setShortcut("Ctrl+O")
        act_open.triggered.connect(self.open_image)
        file_menu.addAction(act_open)

        act_save = QAction("Save Final", self)
        act_save.setShortcut("Ctrl+S")
        act_save.triggered.connect(self.save_final_photo)
        file_menu.addAction(act_save)

        act_exit = QAction("Exit", self)
        act_exit.setShortcut("Ctrl+Q")
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

        act_auto = QAction("Auto Crop", self)
        act_auto.triggered.connect(self.auto_crop)
        edit_menu.addAction(act_auto)

        act_manual = QAction("Manual Crop", self)
        act_manual.triggered.connect(self.manual_crop)
        edit_menu.addAction(act_manual)

        act_remove = QAction("Remove Background", self)
        act_remove.triggered.connect(self.remove_bg)
        edit_menu.addAction(act_remove)

        act_white = QAction("Apply White Background", self)
        act_white.triggered.connect(self.apply_white_bg)
        edit_menu.addAction(act_white)

        act_full = QAction("Toggle Full Screen", self)
        act_full.setShortcut("F11")
        act_full.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(act_full)

        act_dev = QAction("Developer Info", self)
        act_dev.triggered.connect(self.show_developer_info)
        help_menu.addAction(act_dev)

        act_about = QAction("About", self)
        act_about.triggered.connect(lambda: QMessageBox.information(self, "About", "Auto Passport Photo Maker\nMade with PyQt5, OpenCV and rembg."))
        help_menu.addAction(act_about)

        # Drag & Drop support
        self.setAcceptDrops(True)

        # Initial state
        self.update_buttons_state("empty")
        # Set initial active pill to Auto Crop
        self.set_active_action(self.btn_auto_crop)

    # State management
    def update_buttons_state(self, stage: str):
        if stage == "empty":
            self.btn_auto_crop.setEnabled(False)
            self.btn_manual_crop.setEnabled(False)
            self.btn_remove_bg.setEnabled(False)
            self.btn_white_bg.setEnabled(False)
            self.btn_save.setEnabled(False)
            self.set_status("Load or capture a photo to get started.")
        elif stage == "loaded":
            self.btn_auto_crop.setEnabled(True)
            self.btn_manual_crop.setEnabled(True)
            self.btn_remove_bg.setEnabled(False)
            self.btn_white_bg.setEnabled(False)
            self.btn_save.setEnabled(False)
            self.set_status("Image loaded. Choose Auto or Manual crop.")
        elif stage == "cropped":
            self.btn_auto_crop.setEnabled(True)
            self.btn_manual_crop.setEnabled(True)
            self.btn_remove_bg.setEnabled(True)
            self.btn_white_bg.setEnabled(False)
            self.btn_save.setEnabled(False)
            self.set_status("Cropped. Now remove background.")
        elif stage == "bg_removed":
            self.btn_remove_bg.setEnabled(True)
            self.btn_white_bg.setEnabled(True)
            self.btn_save.setEnabled(False)
            self.set_status("Background removed. Apply white background.")
        elif stage == "final":
            self.btn_white_bg.setEnabled(True)
            self.btn_save.setEnabled(True)
            self.set_status("Final image ready. Save when you’re happy.")

    def set_status(self, msg: str):
        self.status.setText(msg)

    # Shadow helper
    def _add_shadow(self, widget):
        try:
            effect = QGraphicsDropShadowEffect(self)
            effect.setBlurRadius(24)
            effect.setOffset(0, 6)
            effect.setColor(QColor(0, 0, 0, 40))
            widget.setGraphicsEffect(effect)
        except Exception:
            pass

    # Drag & Drop handlers
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith((".jpg", ".jpeg", ".png")):
                self.image_path = path
                self.show_image(path)
                self.set_active_action(self.btn_auto_crop)
                self.update_buttons_state("loaded")
                QMessageBox.information(self, "Loaded", "✅ Image loaded successfully.")
                break

    # Fullscreen handlers
    def toggle_fullscreen(self):
        if self.is_fullscreen:
            self.showNormal()
            self.is_fullscreen = False
            self.set_status("Exited full-screen mode.")
        else:
            self.showFullScreen()
            self.is_fullscreen = True
            self.set_status("Entered full-screen mode.")

    def exit_fullscreen_if_active(self):
        if self.is_fullscreen:
            self.toggle_fullscreen()

    def set_active_action(self, active_btn):
        for b in [self.btn_capture, self.btn_auto_crop, self.btn_remove_bg, self.btn_white_bg, self.btn_save]:
            b.setObjectName("pill")
            b.setStyleSheet("")
        active_btn.setObjectName("pillActive")
        active_btn.setStyleSheet("")

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Photo", "", "Images (*.jpg *.jpeg *.png)"
        )
        if path:
            self.image_path = path
            self.show_image(path)
            self.set_active_action(self.btn_auto_crop)
            self.update_buttons_state("loaded")
            QMessageBox.information(self, "Loaded", "✅ Image loaded successfully.")

    def capture_photo(self):
        # Start live camera preview in the center panel
        try:
            # Stop any existing preview
            if getattr(self, 'camera_timer', None):
                self.camera_stop_preview()
            self.cam = cv2.VideoCapture(0)
            if not self.cam or not self.cam.isOpened():
                QMessageBox.warning(self, "Error", "Camera not accessible.")
                return
            self.btn_camera_shoot.setVisible(True)
            self.set_status("লাইভ ক্যামেরা চলছে। ক্যাপচার বাটনে ক্লিক করুন।")
            self.set_active_action(self.btn_capture)
            # Timer to update frames
            self.camera_timer = QTimer(self)
            self.camera_timer.timeout.connect(self._camera_update_frame)
            self.camera_timer.start(30)  # ~33 FPS
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Camera preview failed: {e}")

    # Live camera helpers
    def _camera_update_frame(self):
        if not self.cam:
            return
        ret, frame = self.cam.read()
        if not ret:
            return
        # Convert to QImage and display on left preview
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w
        qimg = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pix = QPixmap.fromImage(qimg)
        pix_scaled = pix.scaled(self.preview_before.width(), self.preview_before.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview_before.setPixmap(pix_scaled)

    def camera_capture_frame(self):
        if not self.cam:
            QMessageBox.warning(self, "Error", "Camera not active.")
            return
        ret, frame = self.cam.read()
        if not ret:
            QMessageBox.warning(self, "Error", "Failed to read frame.")
            return
        cv2.imwrite("captured.png", frame)
        self.image_path = "captured.png"
        self.camera_stop_preview()
        self.show_image(self.image_path)
        self.set_active_action(self.btn_auto_crop)
        self.update_buttons_state("loaded")
        QMessageBox.information(self, "Captured", "✅ ফটো ক্যাপচার হয়েছে। এখন Auto Crop করুন।")

    def camera_stop_preview(self):
        try:
            if getattr(self, 'camera_timer', None):
                self.camera_timer.stop()
                self.camera_timer = None
            if getattr(self, 'cam', None):
                self.cam.release()
                self.cam = None
            self.btn_camera_shoot.setVisible(False)
        except Exception:
            pass

    def auto_crop(self):
        if not self.image_path:
            QMessageBox.warning(self, "Error", "Please load or capture a photo first.")
            return

        img = cv2.imread(self.image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Haar Cascade for face detection
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        if len(faces) == 0:
            QMessageBox.warning(self, "No Face Detected", "Couldn't find a face in the image.")
            return

        x, y, w, h = faces[0]
        margin = int(0.8 * h)
        y1 = max(0, y - margin // 2)
        y2 = min(img.shape[0], y + h + margin // 2)
        x1 = max(0, x - margin // 3)
        x2 = min(img.shape[1], x + w + margin // 3)
        cropped = img[y1:y2, x1:x2]
        cropped = cv2.resize(cropped, (400, 500))
        cv2.imwrite("cropped_auto.png", cropped)
        self.image_path = "cropped_auto.png"
        self.show_after(self.image_path)
        self.update_buttons_state("cropped")
        QMessageBox.information(self, "Done", "✅ Face auto-cropped successfully!")

    def manual_crop(self):
        if not self.image_path:
            QMessageBox.warning(self, "Error", "Please load or capture a photo first.")
            return
        img = cv2.imread(self.image_path)
        roi = cv2.selectROI(
            "Select ROI (ENTER to confirm, ESC to cancel)", img,
            fromCenter=False, showCrosshair=True
        )
        cv2.destroyAllWindows()
        x, y, w, h = roi
        if w > 0 and h > 0:
            cropped = img[y:y+h, x:x+w]
            cropped = cv2.resize(cropped, (400, 500))
            cv2.imwrite("cropped_manual.png", cropped)
            self.image_path = "cropped_manual.png"
            self.show_after(self.image_path)
            self.update_buttons_state("cropped")
            QMessageBox.information(self, "Done", "✅ Manual crop applied!")
        else:
            QMessageBox.information(self, "Cancelled", "Crop operation cancelled.")

    def remove_bg(self):
        if not self.image_path:
            QMessageBox.warning(self, "Error", "Please crop an image first.")
        try:
            input_image = Image.open(self.image_path)
            output_image = remove(input_image)
            output_image.save("removed.png")
            self.image_path = "removed.png"
            self.show_after(self.image_path)
            self.update_buttons_state("bg_removed")
            QMessageBox.information(self, "Done", "✅ Background removed!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Background remove failed: {e}")

    def apply_white_bg(self):
        if not self.image_path:
            QMessageBox.warning(self, "Error", "Please remove background first.")
            return
        img = Image.open(self.image_path).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        final = Image.alpha_composite(bg, img)
        final.convert("RGB").save("final.jpg")
        self.image_path = "final.jpg"
        self.show_after(self.image_path)
        self.update_buttons_state("final")
        QMessageBox.information(self, "Done", "✅ White background applied and final image ready.")

    def save_final_photo(self):
        if not self.image_path:
            QMessageBox.warning(self, "Error", "No final image to save.")
            return
        save_path, _ = QFileDialog.getSaveFileName(self, "Save File", "", "Images (*.jpg *.png)")
        if save_path:
            img = Image.open(self.image_path)
            img.save(save_path)
            # Cleanup other generated images in workspace
            self.cleanup_generated_images(exclude=save_path)
            self.set_status("ফাইনাল ইমেজ সেভ হয়েছে। অস্থায়ী ফাইল মুছে ফেলা হয়েছে।")
            QMessageBox.information(self, "Saved", f"✅ Image saved at:\n{save_path}\n🧹 Temporary files removed.")

    def cleanup_generated_images(self, exclude: str = None):
        # Remove generated temp outputs except the saved final path
        candidates = [
            os.path.join(os.getcwd(), "captured.png"),
            os.path.join(os.getcwd(), "cropped_auto.png"),
            os.path.join(os.getcwd(), "cropped_manual.png"),
            os.path.join(os.getcwd(), "removed.png"),
            os.path.join(os.getcwd(), "final.jpg"),
        ]
        for p in candidates:
            try:
                if exclude and os.path.abspath(p) == os.path.abspath(exclude):
                    continue
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass

    def show_image(self, path):
        pix = QPixmap(path)
        if not pix.isNull():
            before = pix.scaled(self.preview_before.width(), self.preview_before.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            after = pix.scaled(self.preview_after.width(), self.preview_after.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.preview_before.setPixmap(before)
            self.preview_after.setPixmap(after)

    def show_after(self, path):
        pix = QPixmap(path)
        if not pix.isNull():
            after = pix.scaled(self.preview_after.width(), self.preview_after.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.preview_after.setPixmap(after)

    def update_print_layout(self, path):
        pix = QPixmap(path)
        if pix.isNull():
            return
        thumb = pix.scaled(96, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        for t in self.print_thumbs:
            t.setPixmap(thumb)

    # Developer Info
    def show_developer_info(self):
        info = self._load_developer_info()

        dlg = QDialog(self)
        dlg.setWindowTitle("Developer Info")
        dlg.resize(720, 640)

        outer = QVBoxLayout(dlg)
        header = QLabel(f"👨‍💻 {info.get('name', 'Md Abdur Rahman')} — {info.get('title', 'Software Engineer')}")
        header.setStyleSheet("font-size:18px; font-weight:600; padding:6px 0;")
        outer.addWidget(header)

        # Content in scroll area
        content = QWidget()
        content_layout = QVBoxLayout(content)

        top = QHBoxLayout()
        photo_label = QLabel()
        photo_path = info.get('photo', 'rahman.jpg')
        pix = QPixmap(photo_path)
        if not pix.isNull():
            pix = pix.scaled(160, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            photo_label.setPixmap(pix)
        else:
            photo_label.setText("No photo")
        top.addWidget(photo_label)

        details = QVBoxLayout()
        def kv(label, value):
            l = QLabel(f"<b>{label}:</b> {value}")
            l.setTextFormat(Qt.RichText)
            return l
        details.addWidget(kv("Email", info.get('email', 'N/A')))
        details.addWidget(kv("Phone", info.get('phone', 'N/A')))
        details.addWidget(kv("Website", info.get('website', 'N/A')))
        details.addWidget(kv("Location", info.get('location', 'N/A')))
        details.addWidget(kv("LinkedIn", info.get('linkedin', 'N/A')))
        details.addWidget(kv("GitHub", info.get('github', 'N/A')))
        top.addLayout(details)

        content_layout.addLayout(top)

        # Skills
        skills_label = QLabel("<b>Skills</b>")
        skills_label.setTextFormat(Qt.RichText)
        content_layout.addWidget(skills_label)
        skills_html = "<ul>" + "".join([f"<li>{s}</li>" for s in info.get('skills', [])]) + "</ul>"
        skills_list = QLabel(skills_html)
        skills_list.setTextFormat(Qt.RichText)
        content_layout.addWidget(skills_list)

        # Experience
        exp_label = QLabel("<b>Experience</b>")
        exp_label.setTextFormat(Qt.RichText)
        content_layout.addWidget(exp_label)
        for exp in info.get('experience', []):
            block = QLabel(f"<b>{exp.get('title','')}</b> — {exp.get('period','')}<br/>{exp.get('summary','')}")
            block.setTextFormat(Qt.RichText)
            content_layout.addWidget(block)
            highlights = exp.get('highlights', [])
            if highlights:
                hl_html = "<ul>" + "".join([f"<li>{h}</li>" for h in highlights]) + "</ul>"
                hl_label = QLabel(hl_html)
                hl_label.setTextFormat(Qt.RichText)
                content_layout.addWidget(hl_label)

        scroll = QScrollArea()
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dlg.accept)
        outer.addWidget(close_btn)

        dlg.exec_()

    def _load_developer_info(self):
        try:
            path = os.path.join(os.path.dirname(__file__), 'developer_info.json')
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        # Fallback data
        return {
            "name": "Md Abdur Rahman",
            "title": "Software Engineer",
            "email": "N/A",
            "phone": "N/A",
            "website": "N/A",
            "location": "Bangladesh",
            "linkedin": "N/A",
            "github": "N/A",
            "photo": "rahman.jpg",
            "skills": [
                "Python (PyQt5, OpenCV, Pillow)",
                "Computer Vision & Image Processing",
                "Desktop UI/UX Design"
            ],
            "experience": [
                {
                    "title": "Auto Passport Photo Maker",
                    "period": "2025",
                    "summary": "PyQt5 desktop app with modern UI, face detection crop and background removal.",
                    "highlights": [
                        "Auto crop (OpenCV Haar)",
                        "Manual ROI crop",
                        "Background removal (rembg)",
                        "White background composition"
                    ]
                }
            ]
        }


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PassportPhotoApp()
    window.show()
    sys.exit(app.exec_())
