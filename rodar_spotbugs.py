import subprocess
from pathlib import Path

SPOTBUGS_JAR    = "C:/spotbugs/spotbugs-4.10.2/lib/spotbugs.jar"
FINDSECBUGS_JAR = "findsecbugs-plugin-1.14.0.jar"

for pasta_release in sorted(Path("releases").iterdir()):
    versao = pasta_release.name
    classes_dir = pasta_release / "target" / "classes"
    saida_xml   = Path(f"bugs/{versao}_bugs.xml")

    if not classes_dir.exists():
        print(f"[SKIP] {versao} sem classes compiladas")
        continue

    saida_xml.parent.mkdir(exist_ok=True)
    print(f"[→] SpotBugs em {versao}...")

    resultado = subprocess.run([
        "java", "-jar", SPOTBUGS_JAR,
        "-textui",
        "-xml:withMessages",
        f"-pluginList", FINDSECBUGS_JAR,
        "-output", str(saida_xml),
        str(classes_dir)
    ], capture_output=True, text=True)

    if saida_xml.exists():
        print(f"[OK] {versao} → {saida_xml}")
    else:
        print(f"[ERRO] {versao}: {resultado.stderr[-300:]}")