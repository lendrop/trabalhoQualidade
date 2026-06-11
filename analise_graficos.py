#!/usr/bin/env python3

import json
import warnings
from pathlib import Path
from collections import defaultdict

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
from scipy import stats as modulo_stats
from datetime import datetime

warnings.filterwarnings("ignore")

# ─── Configuração ─────────────────────────────────────────────────────────────

PALETA = {
    "primario":   "#2563EB",
    "secundario": "#16A34A",
    "perigo":     "#DC2626",
    "aviso":      "#D97706",
    "roxo":       "#7C3AED",
    "cinza":      "#6B7280",
}

sns.set_theme(style="whitegrid", font_scale=1.1)
plt.rcParams.update({
    "figure.dpi":      150,
    "savefig.dpi":     150,
    "font.family":     "DejaVu Sans",
    "axes.spines.top":    False,
    "axes.spines.right":  False,
})

BASE    = Path(__file__).parent
ANALISE = BASE / "analise"
GRAFICOS = ANALISE / "graficos"
GRAFICOS.mkdir(parents=True, exist_ok=True)

ORDEM_VERSOES = [
    "3.1","3.2","3.3","3.4","3.5","3.6","3.7",
    "3.8","3.8.1","3.9","3.10","3.11","3.12",
    "3.13","3.14","3.15","3.16","3.17","3.18","3.19","3.20"
]

# Colunas do CK real (minúsculas)
METRICAS_CK = ["wmc", "dit", "noc", "cbo", "lcom", "rfc", "loc"]
METRICAS_LABEL = {
    "wmc":  "WMC",
    "dit":  "DIT",
    "noc":  "NOC",
    "cbo":  "CBO",
    "lcom": "LCOM",
    "rfc":  "RFC",
    "loc":  "LOC",
}

# ─── Carregamento ──────────────────────────────────────────────────────────────

def carregar_ck() -> pd.DataFrame:
    caminho = BASE / "metricas_ck" / "ck_consolidado.csv"
    if not caminho.exists():
        print(f"AVISO: {caminho} não encontrado.")
        return pd.DataFrame()

    df = pd.read_csv(caminho, low_memory=False, sep=";")

    # Renomear para garantir consistência
    df.columns = [c.lower().strip() for c in df.columns]

    # Filtrar apenas classes de produção (excluir testes)
    if "file" in df.columns:
        df = df[~df["file"].str.lower().str.contains("test", na=False)]

    # Converter métricas para numérico
    for m in METRICAS_CK:
        if m in df.columns:
            df[m] = pd.to_numeric(df[m], errors="coerce")

    # Garantir coluna versao
    if "versao" not in df.columns:
        print("ERRO: coluna 'versao' não encontrada no CSV do CK.")
        return pd.DataFrame()

    df["versao"] = df["versao"].astype(str)
    df["versao_cat"] = pd.Categorical(df["versao"], categories=ORDEM_VERSOES, ordered=True)
    return df


def carregar_bugs() -> pd.DataFrame:
    caminho = BASE / "bugs" / "bugs_resumo.csv"
    if not caminho.exists():
        print(f"AVISO: {caminho} não encontrado.")
        return pd.DataFrame()

    df = pd.read_csv(caminho)
    df["versao"] = df["versao"].astype(str)
    df["versao_cat"] = pd.Categorical(df["versao"], categories=ORDEM_VERSOES, ordered=True)
    return df.sort_values("versao_cat").reset_index(drop=True)


