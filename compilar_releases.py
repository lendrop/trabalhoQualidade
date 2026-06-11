import subprocess
from pathlib import Path

for pasta_release in sorted(Path("releases").iterdir()):
    versao = pasta_release.name
    pom = pasta_release / "pom.xml"

    if not pom.exists():
        print(f"[SKIP] {versao} sem pom.xml")
        continue

    print(f"[→] Compilando {versao}...")
    resultado = subprocess.run(
        ["mvn.cmd", "compile", "-q", "-DskipTests",
            "--no-transfer-progress",
            "-Dmaven.compiler.source=8",
            "-Dmaven.compiler.target=8"],
        cwd=str(pasta_release),
        capture_output=True, text=True
    )

    if resultado.returncode == 0:
        print(f"[OK] {versao} compilado")
    else:
        print(f"[ERRO] {versao}")
        print("STDERR:", resultado.stderr[-800:])
        print("STDOUT:", resultado.stdout[-800:])