import csv
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

CSV_INPUT = "radar_ofertas_mineradas.csv"
XLSX_OUTPUT = "radar_ofertas_mineradas.xlsx"
CSV_PTBR_OUTPUT = "radar_ofertas_mineradas_excel_ptbr.csv"

def generate_formatted_excel():
    if not os.path.exists(CSV_INPUT):
        print(f"[!] Arquivo {CSV_INPUT} não encontrado.")
        return

    rows = []
    with open(CSV_INPUT, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    # 1. Salvar CSV em formato PT-BR (com ';' e UTF-8 com BOM)
    with open(CSV_PTBR_OUTPUT, mode="w", encoding="utf-8-sig", newline="") as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
            writer.writeheader()
            for r in rows:
                writer.writerow(r)

    # 2. Criar XLSX formatado
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Radar de Ofertas"
    ws.views.sheetView[0].showGridLines = True

    # Cores
    fill_banner = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    fill_subbanner = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    fill_header = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    fill_zebra_even = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    fill_zebra_odd = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    
    fill_sweet_spot = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    font_sweet_spot = Font(name="Segoe UI", size=10, bold=True, color="166534")

    fill_young_ad = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    font_young_ad = Font(name="Segoe UI", size=10, bold=True, color="92400E")

    fill_mature_ad = PatternFill(start_color="E0E7FF", end_color="E0E7FF", fill_type="solid")
    font_mature_ad = Font(name="Segoe UI", size=10, bold=True, color="3730A3")

    font_title = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
    font_subtitle = Font(name="Segoe UI", size=9, italic=True, color="94A3B8")
    font_header = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    font_body = Font(name="Segoe UI", size=10, color="0F172A")
    font_body_bold = Font(name="Segoe UI", size=10, bold=True, color="0F172A")
    font_price = Font(name="Segoe UI", size=10, bold=True, color="047857")
    font_link = Font(name="Segoe UI", size=10, bold=True, color="2563EB", underline="single")
    font_meta = Font(name="Segoe UI", size=10, bold=True, color="7C3AED", underline="single")

    thin_border_side = Side(border_style="thin", color="E2E8F0")
    header_border_side = Side(border_style="thin", color="334155")
    border_cell = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
    border_header = Border(left=header_border_side, right=header_border_side, top=header_border_side, bottom=header_border_side)

    # Título Principal
    ws.merge_cells("A1:K1")
    cell_a1 = ws["A1"]
    cell_a1.value = "🎯 RADAR DIÁRIO DE OFERTAS LOW TICKET VALIDADAS — MÉTODO FRANKLIM GUI"
    cell_a1.font = font_title
    cell_a1.fill = fill_banner
    cell_a1.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    # Subtítulo
    ws.merge_cells("A2:K2")
    cell_a2 = ws["A2"]
    cell_a2.value = "Filtros Rigorosos: 2 a 50 dias ativo | Anunciante >= 15 ads | Tráfego Direto Puro (Sem WhatsApp) | Ticket R$ 5 - R$ 47 | Status HTTP 200 OK | Entregável PDF/Canva"
    cell_a2.font = font_subtitle
    cell_a2.fill = fill_subbanner
    cell_a2.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 22
    ws.row_dimensions[3].height = 8

    # Cabeçalho
    headers = [
        ("#", "ID"),
        ("Data", "Data"),
        ("Palavra_Chave", "Palavra-Chave"),
        ("Anunciante", "Nome do Anunciante"),
        ("Nicho", "Nicho / Categoria"),
        ("Entregavel", "Produto / Entregável"),
        ("Dias_Ativo", "Dias Ativo"),
        ("Preco_Front", "Preço Front-End"),
        ("Link_LP", "Página de Vendas"),
        ("Link_Ad_Library", "Biblioteca Meta"),
        ("Justificativa_Por_Que_Vende", "Ângulo de Cópia / Por Que Vende")
    ]

    ws.row_dimensions[4].height = 28
    for col_idx, (key, label) in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx)
        cell.value = label
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_header

    # Dados
    for row_idx, data in enumerate(rows, start=5):
        fill_current = fill_zebra_even if row_idx % 2 == 0 else fill_zebra_odd
        ws.row_dimensions[row_idx].height = 38

        c_id = ws.cell(row=row_idx, column=1, value=row_idx - 4)
        c_id.font = font_body_bold
        c_id.alignment = Alignment(horizontal="center", vertical="center")
        c_id.fill = fill_current
        c_id.border = border_cell

        c_date = ws.cell(row=row_idx, column=2, value=data.get("Data", ""))
        c_date.font = font_body
        c_date.alignment = Alignment(horizontal="center", vertical="center")
        c_date.fill = fill_current
        c_date.border = border_cell

        c_kw = ws.cell(row=row_idx, column=3, value=data.get("Palavra_Chave", ""))
        c_kw.font = font_body
        c_kw.alignment = Alignment(horizontal="left", vertical="center")
        c_kw.fill = fill_current
        c_kw.border = border_cell

        c_adv = ws.cell(row=row_idx, column=4, value=data.get("Anunciante", ""))
        c_adv.font = font_body_bold
        c_adv.alignment = Alignment(horizontal="left", vertical="center")
        c_adv.fill = fill_current
        c_adv.border = border_cell

        c_nicho = ws.cell(row=row_idx, column=5, value=data.get("Nicho", ""))
        c_nicho.font = font_body
        c_nicho.alignment = Alignment(horizontal="left", vertical="center")
        c_nicho.fill = fill_current
        c_nicho.border = border_cell

        c_prod = ws.cell(row=row_idx, column=6, value=data.get("Entregavel", ""))
        c_prod.font = font_body_bold
        c_prod.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        c_prod.fill = fill_current
        c_prod.border = border_cell

        c_dias = ws.cell(row=row_idx, column=7)
        try:
            dias_val = int(data.get("Dias_Ativo", 0))
            c_dias.value = f"{dias_val} dias"
            if 15 <= dias_val <= 40:
                c_dias.fill = fill_sweet_spot
                c_dias.font = font_sweet_spot
            elif dias_val < 15:
                c_dias.fill = fill_young_ad
                c_dias.font = font_young_ad
            else:
                c_dias.fill = fill_mature_ad
                c_dias.font = font_mature_ad
        except Exception:
            c_dias.value = data.get("Dias_Ativo", "")
            c_dias.font = font_body_bold
            c_dias.fill = fill_current
        c_dias.alignment = Alignment(horizontal="center", vertical="center")
        c_dias.border = border_cell

        c_preco = ws.cell(row=row_idx, column=8, value=data.get("Preco_Front", ""))
        c_preco.font = font_price
        c_preco.alignment = Alignment(horizontal="center", vertical="center")
        c_preco.fill = fill_current
        c_preco.border = border_cell

        c_lp = ws.cell(row=row_idx, column=9)
        lp_url = data.get("Link_LP", "")
        if lp_url:
            c_lp.hyperlink = lp_url
            c_lp.value = "Abrir Oferta ↗"
            c_lp.font = font_link
        else:
            c_lp.value = "—"
            c_lp.font = font_body
        c_lp.alignment = Alignment(horizontal="center", vertical="center")
        c_lp.fill = fill_current
        c_lp.border = border_cell

        c_ad = ws.cell(row=row_idx, column=10)
        ad_url = data.get("Link_Ad_Library", "")
        if ad_url:
            c_ad.hyperlink = ad_url
            c_ad.value = "Ver no Meta ↗"
            c_ad.font = font_meta
        else:
            c_ad.value = "—"
            c_ad.font = font_body
        c_ad.alignment = Alignment(horizontal="center", vertical="center")
        c_ad.fill = fill_current
        c_ad.border = border_cell

        c_just = ws.cell(row=row_idx, column=11, value=data.get("Justificativa_Por_Que_Vende", ""))
        c_just.font = font_body
        c_just.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        c_just.fill = fill_current
        c_just.border = border_cell

    col_widths = {1: 6, 2: 13, 3: 24, 4: 26, 5: 25, 6: 38, 7: 14, 8: 18, 9: 16, 10: 16, 11: 55}
    for col_idx, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.auto_filter.ref = f"A4:K{len(rows) + 4}"
    ws.freeze_panes = "A5"

    wb.save(XLSX_OUTPUT)
    print(f"[✓] {XLSX_OUTPUT} gerado com sucesso!")

if __name__ == "__main__":
    generate_formatted_excel()
