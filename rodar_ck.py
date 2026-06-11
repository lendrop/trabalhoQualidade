import subprocess
from pathlib import Path

CK_JAR = "ck-0.7.1-SNAPSHOT-jar-with-dependencies.jar"  

for pasta_release in sorted(Path("releases").iterdir()):
    versao = pasta_release.name  
    saida = Path(f"metricas_ck/{versao}")
    saida.mkdir(parents=True, exist_ok=True)

    print(f"[→] Rodando CK em {versao}...")

    resultado = subprocess.run([
        "java", "-jar", CK_JAR,
        str(pasta_release),   
        "true",               
        "0",                  
        "false",              
        str(saida) + "\\"     
    ], capture_output=True, text=True)

    if resultado.returncode == 0:
        print(f"[OK] {versao} → {saida}")
    else:
        print(f"[ERRO] {versao}: {resultado.stderr}")