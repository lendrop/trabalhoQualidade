import pandas as pd
from pathlib import Path

todos = []

for pasta in sorted(Path("metricas_ck").iterdir()):
    versao = pasta.name.replace("v", "")
    arquivo = pasta / "class.csv"
    if arquivo.exists():
        df = pd.read_csv(arquivo)
        df["versao"] = versao
        todos.append(df)
        print(f"[OK] {versao}: {len(df)} classes")

consolidado = pd.concat(todos, ignore_index=True)
consolidado.to_csv("metricas_ck/ck_consolidado.csv", index=False, encoding="utf-8")
print(f"\nTotal: {len(consolidado)} registros")
print("Colunas disponíveis:", list(consolidado.columns))