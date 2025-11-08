

# qr_app_ctk.py
# pip install customtkinter pillow qrcode[pil]

import os
import sys
from pathlib import Path
import shutil
import time

import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from qrcode import QRCode
from qrcode.constants import ERROR_CORRECT_L


APP_WIDTH = 500
APP_HEIGHT = 800
QR_REL_PATH = Path("images/qrcode/qrcode.png")  # relative inside ./assets
ASSETS_DIRNAME = "assets"


def resolve_assets_dir() -> Path:
    """Return absolute ./assets path for dev and PyInstaller builds."""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        return (base / ASSETS_DIRNAME).resolve()
    return (Path(__file__).parent / ASSETS_DIRNAME).resolve()


def make_qr_png(text: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    qr = QRCode(version=None, error_correction=ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(out_path)


class QRApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window ---
        ctk.set_appearance_mode("light")       # or "dark"
        ctk.set_default_color_theme("blue")    # built-in theme
        self.title("QR Code Generator")
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.resizable(False, False)
        
        # Set taskbar/dock icon
        icon_path = Path(__file__).parent / "QCode.icns"
        if icon_path.exists():
            try:
                # On macOS, iconbitmap accepts .icns files
                self.iconbitmap(str(icon_path))
            except Exception:
                # Fallback if iconbitmap doesn't work
                pass

        # --- Colors (approx to Flet BLUE_400 background) ---
        self.configure(fg_color="#42A5F5")

        # --- Paths / State ---
        self.assets_dir = resolve_assets_dir()
        self.abs_qr_path = self.assets_dir / QR_REL_PATH
        self.qr_ready = False

        # --- UI Layout ---
        # Root frame to give padding and rounded corners feel
        self.root_frame = ctk.CTkScrollableFrame(self, corner_radius=16, fg_color="sky blue")
        self.root_frame.pack(fill="both", expand=True, padx=16, pady=16)

        # Top logo
        self.logo_img_label = ctk.CTkLabel(self.root_frame, text="")
        self.logo_img_label.pack(pady=(12, 8))
        self._load_logo(self.logo_img_label, self.assets_dir / "images" / "QCode.png", (300, 300))

        # Entry row
        self.entry = ctk.CTkEntry(self.root_frame, placeholder_text="Enter Website URL", width=360, height=42, corner_radius=24)
        self.entry.pack(pady=(6, 4))

        # Create button
        self.create_btn = ctk.CTkButton(
            self.root_frame,
            text="Create QRcode Image",
            command=self.on_create_click,
            height=42,
            fg_color="purple",
            hover_color="green",
            corner_radius=24,
        )
        self.create_btn.pack(pady=(6, 6))

        # Preview image (hidden until generated)
        self.preview_label = ctk.CTkLabel(self.root_frame, text="")
        self.preview_label.pack(pady=(8, 4))
        self.preview_label.pack_forget()  # hide initially

        # Download button (disabled until generated)
        self.download_btn = ctk.CTkButton(
            self.root_frame,
            text="Download",
            command=self.on_download_click,
            height=42,
            state="disabled",
            fg_color="green",
            hover_color="purple",
            corner_radius=24,
        )
        self.download_btn.pack(pady=(6, 10))

        # Bottom logo
        self.footer_logo = ctk.CTkLabel(self.root_frame, text="")
        self.footer_logo.pack(pady=(10, 6))
        self._load_logo(self.footer_logo, self.assets_dir / "images" / "softwareLogo.png", (200, 100))

        # Small hint
        self.hint = ctk.CTkLabel(
            self.root_frame,
            text="Use the download button to save the QR code to your desired location.",
            text_color="#666666"
        )
        self.hint.pack(pady=(2, 4))

    # --------- Helpers ---------
    def _load_logo(self, label: ctk.CTkLabel, path: Path, size: tuple[int, int]):
        """Load an image into a CTkLabel, keeping a reference."""
        try:
            if not path.exists():
                raise FileNotFoundError(path)
            im = Image.open(path).convert("RGBA")
            im = im.resize(size, Image.LANCZOS)
            # CTkImage handles dpi scaling nicely
            ctk_image = ctk.CTkImage(light_image=im, dark_image=im, size=size)
            label.configure(image=ctk_image)
            label.image = ctk_image  # keep reference
            label.pack_configure()   # ensure visible if previously hidden
        except Exception as ex:
            # Fallback to a placeholder
            label.configure(text=f"(missing image)\n{path.name}", text_color="red")
            label.image = None

    def _show_preview(self):
        """Load the latest QR from disk into preview_label."""
        try:
            im = Image.open(self.abs_qr_path).convert("RGBA")
            # Fit into a 200x200 box
            im.thumbnail((200, 200), Image.LANCZOS)
            ctk_image = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
            self.preview_label.configure(image=ctk_image, text="")
            self.preview_label.image = ctk_image  # keep reference
            self.preview_label.pack(pady=(8, 4))
        except Exception as ex:
            self.preview_label.configure(text=f"Preview error: {ex}", text_color="red")
            self.preview_label.image = None
            self.preview_label.pack(pady=(8, 4))

    def _notify(self, msg: str):
        self.after(0, lambda: messagebox.showinfo("QR Code Generator", msg, parent=self))

    # --------- Actions ---------
    def on_create_click(self):
        text = (self.entry.get() or "").strip()
        if not text:
            messagebox.showwarning("Input required", "Please enter a URL or text first.", parent=self)
            return
        try:
            make_qr_png(text, self.abs_qr_path)
            self._show_preview()
            self.qr_ready = True
            self.download_btn.configure(state="normal")
            self._notify("QR generated!")
        except Exception as ex:
            messagebox.showerror("Error", f"Failed to generate QR: {ex}", parent=self)

    def on_download_click(self):
        if not self.qr_ready or not self.abs_qr_path.exists():
            messagebox.showwarning("Not ready", "Generate a QR code first.", parent=self)
            return

        # Ask user where to save
        filetypes = [
            ("PNG image", "*.png"),
            ("JPEG image", "*.jpg;*.jpeg"),
            ("All files", "*.*"),
        ]
        # Suggest default filename
        initialfile = f"my_qr_{int(time.time())}.png"
        dest_path = filedialog.asksaveasfilename(
            title="Save QR code",
            defaultextension=".png",
            filetypes=filetypes,
            initialfile=initialfile,
            parent=self,
        )
        if not dest_path:
            return  # cancelled

        try:
            dest = Path(dest_path)
            # If user saved with .jpg/.jpeg but our source is PNG, we can still copy.
            # (If you want real re-encode to JPEG, add PIL conversion here.)
            shutil.copyfile(self.abs_qr_path, dest)
            self._notify(f"Saved to:\n{dest}")
        except Exception as ex:
            messagebox.showerror("Error", f"Failed to save: {ex}", parent=self)


if __name__ == "__main__":
    app = QRApp()
    app.mainloop()
