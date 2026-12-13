import os
from datetime import date, datetime, timedelta
from io import BytesIO
import pandas as pd
from fpdf import FPDF
from PIL import Image

_LOGO_CACHE = {}


def _get_resized_logo_bytes(logo_path):
    """Resize logo once to a compact 160x160 PNG in memory so PDFs stay lightweight."""
    if not logo_path or not os.path.exists(logo_path):
        return None
    if logo_path in _LOGO_CACHE:
        return _LOGO_CACHE[logo_path]
    try:
        with Image.open(logo_path) as img:
            img = img.convert("RGBA")
            img.thumbnail((160, 160), Image.Resampling.LANCZOS)
            buf = BytesIO()
            img.save(buf, format="PNG", optimize=True)
            data = buf.getvalue()
            _LOGO_CACHE[logo_path] = data
            return data
    except Exception:
        return None

MONTHS_TR = [
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
]
DAYS_TR = [
    "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"
]


def format_date_tr_full(d):
    if isinstance(d, str):
        d = pd.to_datetime(d).date()
    return f"{d.day} {MONTHS_TR[d.month]} {d.year} {DAYS_TR[d.weekday()]}"


def format_date_tr_short(d):
    if isinstance(d, str):
        d = pd.to_datetime(d).date()
    return f"{d.day:02d}.{d.month:02d}.{d.year}"