def carregar_refatoracoes() -> pd.DataFrame:
    pasta = BASE / "refatoracoes"
    if not pasta.exists():
        print(f"AVISO: pasta {pasta} não encontrada.")
        return pd.DataFrame()

    resumos = []
    for json_file in sorted(pasta.glob("*.json")):
        nome = json_file.stem  # ex: 3_1_para_3_2
        partes = nome.split("_para_")
        if len(partes) != 2:
            continue
        v_a = partes[0].replace("_", ".")
        v_b = partes[1].replace("_", ".")

        try:
            with open(json_file, encoding="utf-8") as f:
                dados = json.load(f)
        except Exception as e:
            print(f"  Erro ao ler {json_file.name}: {e}")
            continue

        por_tipo = defaultdict(int)
        for commit in dados.get("commits", []):
            for refat in commit.get("refactorings", []):
                tipo = refat.get("type", "Outro")
                por_tipo[tipo] += 1

        total = sum(por_tipo.values())
        resumos.append({
            "versao_origem":         v_a,
            "versao_destino":        v_b,
            "total":                 total,
            "Extract Method":        por_tipo.get("Extract Method", 0),
            "Rename Method":         por_tipo.get("Rename Method", 0),
            "Inline Method":         por_tipo.get("Inline Method", 0),
            "Move Method":           por_tipo.get("Move Method", 0),
            "Rename Class":          por_tipo.get("Rename Class", 0),
            "Move Class":            por_tipo.get("Move Class", 0),
            "Extract Class":         por_tipo.get("Extract Class", 0),
            "Rename Variable":       por_tipo.get("Rename Variable", 0),
            "Extract Variable":      por_tipo.get("Extract Variable", 0),
            "Change Parameter Type": por_tipo.get("Change Parameter Type", 0),
        })

    if not resumos:
        return pd.DataFrame()

    df = pd.DataFrame(resumos)
    # Ordenar pelos pares de versão
    df["v_a_cat"] = pd.Categorical(df["versao_origem"], categories=ORDEM_VERSOES, ordered=True)
    df = df.sort_values("v_a_cat").reset_index(drop=True)
    df = df.drop(columns=["v_a_cat"])
    return df


# ─── Estatísticas CK ──────────────────────────────────────────────────────────

