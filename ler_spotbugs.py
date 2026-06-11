import xml.etree.ElementTree as ET
import csv
from pathlib import Path

linhas = []
resumo = []

for xml_file in sorted(Path("bugs").glob("*.xml")):
    versao = xml_file.stem.replace("_bugs", "").replace("v", "")
    
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        bugs_versao = []
        for bug in root.findall("BugInstance"):
            tipo      = bug.get("type", "")
            categoria = bug.get("category", "")
            prioridade = bug.get("priority", "")
            rank      = bug.get("rank", "")
            
            classe_el = bug.find("Class")
            classe = classe_el.get("classname", "") if classe_el is not None else ""
            
            descricao = bug.findtext("LongMessage", "")
            
            bugs_versao.append({
                "versao":     versao,
                "tipo":       tipo,
                "categoria":  categoria,
                "prioridade": prioridade,
                "rank":       rank,
                "classe":     classe,
                "descricao":  descricao,
            })

        linhas.extend(bugs_versao)

        from collections import Counter
        por_cat = Counter(b["categoria"] for b in bugs_versao)
        por_pri = Counter(b["prioridade"] for b in bugs_versao)

        resumo.append({
            "versao":       versao,
            "total":        len(bugs_versao),
            "CORRECTNESS":  por_cat.get("CORRECTNESS", 0),
            "SECURITY":     por_cat.get("SECURITY", 0),
            "PERFORMANCE":  por_cat.get("PERFORMANCE", 0),
            "BAD_PRACTICE": por_cat.get("BAD_PRACTICE", 0),
            "STYLE":        por_cat.get("STYLE", 0),
            "EXPERIMENTAL": por_cat.get("EXPERIMENTAL", 0),
            "HIGH":         por_pri.get("1", 0),
            "MEDIUM":       por_pri.get("2", 0),
            "LOW":          por_pri.get("3", 0),
        })

        print(f"[OK] v{versao}: {len(bugs_versao)} bugs")

    except Exception as e:
        print(f"[ERRO] {xml_file.name}: {e}")

Path("bugs").mkdir(exist_ok=True)
with open("bugs/bugs_consolidado.csv", "w", newline="", encoding="utf-8") as f:
    campos = ["versao","tipo","categoria","prioridade","rank","classe","descricao"]
    w = csv.DictWriter(f, fieldnames=campos)
    w.writeheader()
    w.writerows(linhas)

with open("bugs/bugs_resumo.csv", "w", newline="", encoding="utf-8") as f:
    campos = ["versao","total","CORRECTNESS","SECURITY","PERFORMANCE",
              "BAD_PRACTICE","STYLE","EXPERIMENTAL","HIGH","MEDIUM","LOW"]
    w = csv.DictWriter(f, fieldnames=campos)
    w.writeheader()
    w.writerows(resumo)

print(f"\nTotal: {len(linhas)} bugs em {len(resumo)} versões")