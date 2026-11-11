import argparse
from pathlib import Path
import pandas as pd
from openpyxl.styles import Font, PatternFill

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", required=True, help="comments.csv가 있는 폴더")
    args = parser.parse_args()

    csv_path = Path(args.folder) / "comments.csv"
    if not csv_path.exists():
        print(f"오류: {csv_path} 를 찾을 수 없습니다.")
        return

    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    out_path = csv_path.with_suffix(".xlsx")

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="comments")
        ws = writer.sheets["comments"]
        widths = {"A": 14, "B": 28, "C": 60, "D": 22, "E": 12, "F": 12, "G": 28}
        for col, w in widths.items():
            ws.column_dimensions[col].width = w
        fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        for cell in ws[1]:
            cell.font = Font(bold=True, name="Arial")
            cell.fill = fill
        ws.freeze_panes = "A2"
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name="Arial")

    print(f"완료: {out_path} ({len(df)}행)")

if __name__ == "__main__":
    main()