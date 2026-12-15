import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageTk, ImageEnhance

APP_NAME = "Pano Medya Color Studio"
VERSION = "0.1.0"

DEFAULTS = {
    "exposure": 8, "temperature": -12, "tint": -5, "contrast": 8,
    "highlights": 35, "shadows": 25, "saturation": -12,
    "cream": 22, "match": 35
}

def pil_to_bgr(image):
    rgb = np.asarray(image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

def bgr_to_pil(image):
    return Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

def match_reference(source, reference, strength):
    if reference is None or strength <= 0:
        return source
    src_lab = cv2.cvtColor(source, cv2.COLOR_BGR2LAB).astype(np.float32)
    ref_lab = cv2.cvtColor(reference, cv2.COLOR_BGR2LAB).astype(np.float32)
    src_mean, src_std = cv2.meanStdDev(src_lab)
    ref_mean, ref_std = cv2.meanStdDev(ref_lab)
    matched = (src_lab - src_mean.reshape(1, 1, 3)) * (
        ref_std.reshape(1, 1, 3) / (src_std.reshape(1, 1, 3) + 1e-6)
    ) + ref_mean.reshape(1, 1, 3)
    matched = np.clip(matched, 0, 255)
    amount = max(0.0, min(1.0, strength / 100.0))
    out = src_lab * (1.0 - amount) + matched * amount
    return cv2.cvtColor(np.uint8(np.clip(out, 0, 255)), cv2.COLOR_LAB2BGR)

def grade_image(image, settings, reference=None):
    arr = pil_to_bgr(image)
    if reference is not None:
        arr = match_reference(arr, pil_to_bgr(reference), settings["match"])
    lab = cv2.cvtColor(arr, cv2.COLOR_BGR2LAB).astype(np.float32)
    l, a, b = cv2.split(lab)
    # Soft highlight/shadow shaping in luminance.
    lum = l / 255.0
    highlights = settings["highlights"] / 100.0
    shadows = settings["shadows"] / 100.0
    l = l + highlights * np.maximum(lum - 0.48, 0) * 42
    l = l + shadows * np.maximum(0.52 - lum, 0) * 35
    l = (l - 128) * (1 + settings["contrast"] / 100.0) + 128
    l *= 2 ** (settings["exposure"] / 100.0)
    # Warm/cool and green/magenta shifts in LAB chroma.
    b += settings["temperature"] * 0.42
    a += settings["tint"] * 0.32
    b += settings["cream"] * 0.20
    lab = cv2.merge([np.clip(l, 0, 255), np.clip(a, 0, 255), np.clip(b, 0, 255)])
    out = cv2.cvtColor(np.uint8(lab), cv2.COLOR_LAB2BGR)
    if settings["saturation"]:
        hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] *= 1 + settings["saturation"] / 100.0
        out = cv2.cvtColor(np.uint8(np.clip(hsv, 0, 255)), cv2.COLOR_HSV2BGR)
    return bgr_to_pil(out)

