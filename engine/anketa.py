"""NEO INSURANCE CORP ariza-anketasi (docx) shablonini to'ldirish."""
import os
from docx import Document

from .num2words_uz import format_sum_uzs

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "template_anketa.docx")


def set_cell_text(cell, new_text):
    paragraphs = cell.paragraphs
    first_p = paragraphs[0]
    base_run = None
    if first_p.runs:
        base_run = first_p.runs[0]
        for r in list(first_p.runs):
            r._element.getparent().remove(r._element)
    for p in paragraphs[1:]:
        p._element.getparent().remove(p._element)

    lines = str(new_text).split("\n")
    for i, line in enumerate(lines):
        run = first_p.add_run(line)
        if base_run is not None:
            run.font.bold = base_run.font.bold
            run.font.italic = base_run.font.italic
            run.font.size = base_run.font.size
            run.font.name = base_run.font.name
            run.font.underline = base_run.font.underline
        if i != len(lines) - 1:
            run.add_break()


def build_anketa(contract_data: dict, insurance: dict, out_path: str):
    d = Document(TEMPLATE_PATH)
    t = d.tables[1]

    buyer_short_name = " ".join(contract_data["buyer_full_name"].split()[:2])
    insured_line = (
        f"Манзил: {buyer_short_name}. {contract_data.get('buyer_address', '')} "
        f"тел: {contract_data.get('buyer_phone', '')}"
    )

    premium_words = format_sum_uzs(insurance["zalog"]).split("(")[1].split(")")[0]
    total_line = (
        f"Суғурта даври учун: {insurance['zalog']:,.2f} ({premium_words}) Ўзбек сўми\n"
        f"Ўзбек сўмини ташкил этади, ва Суғурта қилдирувчи томонидан бир йўла тўланади. "
    )

    diler_nomi = contract_data.get("diler_nomi") or "DRIVER`S VILLAGE"
    set_cell_text(t.rows[2].cells[1], f"\"{diler_nomi}\" MAS'ULIYATI CHEKLANGAN JAMIYAT")

    set_cell_text(t.rows[1].cells[1], insured_line)
    set_cell_text(t.rows[7].cells[1], contract_data.get("vehicle_model", ""))
    set_cell_text(t.rows[8].cells[1], str(contract_data.get("vehicle_year", 2026)))
    set_cell_text(t.rows[9].cells[1], f"{int(contract_data['total_price']):,}.00 UZS")

    for ri in range(11, 21):
        set_cell_text(t.rows[ri].cells[1], format_sum_uzs(insurance["insured_sum"]))
        set_cell_text(t.rows[ri].cells[2], format_sum_uzs(insurance["zalog"]))
        set_cell_text(t.rows[ri].cells[3], "0")

    set_cell_text(t.rows[32].cells[1], total_line)

    d.save(out_path)
    return out_path
