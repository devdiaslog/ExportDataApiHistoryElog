import os
import sys
import pandas as pd
from datetime import date, datetime
from pathlib import Path


def _get_exports_dir() -> str:
    """
    Retorna a pasta de destino dos relatórios.
    - Quando rodando como .exe (PyInstaller): Downloads do usuário
    - Quando rodando como script Python: subpasta 'exports' ao lado do script
    """
    if getattr(sys, "frozen", False):
        return str(Path.home() / "Downloads")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")


def export_to_excel(records: list[dict], start_date: date, end_date: date, divisao: str | None) -> str:
    """
    Exporta os registros para um arquivo Excel.

    Retorna o caminho completo do arquivo gerado.
    """
    exports_dir = _get_exports_dir()
    os.makedirs(exports_dir, exist_ok=True)

    divisao_slug = (divisao or "Todos").replace(" ", "_").replace("/", "-")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = (
        f"relatorio_{divisao_slug}"
        f"_{start_date.strftime('%Y%m%d')}"
        f"_{end_date.strftime('%Y%m%d')}"
        f"_{timestamp}.xlsx"
    )
    filepath = os.path.join(exports_dir, filename)

    df = pd.DataFrame(records)

    if df.empty:
        df = pd.DataFrame(columns=["Sem dados para o período selecionado"])

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Relatório")

        workbook = writer.book
        worksheet = writer.sheets["Relatório"]

        # Ajusta largura das colunas automaticamente
        for col_cells in worksheet.columns:
            max_length = 0
            col_letter = col_cells[0].column_letter
            for cell in col_cells:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))
            adjusted_width = min(max_length + 4, 60)
            worksheet.column_dimensions[col_letter].width = adjusted_width

        # Estiliza o cabeçalho
        from openpyxl.styles import Font, PatternFill, Alignment
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(fill_type="solid", fgColor="1F4E79")
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

    return filepath
