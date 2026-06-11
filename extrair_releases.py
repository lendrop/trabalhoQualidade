import subprocess
import tarfile
import io
from pathlib import Path

REPO = Path("commons-lang-repo")

RELEASES = [
    ("LANG_3_1",               "3.1"),
    ("LANG_3_2",               "3.2"),
    ("LANG_3_3",               "3.3"),
    ("LANG_3_4",               "3.4"),
    ("LANG_3_5",               "3.5"),
    ("LANG_3_6",               "3.6"),
    ("LANG_3_7",               "3.7"),
    ("LANG_3_8",               "3.8"),
    ("LANG_3_8_1",             "3.8.1"),
    ("commons-lang-3.9",       "3.9"),
    ("rel/commons-lang-3.10",  "3.10"),
    ("rel/commons-lang-3.11",  "3.11"),
    ("rel/commons-lang-3.12.0","3.12"),
    ("rel/commons-lang-3.13.0","3.13"),
    ("rel/commons-lang-3.14.0","3.14"),
    ("rel/commons-lang-3.15.0","3.15"),
    ("rel/commons-lang-3.16.0","3.16"),
    ("rel/commons-lang-3.17.0","3.17"),
    ("rel/commons-lang-3.18.0","3.18"),
    ("rel/commons-lang-3.19.0","3.19"),
    ("rel/commons-lang-3.20.0","3.20"),
]

for tag, versao in RELEASES:
    destino = Path(f"releases/v{versao}")
    if destino.exists():
        print(f"[SKIP] {versao} já extraída")
        continue

    destino.mkdir(parents=True)
    resultado = subprocess.run(
        ["git", "--git-dir", str(REPO / ".git"), "archive", tag],
        capture_output=True
    )

    if resultado.returncode == 0:
        tar = tarfile.open(fileobj=io.BytesIO(resultado.stdout))
        tar.extractall(destino, filter="data")
        print(f"[OK] {versao} extraída em {destino}")
    else:
        print(f"[ERRO] {versao}: {resultado.stderr.decode()}")