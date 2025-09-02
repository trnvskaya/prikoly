import pandas as pd
import sys

def mapuj_skoly(data_file, skoly_file="Skoly.xlsx", output_file="vystup.xlsx"):
    # 1) načteme data o školách
    skoly = pd.read_excel(skoly_file)
    skoly["RED_IZO"] = skoly["RED_IZO"].astype(str).str.strip()

    redizo_cols = ["ss1_redizo","ss2_redizo","ss3_redizo","ss4_redizo","ss5_redizo"]

    # 2) načteme všechny listy z datového souboru
    xls = pd.ExcelFile(data_file)

    with pd.ExcelWriter(output_file, engine="xlsxwriter") as writer:
        for sheet in xls.sheet_names:
            data = pd.read_excel(xls, sheet_name=sheet)

            for col in redizo_cols:
                if col not in data.columns:
                    continue

                # převod RED_IZO na string
                data[col] = (
                    pd.to_numeric(data[col], errors="coerce")
                    .fillna(-1)
                    .astype(int)
                    .astype(str)
                    .replace("-1", pd.NA)
                )

                # merge podle RED_IZO
                data = data.merge(
                    skoly[["RED_IZO", "Plný název", "Kraj", "Kapacita"]],
                    left_on=col,
                    right_on="RED_IZO",
                    how="left",
                    suffixes=("", f"_{col}")
                ).drop(columns=["RED_IZO"])

                # přejmenování sloupců
                data.rename(columns={
                    "Plný název": f"{col}_nazev",
                    "Kraj": f"{col}_kraj",
                    "Kapacita": f"{col}_kapacita"
                }, inplace=True)

            # 3) uložení listu zpět do výsledného souboru
            data.to_excel(writer, sheet_name=sheet, index=False)

    print(f"Hotovo! Výstup uložen do: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Použití: python mapovani_skoly.py <vstupni_soubor.xlsx>")
    else:
        mapuj_skoly(sys.argv[1])
