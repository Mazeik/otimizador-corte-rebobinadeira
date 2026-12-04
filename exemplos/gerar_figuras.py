"""
Gera as figuras usadas no README (pasta docs/img/).

    python exemplos/gerar_figuras.py

Leva cerca de 2 minutos: o caso com custo de troca usa 120 s de solver
para chegar ao plano ótimo (2 ajustes de faca).
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera arquivos sem abrir janela
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from otimizador_corte import Configuracao, ler_pedidos_csv, otimizar  # noqa: E402

SAIDA = RAIZ / "docs" / "img"

# Paleta categórica validada para daltonismo (ordem fixa: 1 cor por largura).
CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
CINZA_APARA = "#d6d5d0"
CINZA_SIMPLES = "#9b9a95"
TEXTO = "#0b0b0b"
TEXTO_2 = "#52514e"
FUNDO = "#fcfcfb"

plt.rcParams.update(
    {
        "font.size": 10,
        "axes.edgecolor": "#c3c2b7",
        "axes.labelcolor": TEXTO_2,
        "xtick.color": TEXTO_2,
        "ytick.color": TEXTO,
        "figure.facecolor": FUNDO,
        "axes.facecolor": FUNDO,
    }
)


# Textos das figuras em cada idioma. O número em inglês usa ponto decimal.
TEXTOS = {
    "pt": {
        "padrao": "Padrão {n}\n{r} bobinas",
        "eixo_padroes": "posição na bobina-mãe (mm) — números = largura da tira; cinza = refile + apara",
        "titulo_padroes": "Plano ótimo: {b} bobinas de {w} mm, perda {p}%, {t} ajustes de faca",
        "simples": "Corte simples",
        "otimizado": "Otimizado",
        "eixo_perda": "perda (% da largura da bobina-mãe)",
        "titulo_perda": "Perda de papel: corte simples × otimizado (dados fictícios)",
        "decimal": ",",
        "sufixo": "",
        "cenarios": ["Bobina 500 mm", "Bobina 1100 mm", "Bobinas 500/800/1100 mm"],
    },
    "en": {
        "padrao": "Pattern {n}\n{r} rolls",
        "eixo_padroes": "position on parent roll (mm) — numbers = strip width; gray = edge trim + waste",
        "titulo_padroes": "Optimal plan: {b} rolls of {w} mm, {p}% loss, {t} knife setups",
        "simples": "Simple cutting",
        "otimizado": "Optimized",
        "eixo_perda": "loss (% of parent roll width)",
        "titulo_perda": "Paper loss: simple vs. optimized cutting (fictitious data)",
        "decimal": ".",
        "sufixo": "_en",
        "cenarios": ["500 mm roll", "1100 mm roll", "500/800/1100 mm rolls"],
    },
}


def numero(valor, t):
    return f"{valor:.1f}".replace(".", t["decimal"])


def figura_padroes(res, cfg, larguras_pedido, arquivo, t):
    """Desenha cada padrão como uma barra: tiras coloridas por largura, apara em cinza."""
    cor = {w: CORES[i % len(CORES)] for i, w in enumerate(sorted(larguras_pedido, reverse=True))}
    fig, ax = plt.subplots(figsize=(10, 1.1 * len(res.planos) + 1.2))
    for i, p in enumerate(res.planos):
        x = 0
        ax.barh(i, cfg.refile_mm, left=x, color=CINZA_APARA, height=0.6)
        x += cfg.refile_mm
        for w, k in sorted(p.padrao.items(), reverse=True):
            for _ in range(k):
                # edgecolor = cor do fundo: cria o espaço de 2 px entre as tiras
                ax.barh(i, w, left=x, color=cor[w], edgecolor=FUNDO, linewidth=2, height=0.6)
                ax.text(x + w / 2, i, str(w), ha="center", va="center", fontsize=8, color=TEXTO)
                x += w
        ax.barh(i, p.largura_bobina_mm - x, left=x, color=CINZA_APARA, height=0.6)
    ax.set_yticks(range(len(res.planos)))
    ax.set_yticklabels(
        [t["padrao"].format(n=i + 1, r=p.repeticoes) for i, p in enumerate(res.planos)]
    )
    ax.invert_yaxis()
    ax.set_xlim(0, max(cfg.larguras_bobina))
    ax.set_xlabel(t["eixo_padroes"])
    titulo = t["titulo_padroes"].format(
        b=res.bobinas_mae, w=cfg.larguras_bobina[0],
        p=numero(res.perda_percentual, t), t=res.trocas_de_faca,
    )
    ax.set_title(titulo, loc="left", color=TEXTO)
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=150)
    plt.close(fig)


def figura_comparacao(linhas, arquivo, t):
    """Barras horizontais agrupadas: perda do corte simples x otimizado em cada cenário."""
    fig, ax = plt.subplots(figsize=(9, 3.6))
    altura = 0.36
    for i, (nome, simples, otim) in enumerate(linhas):
        ax.barh(i - altura / 2, simples, height=altura, color=CINZA_SIMPLES, edgecolor=FUNDO, linewidth=2,
                label=t["simples"] if i == 0 else None)
        ax.barh(i + altura / 2, otim, height=altura, color=CORES[0], edgecolor=FUNDO, linewidth=2,
                label=t["otimizado"] if i == 0 else None)
        ax.text(simples + 0.15, i - altura / 2, numero(simples, t) + "%", va="center", color=TEXTO_2)
        ax.text(otim + 0.15, i + altura / 2, numero(otim, t) + "%", va="center", color=TEXTO)
    ax.set_yticks(range(len(linhas)))
    ax.set_yticklabels([n for n, _, _ in linhas])
    ax.invert_yaxis()
    ax.set_xlabel(t["eixo_perda"])
    ax.set_title(t["titulo_perda"], loc="left", color=TEXTO)
    ax.legend(frameon=False, loc="lower right")
    ax.xaxis.grid(True, color="#e8e7e3")
    ax.set_axisbelow(True)
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=150)
    plt.close(fig)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    pedidos = ler_pedidos_csv(RAIZ / "dados" / "pedidos_exemplo.csv")
    larguras = {p.largura_mm for p in pedidos}

    # Figura 1: plano com menos trocas de faca (bobina de 1100 mm).
    cfg = Configuracao(largura_bobina_mm=1100, refile_mm=8, custo_troca=1, tempo_limite_s=120)
    plano = otimizar(pedidos, cfg)  # resolve uma vez e desenha nos dois idiomas

    # Figura 2: comparação nos cenários do README.
    cenarios = [
        Configuracao(largura_bobina_mm=500, refile_mm=5),
        Configuracao(largura_bobina_mm=1100, refile_mm=8),
        Configuracao(largura_bobina_mm=[500, 800, 1100], refile_mm=8),
    ]
    resultados = [otimizar(pedidos, c) for c in cenarios]

    for t in TEXTOS.values():
        figura_padroes(plano, cfg, larguras, SAIDA / f"padroes_corte{t['sufixo']}.png", t)
        linhas = [
            (nome, r.comparacao["simples_perda_pct"], r.perda_percentual)
            for nome, r in zip(t["cenarios"], resultados)
        ]
        figura_comparacao(linhas, SAIDA / f"comparacao_perda{t['sufixo']}.png", t)
    print(f"Figuras salvas em {SAIDA}")


if __name__ == "__main__":
    main()
