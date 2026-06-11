import json
import csv
from pathlib import Path
from collections import defaultdict

linhas = []
resumo = []

for json_file in sorted(Path("refatoracoes").glob("*.json")):
    nome = json_file.stem 
    partes = nome.split("_para_")
    v_a = partes[0].replace("_", ".")
    v_b = partes[1].replace("_", ".") if len(partes) > 1 else ""

    with open(json_file, encoding="utf-8") as f:
        dados = json.load(f)

    por_tipo = defaultdict(int)
    for commit in dados.get("commits", []):
        for refat in commit.get("refactorings", []):
            tipo = refat.get("type", "")
            por_tipo[tipo] += 1
            linhas.append({
                "versao_origem":  v_a,
                "versao_destino": v_b,
                "tipo":           tipo,
                "descricao":      refat.get("description", ""),
            })

    resumo.append({
        "versao_origem":  v_a,
        "versao_destino": v_b,
        "total":          sum(por_tipo.values()),
        **por_tipo
    })

with open("refatoracoes/refatoracoes_todas.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["versao_origem","versao_destino","tipo","descricao"])
    w.writeheader()
    w.writerows(linhas)

print(f"Total: {len(linhas)} refatorações")