class ColorStudio:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME}  |  v{VERSION}")
        self.root.geometry("1180x790")
        self.root.minsize(980, 650)
        self.source = None
        self.reference = None
        self.current_path = None
        self.preview_image = None
        self.settings = DEFAULTS.copy()
        self.vars = {}
        self._build()
        self._refresh_preview()

    def _build(self):
        self.root.configure(bg="#f3eee6")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f3eee6")
        style.configure("TLabel", background="#f3eee6", foreground="#403a34")
        style.configure("TButton", padding=8)
        header = ttk.Frame(self.root, padding=(18, 14))
        header.pack(fill="x")
        ttk.Label(header, text="PANO MEDYA", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(header, text="COLOR STUDIO", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ttk.Label(header, text="Fotoğraf renk düzenleme • Tekli ve toplu işleme",
                  font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 0))

        toolbar = ttk.Frame(self.root, padding=(16, 4))
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="Fotoğraf Aç", command=self.open_image).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Referans Fotoğrafı", command=self.open_reference).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Düzenlenmiş Fotoğrafı Kaydet", command=self.save_image).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Toplu Düzenle", command=self.batch_dialog).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Bej Preseti", command=self.apply_preset).pack(side="right", padx=3)
        ttk.Button(toolbar, text="Sıfırla", command=self.reset).pack(side="right", padx=3)

        body = ttk.Frame(self.root, padding=14)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=4)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        preview = ttk.LabelFrame(body, text="Önizleme", padding=10)
        preview.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(0, weight=1)
        self.preview_label = ttk.Label(preview, text="Başlamak için bir fotoğraf açın",
                                       anchor="center", font=("Segoe UI", 14))
        self.preview_label.grid(row=0, column=0, sticky="nsew")
        self.status = tk.StringVar(value="Hazır")
        ttk.Label(preview, textvariable=self.status).grid(row=1, column=0, sticky="w", pady=(8, 0))

        panel = ttk.LabelFrame(body, text="Renk Kontrolleri", padding=10)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        descriptions = [
            ("exposure", "Pozlama", -50, 50), ("temperature", "Sıcaklık", -50, 50),
            ("tint", "Ton / Tint", -50, 50), ("contrast", "Kontrast", -40, 60),
            ("highlights", "Parlak Alanlar", -50, 80), ("shadows", "Gölgeler", -50, 80),
            ("saturation", "Doygunluk", -80, 50), ("cream", "Krem Sıcaklığı", 0, 80),
            ("match", "Referans Eşleştirme", 0, 100)
        ]
        for key, label, low, high in descriptions:
            row = ttk.Frame(panel)
            row.pack(fill="x", pady=5)
            ttk.Label(row, text=label).pack(anchor="w")
            var = tk.IntVar(value=self.settings[key])
            self.vars[key] = var
            value_label = ttk.Label(row, text=str(var.get()), width=4)
            value_label.pack(side="right")
            scale = ttk.Scale(row, from_=low, to=high, orient="horizontal",
                              command=lambda v, k=key, lab=value_label: self._slider(k, v, lab))
            scale.set(var.get())
            scale.pack(fill="x", pady=(2, 0))
        footer = ttk.Label(self.root, text="İşlem orijinal dosyanın üzerine yazmaz. Önizleme temel LAB renk eşleştirmesi kullanır.",
                           padding=(16, 8), font=("Segoe UI", 9))
        footer.pack(fill="x")

    def _slider(self, key, value, label):
        self.settings[key] = int(float(value))
        self.vars[key].set(self.settings[key])
        label.configure(text=str(self.settings[key]))
        self._refresh_preview()

    def open_image(self):
        path = filedialog.askopenfilename(filetypes=[("Görseller", "*.jpg *.jpeg *.png *.tif *.tiff *.bmp"), ("Tüm dosyalar", "*.*")])
        if not path:
            return
        try:
            self.source = Image.open(path).convert("RGB")
            self.current_path = path
            self.status.set(Path(path).name)
            self._refresh_preview()
        except Exception as exc:
            messagebox.showerror("Açma hatası", str(exc))

    def open_reference(self):
        path = filedialog.askopenfilename(filetypes=[("Görseller", "*.jpg *.jpeg *.png *.tif *.tiff *.bmp")])
        if path:
            try:
                self.reference = Image.open(path).convert("RGB")
                self.status.set(f"Referans: {Path(path).name}")
                self._refresh_preview()
            except Exception as exc:
                messagebox.showerror("Referans açılamadı", str(exc))

    def _refresh_preview(self):
        if self.source is None:
            return
        try:
            result = grade_image(self.source, self.settings, self.reference)
            result.thumbnail((850, 590), Image.Resampling.LANCZOS)
            self.preview_image = ImageTk.PhotoImage(result)
            self.preview_label.configure(image=self.preview_image, text="")
        except Exception as exc:
            self.status.set(f"Önizleme hatası: {exc}")

    def apply_preset(self):
        self.settings.update(DEFAULTS)
        for key, var in self.vars.items():
            var.set(self.settings[key])
            # update corresponding scale by traversing panel widgets
        self._sync_scales()
        self._refresh_preview()

    def reset(self):
        self.settings = {k: 0 for k in DEFAULTS}
        for key, var in self.vars.items():
            var.set(0)
        self._sync_scales()
        self._refresh_preview()

    def _sync_scales(self):
        def walk(widget):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Scale):
                    # Scales are ordered in the same order as settings.
                    pass
                walk(child)
        # Rebuild the panel so scale positions reflect the selected preset.
        for child in self.root.winfo_children():
            if isinstance(child, ttk.Frame):
                for sub in child.winfo_children():
                    if isinstance(sub, ttk.LabelFrame) and sub.cget("text") == "Renk Kontrolleri":
                        scales = []
                        def collect(w):
                            for c in w.winfo_children():
                                if isinstance(c, ttk.Scale):
                                    scales.append(c)
                                collect(c)
                        collect(sub)
                        for scale, key in zip(scales, DEFAULTS):
                            scale.set(self.settings[key])

    def save_image(self):
        if self.source is None:
            messagebox.showinfo("Bilgi", "Önce fotoğraf açın.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png"), ("TIFF", "*.tif")])
        if not path:
            return
        try:
            grade_image(self.source, self.settings, self.reference).save(path, quality=95)
            self.status.set(f"Kaydedildi: {Path(path).name}")
        except Exception as exc:
            messagebox.showerror("Kaydetme hatası", str(exc))

    def batch_dialog(self):
        folder = filedialog.askdirectory(title="Düzenlenecek fotoğrafların klasörünü seçin")
        if not folder:
            return
        output = filedialog.askdirectory(title="Çıktı klasörünü seçin")
        if not output:
            return
        threading.Thread(target=self._batch_worker, args=(folder, output), daemon=True).start()

    def _batch_worker(self, folder, output):
        extensions = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}
        paths = [p for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower() in extensions]
        done, errors = 0, 0
        for path in paths:
            try:
                image = Image.open(path).convert("RGB")
                result = grade_image(image, self.settings.copy(), self.reference)
                target = Path(output) / f"{path.stem}_pano{path.suffix.lower()}"
                result.save(target, quality=95)
                done += 1
            except Exception:
                errors += 1
        self.root.after(0, lambda: self.status.set(f"Toplu işlem tamamlandı: {done} başarılı, {errors} hatalı"))
        self.root.after(0, lambda: messagebox.showinfo("Toplu işlem", f"{done} fotoğraf işlendi.\n{errors} dosyada hata oluştu."))

def main():
    root = tk.Tk()
    ColorStudio(root)
    root.mainloop()

if __name__ == "__main__":
    main()
