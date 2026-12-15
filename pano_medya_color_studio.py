import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from PIL import Image, ImageTk, ImageOps
from professional_engine import process_image, load_cube

APP_NAME = "Pano Medya Color Studio"
VERSION = "0.3.0"

DEFAULTS = {
    "exposure": 8, "temperature": -12, "tint": -5, "contrast": 8,
    "highlights": 35, "shadows": 25, "saturation": -12,
    "cream": 22, "match": 35,
    "skin_protect": 65, "white_protect": 75, "dark_protect": 55, "lut_strength": 100
}

def grade_image(image, settings, reference=None, lut=None):
    return process_image(image, settings, reference, lut)

class ColorStudio:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME}  |  v{VERSION}")
        self.root.geometry("1180x790")
        self.root.minsize(980, 650)
        self.source = None
        self.reference = None
        self.lut = None
        self.show_original = False
        self.source_exif = None
        self.source_icc = None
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
        ttk.Button(toolbar, text="3D LUT Yükle (.cube)", command=self.open_lut).pack(side="left", padx=3)
        ttk.Button(toolbar, text="HSL Renk Paneli", command=self.open_hsl_panel).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Önce / Sonra", command=self.toggle_compare).pack(side="left", padx=3)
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
            ("match", "Referans Eşleştirme", 0, 100),
            ("skin_protect", "Ten Koruma", 0, 100),
            ("white_protect", "Gelinlik / Beyaz Koruma", 0, 100),
            ("dark_protect", "Siyah / Gölge Koruma", 0, 100),
            ("lut_strength", "LUT Yoğunluğu", 0, 100)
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
        footer = ttk.Label(self.root, text="Orijinal dosya korunur • 3D LUT • Ten / beyaz / koyu alan koruma • Önce/Sonra",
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
            opened = Image.open(path)
            self.source_exif = opened.getexif()
            if self.source_exif:
                self.source_exif[274] = 1
            self.source_icc = opened.info.get("icc_profile")
            self.source = ImageOps.exif_transpose(opened).convert("RGB")
            self.show_original = False
            self.current_path = path
            self.status.set(Path(path).name)
            self._refresh_preview()
        except Exception as exc:
            messagebox.showerror("Açma hatası", str(exc))

    def open_reference(self):
        path = filedialog.askopenfilename(filetypes=[("Görseller", "*.jpg *.jpeg *.png *.tif *.tiff *.bmp")])
        if path:
            try:
                self.reference = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
                self.status.set(f"Referans: {Path(path).name}")
                self._refresh_preview()
            except Exception as exc:
                messagebox.showerror("Referans açılamadı", str(exc))

    def _refresh_preview(self):
        if self.source is None:
            return
        try:
            result = self.source.copy() if self.show_original else grade_image(self.source, self.settings, self.reference, self.lut)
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
        self.settings.update({"skin_protect": 65, "white_protect": 75, "dark_protect": 55, "lut_strength": 100})
        for key, var in self.vars.items():
            var.set(self.settings[key])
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



    def open_hsl_panel(self):
        if getattr(self, "hsl_window", None) is not None and self.hsl_window.winfo_exists():
            self.hsl_window.lift()
            return
        window = tk.Toplevel(self.root)
        self.hsl_window = window
        window.title("HSL • Renk Kanalı Düzenleme")
        window.geometry("440x390")
        window.resizable(False, False)
        window.transient(self.root)
        frame = ttk.Frame(window, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Renk Kanalı", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        names = {
            "Kırmızı": "red", "Turuncu": "orange", "Sarı": "yellow",
            "Yeşil": "green", "Aqua": "aqua", "Mavi": "blue",
            "Mor": "purple", "Magenta": "magenta"
        }
        reverse_names = {value: key for key, value in names.items()}
        selected = tk.StringVar(value="Kırmızı")
        chooser = ttk.Combobox(frame, textvariable=selected, values=list(names), state="readonly")
        chooser.pack(fill="x", pady=(5, 16))
        controls = {}
        value_labels = {}
        self._hsl_loading = False

        def load_channel(_event=None):
            self._hsl_loading = True
            channel = names[selected.get()]
            for suffix in ("hue", "sat", "light"):
                current = self.settings[f"hsl_{channel}_{suffix}"]
                controls[suffix].set(current)
                controls[suffix + "_scale"].set(current)
                value_labels[suffix].configure(text=str(current))
            self._hsl_loading = False

        def changed(suffix, value):
            if self._hsl_loading:
                return
            channel = names[selected.get()]
            number = int(round(float(value)))
            self.settings[f"hsl_{channel}_{suffix}"] = number
            value_labels[suffix].configure(text=str(number))
            self._refresh_preview()

        for suffix, label, low, high in (
            ("hue", "Renk tonu", -30, 30),
            ("sat", "Doygunluk", -100, 100),
            ("light", "Açıklık", -100, 100),
        ):
            line = ttk.Frame(frame)
            line.pack(fill="x", pady=9)
            ttk.Label(line, text=label).pack(side="left")
            value = ttk.Label(line, text="0", width=5, anchor="e")
            value.pack(side="right")
            value_labels[suffix] = value
            variable = tk.IntVar(value=0)
            controls[suffix] = variable
            scale = ttk.Scale(frame, from_=low, to=high, orient="horizontal",
                              command=lambda v, key=suffix: changed(key, v))
            scale.pack(fill="x")
            controls[suffix + "_scale"] = scale

        def select_channel(event=None):
            load_channel()
            channel = names[selected.get()]
            for suffix in ("hue", "sat", "light"):
                controls[suffix + "_scale"].set(self.settings[f"hsl_{channel}_{suffix}"])

        chooser.bind("<<ComboboxSelected>>", select_channel)
        ttk.Label(frame, text="Seçilen renk aralığı, yumuşak geçişle düzenlenir.",
                  foreground="#70665c").pack(anchor="w", pady=(16, 4))
        ttk.Button(frame, text="Bu kanalın ayarlarını sıfırla",
                   command=lambda: self._reset_hsl_channel(names[selected.get()], controls, value_labels)).pack(fill="x")
        window.protocol("WM_DELETE_WINDOW", window.destroy)
        load_channel()

    def _reset_hsl_channel(self, channel, controls, value_labels):
        for suffix in ("hue", "sat", "light"):
            self.settings[f"hsl_{channel}_{suffix}"] = 0
            controls[suffix].set(0)
            controls[suffix + "_scale"].set(0)
            value_labels[suffix].configure(text="0")
        self._refresh_preview()

    def open_lut(self):
        path = filedialog.askopenfilename(title="3D LUT dosyası seçin",
            filetypes=[("3D LUT", "*.cube"), ("Tüm dosyalar", "*.*")])
        if not path:
            return
        try:
            self.lut = load_cube(path)
            self.status.set(f"LUT yüklendi: {Path(path).name}")
            self._refresh_preview()
        except Exception as exc:
            messagebox.showerror("LUT yükleme hatası", str(exc))

    def toggle_compare(self):
        if self.source is None:
            messagebox.showinfo("Bilgi", "Önce fotoğraf açın.")
            return
        self.show_original = not self.show_original
        self.status.set("Orijinal görüntü" if self.show_original else "Düzenlenmiş görüntü")
        self._refresh_preview()

    def _save_result(self, image, path, exif=None, icc=None):
        suffix = Path(path).suffix.lower()
        options = {}
        if suffix in {".jpg", ".jpeg"}:
            options = {"quality": 95, "optimize": True, "progressive": True}
            if icc:
                options["icc_profile"] = icc
            if exif:
                options["exif"] = exif.tobytes()
        elif suffix in {".tif", ".tiff", ".png"}:
            if icc:
                options["icc_profile"] = icc
            if suffix == ".png" and exif:
                options["exif"] = exif.tobytes()
        image.save(path, **options)

    def save_image(self):
        if self.source is None:
            messagebox.showinfo("Bilgi", "Önce fotoğraf açın.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png"), ("TIFF", "*.tif")])
        if not path:
            return
        try:
            self._save_result(grade_image(self.source, self.settings, self.reference, self.lut), path, self.source_exif, self.source_icc)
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
        settings_snapshot = self.settings.copy()
        reference_snapshot = self.reference.copy() if self.reference is not None else None
        lut_snapshot = self.lut
        threading.Thread(target=self._batch_worker, args=(folder, output, settings_snapshot, reference_snapshot, lut_snapshot), daemon=True).start()

    def _batch_worker(self, folder, output, settings_snapshot, reference_snapshot, lut_snapshot):
        extensions = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}
        paths = [p for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower() in extensions]
        done, errors = 0, 0
        for path in paths:
            try:
                opened = Image.open(path)
                exif = opened.getexif()
                if exif:
                    exif[274] = 1
                icc = opened.info.get("icc_profile")
                image = ImageOps.exif_transpose(opened).convert("RGB")
                result = grade_image(image, settings_snapshot, reference_snapshot, lut_snapshot)
                target = Path(output) / f"{path.stem}_pano{path.suffix.lower()}"
                self._save_result(result, target, exif, icc)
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