def calcular_stats_ck(df: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for versao in ORDEM_VERSOES:
        sub = df[df["versao"] == versao]
        if sub.empty:
            continue
        linha = {"versao": versao, "n_classes": len(sub)}
        for m in METRICAS_CK:
            if m not in sub.columns:
                continue
            s = sub[m].dropna()
            if s.empty:
                continue
            linha[f"{m}_media"]   = round(s.mean(),   2)
            linha[f"{m}_mediana"] = round(s.median(), 2)
            linha[f"{m}_desvio"]  = round(s.std(),    2)
            linha[f"{m}_min"]     = round(s.min(),    2)
            linha[f"{m}_max"]     = round(s.max(),    2)
            linha[f"{m}_q1"]      = round(s.quantile(0.25), 2)
            linha[f"{m}_q3"]      = round(s.quantile(0.75), 2)
        linhas.append(linha)
    return pd.DataFrame(linhas)


# ─── Gráfico 1: WMC, RFC, LOC ─────────────────────────────────────────────────

def grafico_evolucao_principal(stats: pd.DataFrame):
    if stats.empty:
        return
    fig, eixos = plt.subplots(3, 1, figsize=(14, 12), sharex=True)
    fig.suptitle("Apache Commons Lang – Evolução das Métricas CK\n(Médias por Release, apenas classes de produção)",
                 fontsize=13, fontweight="bold", y=0.98)

    info = [
        ("wmc", "WMC – Weighted Methods per Class",  PALETA["primario"]),
        ("rfc", "RFC – Response For a Class",         PALETA["secundario"]),
        ("loc", "LOC – Lines of Code (média/classe)", PALETA["aviso"]),
    ]

    for ax, (m, titulo, cor) in zip(eixos, info):
        col = f"{m}_media"
        if col not in stats.columns:
            continue
        x = range(len(stats))
        y = stats[col].values

        ax.plot(x, y, marker="o", color=cor, linewidth=2, markersize=6, zorder=3)
        ax.fill_between(x, y, alpha=0.12, color=cor)

        if len(y) > 2:
            z = np.polyfit(x, y, 1)
            p = np.poly1d(z)
            ax.plot(x, p(x), "--", color=cor, alpha=0.5, linewidth=1.5,
                    label=f"Tendência (slope={z[0]:.2f})")
            ax.legend(fontsize=9)

        ax.set_ylabel(METRICAS_LABEL[m], fontsize=11, fontweight="bold")
        ax.set_title(titulo, fontsize=10, pad=4)
        ax.set_xticks(range(len(stats)))
        ax.set_xticklabels(stats["versao"].values, rotation=45, ha="right", fontsize=9)

        idx_max = np.argmax(y)
        idx_min = np.argmin(y)
        ax.annotate(f"máx={y[idx_max]:.1f}", xy=(idx_max, y[idx_max]),
                    xytext=(5, 8), textcoords="offset points", fontsize=8, color=cor)
        ax.annotate(f"mín={y[idx_min]:.1f}", xy=(idx_min, y[idx_min]),
                    xytext=(5, -14), textcoords="offset points", fontsize=8, color=PALETA["cinza"])

    plt.tight_layout(rect=[0, 0, 1, 0.97])
    saida = GRAFICOS / "01_ck_wmc_rfc_loc.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 2: DIT, NOC, CBO, LCOM ─────────────────────────────────────────

def grafico_evolucao_secundaria(stats: pd.DataFrame):
    if stats.empty:
        return
    fig, eixos = plt.subplots(2, 2, figsize=(16, 10))
    fig.suptitle("Apache Commons Lang – Evolução DIT, NOC, CBO, LCOM",
                 fontsize=13, fontweight="bold")

    info = [
        ("dit",  "DIT – Depth of Inheritance Tree",     PALETA["roxo"],       eixos[0][0]),
        ("noc",  "NOC – Number of Children",            PALETA["secundario"], eixos[0][1]),
        ("cbo",  "CBO – Coupling Between Objects",      PALETA["perigo"],     eixos[1][0]),
        ("lcom", "LCOM – Lack of Cohesion of Methods",  PALETA["aviso"],      eixos[1][1]),
    ]

    for m, titulo, cor, ax in info:
        col = f"{m}_media"
        if col not in stats.columns:
            ax.set_visible(False)
            continue
        x  = range(len(stats))
        y  = stats[col].values
        q1 = stats[f"{m}_q1"].values if f"{m}_q1" in stats.columns else np.zeros(len(stats))
        q3 = stats[f"{m}_q3"].values if f"{m}_q3" in stats.columns else np.zeros(len(stats))

        ax.plot(x, y, marker="s", color=cor, linewidth=2, markersize=5)
        ax.fill_between(x, q1, q3, alpha=0.15, color=cor, label="IQR (Q1–Q3)")
        ax.set_title(titulo, fontsize=10, fontweight="bold")
        ax.set_ylabel(f"Média {METRICAS_LABEL[m]}", fontsize=9)
        ax.set_xticks(range(len(stats)))
        ax.set_xticklabels(stats["versao"].values, rotation=45, ha="right", fontsize=8)
        ax.legend(fontsize=8)

    plt.tight_layout()
    saida = GRAFICOS / "02_ck_dit_noc_cbo_lcom.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 3: Boxplot WMC ───────────────────────────────────────────────────

def grafico_boxplot_wmc(df: pd.DataFrame):
    if df.empty or "wmc" not in df.columns:
        return
    versoes = [v for v in ORDEM_VERSOES if v in df["versao"].values]
    dados   = [df[df["versao"] == v]["wmc"].dropna().values for v in versoes]

    fig, ax = plt.subplots(figsize=(16, 7))
    bp = ax.boxplot(dados, patch_artist=True, notch=False,
                    medianprops=dict(color="white", linewidth=2),
                    showfliers=True, flierprops=dict(marker=".", alpha=0.3, markersize=4))

    cores = plt.cm.Blues(np.linspace(0.35, 0.85, len(versoes)))
    for patch, cor in zip(bp["boxes"], cores):
        patch.set_facecolor(cor)

    ax.set_title("Distribuição de WMC por Release\n(apenas classes de produção)",
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("Versão", fontsize=11)
    ax.set_ylabel("WMC (Weighted Methods per Class)", fontsize=11)
    ax.set_xticks(range(1, len(versoes) + 1))
    ax.set_xticklabels(versoes, rotation=45, ha="right", fontsize=9)

    plt.tight_layout()
    saida = GRAFICOS / "03_boxplot_wmc.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 4: Heatmap correlação ───────────────────────────────────────────

def grafico_heatmap_correlacao(df: pd.DataFrame):
    if df.empty:
        return
    cols = [m for m in METRICAS_CK if m in df.columns]
    corr = df[cols].dropna().corr(method="pearson")

    labels = [METRICAS_LABEL[m] for m in cols]
    corr.index   = labels
    corr.columns = labels

    fig, ax = plt.subplots(figsize=(9, 8))
    mascara = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(corr, mask=~mascara, annot=True, fmt=".2f",
                cmap="RdYlGn", center=0, vmin=-1, vmax=1,
                square=True, linewidths=0.5, ax=ax,
                annot_kws={"size": 10})
    ax.set_title("Correlação de Pearson entre Métricas CK\n(todas as releases, classes de produção)",
                 fontsize=12, fontweight="bold", pad=15)
    plt.tight_layout()
    saida = GRAFICOS / "04_correlacao_metricas.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 5: Bugs por categoria ───────────────────────────────────────────

def grafico_evolucao_bugs(bugs: pd.DataFrame):
    if bugs.empty:
        return
    cats  = ["CORRECTNESS", "SECURITY", "PERFORMANCE", "BAD_PRACTICE", "STYLE"]
    cores = [PALETA["aviso"], PALETA["perigo"], PALETA["primario"],
             PALETA["cinza"], PALETA["roxo"]]
    cats  = [c for c in cats if c in bugs.columns]

    fig, ax = plt.subplots(figsize=(14, 6))
    x = range(len(bugs))
    for cat, cor in zip(cats, cores):
        ax.plot(x, bugs[cat].values, marker="o", label=cat,
                linewidth=2, markersize=6, color=cor)

    ax.set_title("Evolução de Defeitos por Categoria — Apache Commons Lang",
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("Versão", fontsize=11)
    ax.set_ylabel("Quantidade de Defeitos", fontsize=11)
    ax.set_xticks(range(len(bugs)))
    ax.set_xticklabels(bugs["versao"].values, rotation=45, ha="right", fontsize=9)
    ax.legend(title="Categoria", fontsize=10)

    plt.tight_layout()
    saida = GRAFICOS / "05_bugs_por_categoria.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 6: Bugs por prioridade (empilhado) ──────────────────────────────

def grafico_bugs_prioridade(bugs: pd.DataFrame):
    if bugs.empty:
        return
    prios = ["HIGH", "MEDIUM", "LOW"]
    cores = [PALETA["perigo"], PALETA["aviso"], PALETA["secundario"]]
    prios = [p for p in prios if p in bugs.columns]

    fig, ax = plt.subplots(figsize=(14, 6))
    x    = range(len(bugs))
    base = np.zeros(len(bugs))

    for prio, cor in zip(prios, cores):
        vals = bugs[prio].fillna(0).values
        ax.bar(x, vals, bottom=base, label=prio, color=cor, alpha=0.85)
        base += vals

    ax.set_title("Bugs por Prioridade por Release (Empilhado)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Versão", fontsize=11)
    ax.set_ylabel("Quantidade", fontsize=11)
    ax.set_xticks(range(len(bugs)))
    ax.set_xticklabels(bugs["versao"].values, rotation=45, ha="right", fontsize=9)
    ax.legend(title="Prioridade", fontsize=10)

    plt.tight_layout()
    saida = GRAFICOS / "06_bugs_prioridade_empilhado.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 7: Refatorações por tipo ────────────────────────────────────────

def grafico_refatoracoes_por_tipo(refat: pd.DataFrame):
    if refat.empty:
        return
    tipos = ["Extract Method", "Rename Method", "Inline Method",
             "Move Method", "Extract Class", "Rename Variable",
             "Change Parameter Type"]
    tipos = [t for t in tipos if t in refat.columns]

    fig, ax = plt.subplots(figsize=(16, 7))
    x       = np.arange(len(refat))
    largura = 0.11
    cores   = list(PALETA.values())

    for i, t in enumerate(tipos):
        vals   = refat[t].fillna(0).values
        offset = (i - len(tipos) / 2) * largura
        ax.bar(x + offset, vals, largura,
               label=t, color=cores[i % len(cores)], alpha=0.85)

    ax.set_title("Refatorações por Tipo entre Releases Consecutivas",
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("Transição de versão", fontsize=11)
    ax.set_ylabel("Quantidade", fontsize=11)
    rotulos = [f"{r['versao_origem']}→{r['versao_destino']}" for _, r in refat.iterrows()]
    ax.set_xticks(x)
    ax.set_xticklabels(rotulos, rotation=60, ha="right", fontsize=8)
    ax.legend(title="Tipo", fontsize=8, loc="upper right")

    plt.tight_layout()
    saida = GRAFICOS / "07_refatoracoes_por_tipo.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 8: Total de refatorações ────────────────────────────────────────

def grafico_refatoracoes_total(refat: pd.DataFrame):
    if refat.empty:
        return
    rotulos = [f"{r['versao_origem']}→{r['versao_destino']}" for _, r in refat.iterrows()]
    totais  = refat["total"].fillna(0).values
    media   = np.mean(totais)

    fig, ax = plt.subplots(figsize=(14, 6))
    cores   = [PALETA["perigo"] if t >= media else PALETA["primario"] for t in totais]
    ax.bar(range(len(totais)), totais, color=cores, alpha=0.85)
    ax.axhline(media, color=PALETA["aviso"], linestyle="--", linewidth=1.5,
               label=f"Média ({media:.0f})")

    idx_max = np.argmax(totais)
    ax.annotate(f"Pico: {int(totais[idx_max])}",
                xy=(idx_max, totais[idx_max]),
                xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9, color=PALETA["perigo"])

    ax.set_title("Total de Refatorações por Par de Releases", fontsize=13, fontweight="bold")
    ax.set_xlabel("Transição de versão", fontsize=11)
    ax.set_ylabel("Total", fontsize=11)
    ax.set_xticks(range(len(rotulos)))
    ax.set_xticklabels(rotulos, rotation=55, ha="right", fontsize=8)
    ax.legend(fontsize=10)

    plt.tight_layout()
    saida = GRAFICOS / "08_refatoracoes_total.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 9: LOC × bugs ───────────────────────────────────────────────────

def grafico_loc_vs_bugs(stats: pd.DataFrame, bugs: pd.DataFrame):
    if stats.empty or bugs.empty:
        return
    cols_stats = ["versao"] + [c for c in ["loc_media", "wmc_media"] if c in stats.columns]
    merged = pd.merge(stats[cols_stats], bugs[["versao", "total"]],
                      on="versao", how="inner").dropna()
    if merged.empty:
        return

    fig, eixos = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("Correlação: Métricas CK × Total de Defeitos", fontsize=13, fontweight="bold")

    pares = []
    if "loc_media" in merged.columns:
        pares.append(("loc_media", "LOC médio por classe", PALETA["primario"]))
    if "wmc_media" in merged.columns:
        pares.append(("wmc_media", "WMC médio por classe", PALETA["roxo"]))

    for ax, (col_x, rotulo_x, cor) in zip(eixos, pares):
        x = merged[col_x].values
        y = merged["total"].values
        ax.scatter(x, y, alpha=0.7, color=cor, s=80, zorder=3)

        if len(x) > 2:
            slope, intercept, r_val, p_val, _ = modulo_stats.linregress(x, y)
            x_linha = np.linspace(x.min(), x.max(), 100)
            ax.plot(x_linha, slope * x_linha + intercept, "--", color=cor, alpha=0.6,
                    label=f"r={r_val:.2f}, p={p_val:.3f}")
            ax.legend(fontsize=9)

        for _, linha in merged.iterrows():
            ax.annotate(linha["versao"], (linha[col_x], linha["total"]),
                        fontsize=7, alpha=0.8, xytext=(3, 3), textcoords="offset points")

        ax.set_xlabel(rotulo_x, fontsize=10)
        ax.set_ylabel("Total de Defeitos", fontsize=10)
        ax.set_title(f"{rotulo_x} × Defeitos", fontsize=10)

    plt.tight_layout()
    saida = GRAFICOS / "09_correlacao_loc_bugs.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Gráfico 10: Dashboard ────────────────────────────────────────────────────

def grafico_dashboard(stats: pd.DataFrame, bugs: pd.DataFrame, refat: pd.DataFrame):
    fig = plt.figure(figsize=(18, 12))
    fig.suptitle("Dashboard de Qualidade – Apache Commons Lang\n21 Releases (3.1 → 3.20)",
                 fontsize=15, fontweight="bold", y=0.98)
    gs = gridspec.GridSpec(2, 2, hspace=0.45, wspace=0.35)

    # Painel A: WMC e LOC
    ax1 = fig.add_subplot(gs[0, 0])
    if not stats.empty and "wmc_media" in stats.columns:
        x = range(len(stats))
        ax1.plot(x, stats["wmc_media"], marker="o", color=PALETA["primario"],
                 linewidth=2, markersize=4, label="WMC")
        if "loc_media" in stats.columns:
            ax1b = ax1.twinx()
            ax1b.plot(x, stats["loc_media"], marker="s", color=PALETA["aviso"],
                      linewidth=2, markersize=4, label="LOC", linestyle="--")
            ax1b.set_ylabel("LOC", color=PALETA["aviso"])
            ax1b.legend(loc="upper right", fontsize=8)
        ax1.set_title("WMC e LOC médios por Release", fontweight="bold", fontsize=10)
        ax1.set_ylabel("WMC", color=PALETA["primario"])
        ax1.set_xticks(range(0, len(stats), 3))
        ax1.set_xticklabels(stats["versao"].values[::3], rotation=35, ha="right", fontsize=8)
        ax1.legend(loc="upper left", fontsize=8)

    # Painel B: Total de bugs
    ax2 = fig.add_subplot(gs[0, 1])
    if not bugs.empty and "total" in bugs.columns:
        ax2.bar(range(len(bugs)), bugs["total"], color=PALETA["perigo"], alpha=0.8)
        ax2.axhline(bugs["total"].mean(), color="black", linestyle="--", linewidth=1,
                    label=f"Média ({bugs['total'].mean():.0f})")
        ax2.set_title("Total de Defeitos por Release", fontweight="bold", fontsize=10)
        ax2.set_ylabel("Defeitos")
        ax2.set_xticks(range(0, len(bugs), 3))
        ax2.set_xticklabels(bugs["versao"].values[::3], rotation=35, ha="right", fontsize=8)
        ax2.legend(fontsize=8)

    # Painel C: CBO e RFC
    ax3 = fig.add_subplot(gs[1, 0])
    if not stats.empty and "cbo_media" in stats.columns:
        x = range(len(stats))
        ax3.plot(x, stats["cbo_media"], marker="^", color=PALETA["perigo"],
                 linewidth=2, markersize=4, label="CBO")
        if "rfc_media" in stats.columns:
            ax3b = ax3.twinx()
            ax3b.plot(x, stats["rfc_media"], marker="v", color=PALETA["roxo"],
                      linewidth=2, markersize=4, label="RFC", linestyle="--")
            ax3b.set_ylabel("RFC", color=PALETA["roxo"])
            ax3b.legend(loc="upper right", fontsize=8)
        ax3.set_title("Acoplamento (CBO) e Resposta (RFC)", fontweight="bold", fontsize=10)
        ax3.set_ylabel("CBO", color=PALETA["perigo"])
        ax3.set_xticks(range(0, len(stats), 3))
        ax3.set_xticklabels(stats["versao"].values[::3], rotation=35, ha="right", fontsize=8)
        ax3.legend(loc="upper left", fontsize=8)

    # Painel D: Refatorações
    ax4 = fig.add_subplot(gs[1, 1])
    if not refat.empty and "total" in refat.columns:
        ax4.bar(range(len(refat)), refat["total"], color=PALETA["secundario"], alpha=0.8)
        ax4.axhline(refat["total"].mean(), color="black", linestyle="--", linewidth=1,
                    label=f"Média ({refat['total'].mean():.0f})")
        ax4.set_title("Total de Refatorações por Transição", fontweight="bold", fontsize=10)
        ax4.set_ylabel("Refatorações")
        rotulos = [f"{r['versao_origem']}→{r['versao_destino']}" for _, r in refat.iterrows()]
        ax4.set_xticks(range(0, len(refat), 3))
        ax4.set_xticklabels(rotulos[::3], rotation=35, ha="right", fontsize=7)
        ax4.legend(fontsize=8)

    saida = GRAFICOS / "10_dashboard_resumo.png"
    plt.savefig(saida, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {saida.name}")


# ─── Testes Mann-Kendall ──────────────────────────────────────────────────────

def testes_mann_kendall(df: pd.DataFrame) -> dict:
    resultados = {}
    versoes = [v for v in ORDEM_VERSOES if v in df["versao"].values]
    if len(versoes) < 3:
        return resultados

    for m in METRICAS_CK:
        if m not in df.columns:
            continue
        medias = [df[df["versao"] == v][m].dropna().mean()
                  for v in versoes
                  if not df[df["versao"] == v][m].dropna().empty]
        if len(medias) < 3:
            continue

        n = len(medias)
        s = sum(1 if medias[j] > medias[i] else (-1 if medias[j] < medias[i] else 0)
                for i in range(n - 1) for j in range(i + 1, n))

        var_s = n * (n - 1) * (2 * n + 5) / 18
        z     = (s - np.sign(s)) / np.sqrt(var_s) if var_s > 0 else 0
        p_val = float(2 * (1 - modulo_stats.norm.cdf(abs(z))))

        resultados[METRICAS_LABEL[m]] = {
            "S":             int(s),
            "z":             round(float(z), 3),
            "p_valor":       round(p_val, 4),
            "tendencia":     "crescente" if s > 0 else ("decrescente" if s < 0 else "estável"),
            "significativo": bool(p_val < 0.05),
        }

    return resultados


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("ANÁLISE ESTATÍSTICA E GERAÇÃO DE GRÁFICOS")
    print(f"Início: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    print("\n[1] Carregando dados...")
    df_ck    = carregar_ck()
    df_bugs  = carregar_bugs()
    df_refat = carregar_refatoracoes()
    print(f"     CK:           {len(df_ck)} registros de classes")
    print(f"     Bugs:         {len(df_bugs)} releases")
    print(f"     Refatorações: {len(df_refat)} pares de versões")

    print("\n[2] Calculando estatísticas...")
    df_stats = calcular_stats_ck(df_ck) if not df_ck.empty else pd.DataFrame()
    if not df_stats.empty:
        df_stats.to_csv(ANALISE / "stats_ck.csv", index=False, encoding="utf-8")
        print(f"  ✓ stats_ck.csv ({len(df_stats)} releases)")

    print("\n[3] Gerando gráficos...")
    grafico_evolucao_principal(df_stats)
    grafico_evolucao_secundaria(df_stats)
    grafico_boxplot_wmc(df_ck)
    grafico_heatmap_correlacao(df_ck)
    grafico_evolucao_bugs(df_bugs)
    grafico_bugs_prioridade(df_bugs)
    grafico_refatoracoes_por_tipo(df_refat)
    grafico_refatoracoes_total(df_refat)
    grafico_loc_vs_bugs(df_stats, df_bugs)
    grafico_dashboard(df_stats, df_bugs, df_refat)

    print("\n[4] Testes Mann-Kendall...")
    if not df_ck.empty:
        resultados = testes_mann_kendall(df_ck)
        saida_json = ANALISE / "testes_hipotese.json"
        with open(saida_json, "w", encoding="utf-8") as f:
            json.dump(resultados, f, indent=2, ensure_ascii=False)
        print(f"  ✓ testes_hipotese.json")
        print(f"\n  {'Métrica':<8} {'Tendência':<14} {'S':>6} {'z':>7} {'p-valor':>8} {'Sig.':>5}")
        print("  " + "-" * 52)
        for m, r in resultados.items():
            sig = "✓" if r["significativo"] else "✗"
            print(f"  {m:<8} {r['tendencia']:<14} {r['S']:>6} {r['z']:>7.3f} {r['p_valor']:>8.4f} {sig:>5}")

    print(f"\n{'=' * 60}")
    print(f"✓ Gráficos em: {GRAFICOS}")
    print(f"✓ Estatísticas em: {ANALISE}")
    print(f"Fim: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)