def _find_unicode_fonts():
    """Find a TTF font pair (regular, bold) that supports Turkish UTF-8 characters."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        # Bundled fonts in project (works on any OS/cloud container)
        (
            os.path.join(script_dir, "fonts", "DejaVuSans.ttf"),
            os.path.join(script_dir, "fonts", "DejaVuSans-Bold.ttf"),
        ),
        # Linux (Debian/Ubuntu/Railway/Streamlit Cloud)
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ),
        (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ),
        (
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        ),
        # macOS
        (
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ),
        (
            "/Library/Fonts/Arial Unicode.ttf",
            "/Library/Fonts/Arial Unicode.ttf",
        ),
        (
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        ),
        # Windows
        (
            "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf",
        ),
    ]

    for reg, bold in candidates:
        if os.path.exists(reg):
            return reg, bold if os.path.exists(bold) else reg
    return None, None


def _ascii_fallback(text):
    """Fallback transliteration if no Unicode TTF font is available on the system."""
    repl = str.maketrans({
        "ç": "c", "Ç": "C",
        "ğ": "g", "Ğ": "G",
        "ı": "i", "İ": "I",
        "ö": "o", "Ö": "O",
        "ş": "s", "Ş": "S",
        "ü": "u", "Ü": "U",
        "—": "-", "–": "-",
    })
    return str(text).translate(repl)


class StudyReportPDF(FPDF):
    def __init__(self, title_text, subtitle_text, logo_path=None):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.title_text = title_text
        self.subtitle_text = subtitle_text
        self.logo_path = logo_path if (logo_path and os.path.exists(logo_path)) else None
        self.unicode_enabled = False
        self.font_family_name = "Helvetica"

        reg_font, bold_font = _find_unicode_fonts()
        if reg_font:
            try:
                self.add_font("TRFont", "", reg_font)
                self.add_font("TRFont", "B", bold_font)
                self.font_family_name = "TRFont"
                self.unicode_enabled = True
            except Exception:
                self.font_family_name = "Helvetica"
                self.unicode_enabled = False

        self.set_auto_page_break(auto=True, margin=16)
        self.set_margins(14, 14, 14)

    def _txt(self, text):
        s = "" if text is None else str(text)
        return s if self.unicode_enabled else _ascii_fallback(s)

    def header(self):
        # Top pink accent banner
        self.set_fill_color(216, 27, 96)  # #D81B60
        self.rect(0, 0, 210, 4, "F")

        start_x = 14
        logo_bytes = _get_resized_logo_bytes(self.logo_path)
        if logo_bytes:
            try:
                self.image(BytesIO(logo_bytes), x=14, y=9, w=14, h=14)
                start_x = 32
            except Exception:
                start_x = 14

        self.set_xy(start_x, 9)
        self.set_font(self.font_family_name, "B", 15)
        self.set_text_color(136, 14, 79)  # #880E4F
        self.cell(0, 7, self._txt(self.title_text), new_x="LMARGIN", new_y="NEXT")

        self.set_x(start_x)
        self.set_font(self.font_family_name, "", 9.5)
        self.set_text_color(110, 80, 95)
        self.cell(0, 5, self._txt(self.subtitle_text), new_x="LMARGIN", new_y="NEXT")

        # Subtle divider line
        y_line = max(self.get_y() + 3, 26)
        self.set_draw_color(244, 143, 177)  # #F48FB1
        self.set_line_width(0.4)
        self.line(14, y_line, 196, y_line)
        self.set_y(y_line + 4)

    def footer(self):
        self.set_y(-13)
        self.set_draw_color(248, 187, 208)
        self.set_line_width(0.3)
        self.line(14, self.get_y(), 196, self.get_y())
        self.ln(2)
        self.set_font(self.font_family_name, "", 8)
        self.set_text_color(130, 110, 120)
        generated_str = datetime.now().strftime("%d.%m.%Y %H:%M")
        self.cell(100, 5, self._txt(f"Study Buddy  |  Oluşturulma: {generated_str}"), align="L")
        self.cell(0, 5, self._txt(f"Sayfa {self.page_no()} / {{nb}}"), align="R")

    def add_section_heading(self, title):
        self.ln(2)
        self.set_font(self.font_family_name, "B", 11)
        self.set_text_color(136, 14, 79)
        self.cell(0, 7, self._txt(title), new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def add_summary_cards(self, total_q, total_d, total_y, total_b):
        accuracy = (total_d / total_q * 100) if total_q > 0 else 0.0
        cards = [
            ("TOPLAM SORU", str(total_q), (216, 27, 96)),
            ("DOĞRU", str(total_d), (46, 125, 50)),
            ("YANLIŞ", str(total_y), (198, 40, 40)),
            ("BOŞ", str(total_b), (106, 27, 154)),
            ("BAŞARI ORANI", f"%{accuracy:.1f}", (21, 101, 192)),
        ]
        card_w = 34.4
        gap = 2.5
        card_h = 18
        y0 = self.get_y()
        x = 14

        for label, value, accent in cards:
            self.set_fill_color(252, 228, 236)  # #FCE4EC
            self.set_draw_color(244, 143, 177)
            self.set_line_width(0.3)
            self.rect(x, y0, card_w, card_h, "DF")

            # Top accent bar inside card
            self.set_fill_color(*accent)
            self.rect(x, y0, card_w, 1.8, "F")

            self.set_xy(x, y0 + 3.2)
            self.set_font(self.font_family_name, "B", 7.2)
            self.set_text_color(110, 70, 90)
            self.cell(card_w, 4, self._txt(label), align="C")

            self.set_xy(x, y0 + 8.5)
            self.set_font(self.font_family_name, "B", 13)
            self.set_text_color(*accent)
            self.cell(card_w, 7, self._txt(value), align="C")

            x += card_w + gap

        self.set_y(y0 + card_h + 5)

    def add_styled_table(self, headers, rows, col_widths, alignments, total_row=None):
        """Render a clean, multi-line-safe table with repeating headers on page breaks."""
        line_h = 5.5

        def _draw_header():
            self.set_fill_color(216, 27, 96)  # #D81B60
            self.set_text_color(255, 255, 255)
            self.set_draw_color(244, 143, 177)
            self.set_line_width(0.25)
            self.set_font(self.font_family_name, "B", 8.8)
            for h_text, w, align in zip(headers, col_widths, alignments):
                self.cell(w, 7.5, self._txt(h_text), border=1, align=align, fill=True)
            self.ln(7.5)

        _draw_header()

        self.set_font(self.font_family_name, "", 8.5)
        for idx, row in enumerate(rows):
            # Compute needed row height based on wrapped lines
            max_lines = 1
            for val, w in zip(row, col_widths):
                txt = self._txt(val)
                if txt:
                    lines = self.multi_cell(w - 2, line_h, txt, dry_run=True, output="LINES")
                    max_lines = max(max_lines, len(lines))
            row_h = max(6.8, max_lines * line_h + 1.4)

            if self.get_y() + row_h > self.page_break_trigger:
                self.add_page()
                _draw_header()
                self.set_font(self.font_family_name, "", 8.5)

            fill_rgb = (255, 245, 248) if idx % 2 == 1 else (255, 255, 255)
            self.set_fill_color(*fill_rgb)
            self.set_draw_color(235, 200, 215)
            self.set_text_color(45, 35, 40)

            x_cur = self.get_x()
            y_cur = self.get_y()
            for val, w, align in zip(row, col_widths, alignments):
                self.rect(x_cur, y_cur, w, row_h, "DF")
                self.set_xy(x_cur + 1, y_cur + 0.7)
                self.multi_cell(w - 2, line_h, self._txt(val), border=0, align=align)
                x_cur += w
            self.set_xy(14, y_cur + row_h)

        if total_row:
            tot_h = 7.5
            if self.get_y() + tot_h > self.page_break_trigger:
                self.add_page()
                _draw_header()

            self.set_fill_color(248, 187, 208)  # #F8BBD0
            self.set_draw_color(216, 27, 96)
            self.set_text_color(136, 14, 79)
            self.set_font(self.font_family_name, "B", 8.8)
            for val, w, align in zip(total_row, col_widths, alignments):
                self.cell(w, tot_h, self._txt(val), border=1, align=align, fill=True)
            self.ln(tot_h)


def prepare_report_records(df, exams, start_date, end_date, student_filter=None):
    """
    Collect and normalize all solved question rows (tasks + LGS exams)
    within [start_date, end_date] for the given student_filter (None = all students).
    """
    records = []

    if df is not None and not df.empty:
        work = df.copy()
        work["Tarih"] = pd.to_datetime(work["Tarih"], errors="coerce").dt.date
        work = work[(work["Tarih"] >= start_date) & (work["Tarih"] <= end_date)]
        if student_filter and student_filter != "Tümü":
            work = work[work["Kullanıcı"] == student_filter]
        work = work[work["Ders"] != "Kitap Okuma"]

        for _, row in work.iterrows():
            d = int(row.get("Dogru", 0) or 0)
            y = int(row.get("Yanlis", 0) or 0)
            b = int(row.get("Bos", 0) or 0)
            toplam = d + y + b
            if toplam <= 0:
                continue
            konu_raw = str(row.get("Konu", "") or "").strip()
            records.append({
                "Tarih": row["Tarih"],
                "Öğrenci": str(row.get("Kullanıcı", "") or "").strip(),
                "Ders": str(row.get("Ders", "") or "").strip(),
                "Konu": konu_raw if konu_raw else "—",
                "Dogru": d,
                "Yanlis": y,
                "Bos": b,
                "Toplam": toplam,
            })

    if exams:
        for ex in exams:
            try:
                ex_date = pd.to_datetime(ex.get("tarih")).date()
            except Exception:
                continue
            if not (start_date <= ex_date <= end_date):
                continue
            ex_student = str(ex.get("ogrenci", "") or "").strip()
            if student_filter and student_filter != "Tümü" and ex_student != student_filter:
                continue

            deneme_adi = str(ex.get("deneme_adi", "LGS Deneme") or "LGS Deneme").strip()
            dersler = ex.get("dersler", {}) or {}
            for ders_adi, ldata in dersler.items():
                d = int(ldata.get("dogru", 0) or 0)
                y = int(ldata.get("yanlis", 0) or 0)
                b = int(ldata.get("bos", 0) or 0)
                toplam = d + y + b
                if toplam <= 0:
                    continue
                records.append({
                    "Tarih": ex_date,
                    "Öğrenci": ex_student,
                    "Ders": ders_adi,
                    "Konu": f"LGS Deneme: {deneme_adi}",
                    "Dogru": d,
                    "Yanlis": y,
                    "Bos": b,
                    "Toplam": toplam,
                })

    if not records:
        return pd.DataFrame(columns=["Tarih", "Öğrenci", "Ders", "Konu", "Dogru", "Yanlis", "Bos", "Toplam"])

    res = pd.DataFrame(records)
    res = res.sort_values(["Tarih", "Öğrenci", "Ders", "Konu"]).reset_index(drop=True)
    return res


def generate_study_report_pdf(
    df,
    report_type="Günlük",
    target_date=None,
    student_filter=None,
    exams=None,
    logo_path=None,
):
    """
    Generate a Daily ('Günlük') or Weekly ('Haftalık') PDF report as bytes.
    Includes solved questions broken down by subject, topic (if any), correct, wrong, blank, and total.
    """
    if target_date is None:
        target_date = date.today()
    elif isinstance(target_date, datetime):
        target_date = target_date.date()

    if report_type == "Haftalık":
        start_date = target_date - timedelta(days=target_date.weekday())
        end_date = start_date + timedelta(days=6)
        date_label = f"{format_date_tr_short(start_date)} - {format_date_tr_short(end_date)}"
        report_title = "Haftalık Soru Çözüm Raporu"
    else:
        start_date = target_date
        end_date = target_date
        date_label = format_date_tr_full(target_date)
        report_title = "Günlük Soru Çözüm Raporu"

    student_label = student_filter if (student_filter and student_filter != "Tümü") else "Tüm Öğrenciler"
    include_student_col = (student_filter is None or student_filter == "Tümü")

    subtitle = f"Öğrenci: {student_label}   |   Dönem: {date_label}"
    pdf = StudyReportPDF(report_title, subtitle, logo_path=logo_path)
    pdf.alias_nb_pages()
    pdf.add_page()

    records_df = prepare_report_records(
        df=df,
        exams=exams,
        start_date=start_date,
        end_date=end_date,
        student_filter=student_filter,
    )

    if records_df.empty:
        pdf.add_summary_cards(0, 0, 0, 0)
        pdf.ln(6)
        pdf.set_font(pdf.font_family_name, "", 10.5)
        pdf.set_text_color(120, 80, 100)
        pdf.multi_cell(
            0,
            7,
            pdf._txt(f"Seçilen dönem ({date_label}) için kayıtlı soru çözümü bulunmamaktadır."),
            align="C",
        )
        return bytes(pdf.output())

    total_d = int(records_df["Dogru"].sum())
    total_y = int(records_df["Yanlis"].sum())
    total_b = int(records_df["Bos"].sum())
    total_q = int(records_df["Toplam"].sum())

    # Top KPI cards
    pdf.add_summary_cards(total_q, total_d, total_y, total_b)

    # --- SECTION 1: DERS & KONU BAZLI DETAY ---
    group_cols = ["Öğrenci", "Ders", "Konu"] if include_student_col else ["Ders", "Konu"]
    grouped = (
        records_df.groupby(group_cols, as_index=False)[["Dogru", "Yanlis", "Bos", "Toplam"]]
        .sum()
        .sort_values(group_cols)
    )

    section1_title = (
        "Ders ve Konu Bazlı Haftalık Özet"
        if report_type == "Haftalık"
        else "Çözülen Sorular (Ders ve Konu Bazlı)"
    )
    pdf.add_section_heading(section1_title)

    if include_student_col:
        headers = ["Öğrenci", "Ders", "Konu", "Doğru", "Yanlış", "Boş", "Toplam"]
        widths = [22, 30, 66, 16, 16, 14, 18]  # sum = 182 mm
        aligns = ["L", "L", "L", "C", "C", "C", "C"]
        rows = [
            [r["Öğrenci"], r["Ders"], r["Konu"], str(r["Dogru"]), str(r["Yanlis"]), str(r["Bos"]), str(r["Toplam"])]
            for _, r in grouped.iterrows()
        ]
        tot_row = ["GENEL TOPLAM", "", "", str(total_d), str(total_y), str(total_b), str(total_q)]
    else:
        headers = ["Ders", "Konu", "Doğru", "Yanlış", "Boş", "Toplam"]
        widths = [36, 82, 16, 16, 14, 18]  # sum = 182 mm
        aligns = ["L", "L", "C", "C", "C", "C"]
        rows = [
            [r["Ders"], r["Konu"], str(r["Dogru"]), str(r["Yanlis"]), str(r["Bos"]), str(r["Toplam"])]
            for _, r in grouped.iterrows()
        ]
        tot_row = ["GENEL TOPLAM", "", str(total_d), str(total_y), str(total_b), str(total_q)]

    pdf.add_styled_table(headers, rows, widths, aligns, total_row=tot_row)

    # --- SECTION 2: DERS BAZLI ÖZET (eğer birden fazla konu/satır varsa) ---
    lesson_summary = (
        records_df.groupby("Ders", as_index=False)[["Dogru", "Yanlis", "Bos", "Toplam"]]
        .sum()
        .sort_values("Toplam", ascending=False)
    )
    if len(grouped) > len(lesson_summary) or report_type == "Haftalık":
        pdf.ln(4)
        pdf.add_section_heading("Ders Bazlı Toplam Özet")
        l_headers = ["Ders", "Doğru", "Yanlış", "Boş", "Toplam", "Başarı %"]
        l_widths = [64, 22, 22, 20, 26, 28]  # sum = 182 mm
        l_aligns = ["L", "C", "C", "C", "C", "C"]
        l_rows = []
        for _, r in lesson_summary.iterrows():
            acc = (r["Dogru"] / r["Toplam"] * 100) if r["Toplam"] > 0 else 0.0
            l_rows.append([
                r["Ders"],
                str(int(r["Dogru"])),
                str(int(r["Yanlis"])),
                str(int(r["Bos"])),
                str(int(r["Toplam"])),
                f"%{acc:.1f}",
            ])
        overall_acc = (total_d / total_q * 100) if total_q > 0 else 0.0
        l_tot = ["TOPLAM", str(total_d), str(total_y), str(total_b), str(total_q), f"%{overall_acc:.1f}"]
        pdf.add_styled_table(l_headers, l_rows, l_widths, l_aligns, total_row=l_tot)

    # --- SECTION 3 (HAFTALIK ONLY): GÜN GÜN DETAYLI DAĞILIM ---
    if report_type == "Haftalık":
        pdf.ln(4)
        pdf.add_section_heading("Günlük Dağılım (Tarih Bazlı Detay)")
        if include_student_col:
            d_headers = ["Tarih", "Öğrenci", "Ders", "Konu", "D", "Y", "B", "Toplam"]
            d_widths = [21, 20, 28, 57, 13, 13, 12, 18]  # sum = 182 mm
            d_aligns = ["C", "L", "L", "L", "C", "C", "C", "C"]
            d_rows = [
                [
                    format_date_tr_short(r["Tarih"]),
                    r["Öğrenci"],
                    r["Ders"],
                    r["Konu"],
                    str(int(r["Dogru"])),
                    str(int(r["Yanlis"])),
                    str(int(r["Bos"])),
                    str(int(r["Toplam"])),
                ]
                for _, r in records_df.iterrows()
            ]
            d_tot = ["TOPLAM", "", "", "", str(total_d), str(total_y), str(total_b), str(total_q)]
        else:
            d_headers = ["Tarih", "Ders", "Konu", "Doğru", "Yanlış", "Boş", "Toplam"]
            d_widths = [22, 32, 66, 15, 15, 14, 18]  # sum = 182 mm
            d_aligns = ["C", "L", "L", "C", "C", "C", "C"]
            d_rows = [
                [
                    format_date_tr_short(r["Tarih"]),
                    r["Ders"],
                    r["Konu"],
                    str(int(r["Dogru"])),
                    str(int(r["Yanlis"])),
                    str(int(r["Bos"])),
                    str(int(r["Toplam"])),
                ]
                for _, r in records_df.iterrows()
            ]
            d_tot = ["TOPLAM", "", "", str(total_d), str(total_y), str(total_b), str(total_q)]

        pdf.add_styled_table(d_headers, d_rows, d_widths, d_aligns, total_row=d_tot)

    return bytes(pdf.output())
