import subprocess
import json
from pathlib import Path

REFMINER = "C:/RM/bin/RefactoringMiner.bat"
REPO_DIR = "commons-lang-repo"
WORK_DIR = "C:/farah"

PARES = [
    ("LANG_3_1",               "LANG_3_2",               "3.1",  "3.2"),
    ("LANG_3_2",               "LANG_3_3",               "3.2",  "3.3"),
    ("LANG_3_3",               "LANG_3_4",               "3.3",  "3.4"),
    ("LANG_3_4",               "LANG_3_5",               "3.4",  "3.5"),
    ("LANG_3_5",               "LANG_3_6",               "3.5",  "3.6"),
    ("LANG_3_6",               "LANG_3_7",               "3.6",  "3.7"),
    ("LANG_3_7",               "LANG_3_8",               "3.7",  "3.8"),
    ("LANG_3_8",               "LANG_3_8_1",             "3.8",  "3.8.1"),
    ("LANG_3_8_1",             "commons-lang-3.9",       "3.8.1","3.9"),
    ("commons-lang-3.9",       "rel/commons-lang-3.10",  "3.9",  "3.10"),
    ("rel/commons-lang-3.10",  "rel/commons-lang-3.11",  "3.10", "3.11"),
    ("rel/commons-lang-3.11",  "rel/commons-lang-3.12.0","3.11", "3.12"),
    ("rel/commons-lang-3.12.0","rel/commons-lang-3.13.0","3.12", "3.13"),
    ("rel/commons-lang-3.13.0","rel/commons-lang-3.14.0","3.13", "3.14"),
    ("rel/commons-lang-3.14.0","rel/commons-lang-3.15.0","3.14", "3.15"),
    ("rel/commons-lang-3.15.0","rel/commons-lang-3.16.0","3.15", "3.16"),
    ("rel/commons-lang-3.16.0","rel/commons-lang-3.17.0","3.16", "3.17"),
    ("rel/commons-lang-3.17.0","rel/commons-lang-3.18.0","3.17", "3.18"),
    ("rel/commons-lang-3.18.0","rel/commons-lang-3.19.0","3.18", "3.19"),
    ("rel/commons-lang-3.19.0","rel/commons-lang-3.20.0","3.19", "3.20"),
]

Path(f"{WORK_DIR}/refatoracoes").mkdir(exist_ok=True)


def tag_para_hash(tag: str) -> str:
    resultado = subprocess.run(
        ["git", "-C", f"{WORK_DIR}/{REPO_DIR}", "rev-list", "-n", "1", tag],
        capture_output=True, text=True
    )
    return resultado.stdout.strip()


for tag_a, tag_b, v_a, v_b in PARES:
    saida = Path(f"{WORK_DIR}/refatoracoes/{v_a.replace('.','_')}_para_{v_b.replace('.','_')}.json")
    if saida.exists():
        print(f"[SKIP] {v_a}→{v_b}")
        continue

    print(f"[→] RefactoringMiner {v_a} → {v_b}...")

    hash_a = tag_para_hash(tag_a)
    hash_b = tag_para_hash(tag_b)

    if not hash_a or not hash_b:
        print(f"[ERRO] {v_a}→{v_b}: tags não resolvidas")
        continue

    saida_str = str(saida).replace("\\", "/")
    cmd = f'"{REFMINER}" -bc {REPO_DIR} {hash_a} {hash_b} -json {saida_str}'

    resultado = subprocess.run(
        cmd,
        capture_output=True, text=True,
        cwd=WORK_DIR,
        shell=True
    )

    if saida.exists():
        with open(saida, encoding="utf-8") as f:
            dados = json.load(f)
        total = sum(len(c["refactorings"]) for c in dados.get("commits", []))
        print(f"[OK] {v_a}→{v_b}: {total} refatorações")
    else:
        print(f"[ERRO] {v_a}→{v_b}: {resultado.stderr[-300:]}")