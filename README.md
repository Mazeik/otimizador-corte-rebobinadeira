# Paper Roll Cutting Optimizer

🇧🇷 [Versão em português](README.pt-BR.md)

[![tests](https://github.com/Mazeik/otimizador-corte-rebobinadeira/actions/workflows/testes.yml/badge.svg)](https://github.com/Mazeik/otimizador-corte-rebobinadeira/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![MIT License](https://img.shields.io/badge/license-MIT-green)

A Python tool that finds **the best way to cut large paper rolls (parent rolls)** on a slitter-rewinder, filling customer orders with **as little waste as possible** and few knife changes.

> The program itself (command options, reports, file names and code comments) is in Portuguese. This page explains how to use it.

## Summary

| | |
|---|---|
| **Problem** | Cutting each parent roll into a single width wastes 6% to 9% of the paper. Mixing widths reduces the waste, but there are thousands of possible combinations. |
| **Solution** | Generate every feasible cutting pattern, then use **integer linear programming** (HiGHS solver, through SciPy) to choose how many rolls to cut with each pattern. |
| **Result (fictitious data)** | Loss goes from **6.3% to 1.8%**, with 2 fewer parent rolls in the sample batch and **only 2 knife setups**. In a simulated month: 18 rolls and about 9.5 t of paper saved. |
| **Output** | A plan ready for the operator: roll width, position of each knife in mm, and a CSV file that opens in Excel. |
| **Tools** | Python, NumPy, SciPy (`milp`/HiGHS), pandas, matplotlib, pytest, GitHub Actions |

![Optimal cutting plan with 2 knife setups](docs/img/padroes_corte_en.png)

## Background

The project started from a real shop floor problem: the rewinder cut each parent roll into a single width, and the waste had a heavy impact on paper consumption, the main raw material. This repository reproduces the method with **fully fictitious data** and no company information.

## The problem

The parent roll arrives with a width that **varies from 500 to 1100 mm**. **17 knives** cut it into smaller rolls in the widths customers order. Both edges are trimmed, and the trim size depends on the knife setup.

If a customer orders **75 mm** and a 500 mm roll is cut only into that width:

```
6 × 75 mm = 450 mm   →   50 mm wasted on EVERY roll (10% loss)
```

With several orders (70, 75, 90, 110 mm...), you can **mix widths on the same roll** and use that leftover. But the number of combinations is huge: on a 1100 mm roll, with 6 widths and up to 16 strips, there are more than 4,500. Choosing them by hand is not practical. This is the classic **one-dimensional cutting stock problem**.

## The method

1. **Pattern generation** ([padroes.py](otimizador_corte/padroes.py)): for each parent roll width, the program lists every feasible knife position, respecting:
   - sum of strip widths ≤ roll width − 2 × minimum trim;
   - number of strips ≤ number of knives − 1 (17 knives give up to 16 strips).
2. **Optimization** ([otimizador.py](otimizador_corte/otimizador.py)): an **integer linear programming** model decides how many parent rolls to cut with each pattern:

   ```
   minimize     Σ W_p · x_p  +  change_cost · W_max · Σ y_p
   subject to   Σ_p a_ip · x_p ≥ demand_i      (every order is filled)
                x_p ≤ M · y_p                     (y_p = pattern p is used)
                x_p integer ≥ 0,  y_p ∈ {0,1}
   ```

   - `x_p`: how many rolls to cut with pattern `p`
   - `W_p`: parent roll width of the pattern (minimizing `Σ W_p·x_p` = using less paper)
   - `a_ip`: how many strips of width `i` pattern `p` produces
   - `change_cost` (optional, `custo_troca` in the code): a penalty for each different pattern, because changing knives takes machine time. It is measured in "rolls of the largest width".

   The model is solved with **HiGHS**, included in SciPy (`scipy.optimize.milp`). With a change cost the problem is much harder, so it is solved in two steps: first paper only, then knife changes, using only the ~400 most promising patterns (chosen by the *reduced cost* of the linear relaxation).
3. **Comparison** with *simple cutting* (one width per roll), to measure the gain.

## Results (fictitious data)

Orders in [dados/pedidos_exemplo.csv](dados/pedidos_exemplo.csv): 25 × 140 mm, 45 × 110 mm, 80 × 90 mm, 150 × 75 mm, 90 × 70 mm and 60 × 60 mm.

![Loss: simple vs. optimized cutting](docs/img/comparacao_perda_en.png)

| Scenario | Simple cutting | Optimized | Knife setups |
|---|---|---|---:|
| 500 mm roll, 5 mm trim | 83 rolls, 9.11% loss | **76 rolls, 2.68% loss** | not optimized |
| 1100 mm roll, 8 mm trim | 37 rolls, 6.34% loss | **35 rolls, 1.82% loss** | not optimized |
| 1100 mm roll, 8 mm trim, change cost = 1 | 37 rolls, 6.34% loss | **35 rolls, 1.82% loss** | **2** |
| 500, 800 and 1100 mm rolls, 8 mm trim | 39,800 mm of paper, 5.88% loss | **37,600 mm of paper, 1.89% loss** | not optimized |

Without a change cost, the model only minimizes paper and ignores how many patterns it uses (9 to 15 in these examples). With a change cost of 1, the **same paper consumption** needs only **2 knife setups**. This is the program's report, as printed (in Portuguese: *Padrão* = pattern, *Tiras* = strips, *Apara* = waste, *Facas* = knives):

```
 Padrão 1: cortar 25 bobina(s) de 1100 mm
   Tiras:  1 x 140 + 1 x 110 + 2 x 90 + 6 x 75 + 2 x 70 + 1 x 60  (13 tiras)
   Apara:  20 mm por bobina (refile + sobra)
   Facas (14) em mm: [8, 148, 258, 348, 438, 513, 588, 663, 738, 813, 888, 958, 1028, 1088]

 Padrão 2: cortar 10 bobina(s) de 1100 mm
   Tiras:  2 x 110 + 3 x 90 + 5 x 70 + 4 x 60  (14 tiras)
   Apara:  20 mm por bobina (refile + sobra)
   Facas (15) em mm: [8, 118, 228, 318, 408, 498, 568, 638, 708, 778, 848, 908, 968, 1028, 1088]
```

> **About reproducibility:** paper consumption and loss are always the same. The exact plan may change, because there is usually more than one optimal plan. With a change cost, use `--tempo-limite 120` (time limit): with the default 30 s the solver stops before proving the optimum and may return 3 or 4 setups instead of 2. The report warns you when this happens.

### Hypothetical scenario: one month of production

Simulating 4 weeks of fictitious orders on a 1100 mm roll, the optimizer would save **18 parent rolls in the month (about 9,500 kg of paper, about R$ 57,000)**, reducing loss from 6–9% to about 2%, with 3 or 4 knife setups per week. Details and assumptions (in Portuguese) in [docs/cenario_hipotetico.md](docs/cenario_hipotetico.md).

## How to use

```bash
pip install -r requirements.txt

# one parent roll width
python main.py dados/pedidos_exemplo.csv --largura 1100 --refile 8

# several widths available: the program picks the best one for each pattern
python main.py dados/pedidos_exemplo.csv --largura 500 800 1100 --refile 8

# fewer knife changes, saving the plan for Excel
python main.py dados/pedidos_exemplo.csv --largura 1100 --refile 8 --custo-troca 1 --tempo-limite 120 --csv-saida plano.csv
```

| Option | Meaning | Default |
|---|---|---|
| `--largura` | parent roll width(s) in mm (one or more) | 500 |
| `--facas` | number of knives on the machine | 17 |
| `--refile` | **minimum** trim on each edge (mm); any extra becomes waste | 0 |
| `--custo-troca` | penalty per different pattern, in rolls | 0 |
| `--excedente-max` | maximum overproduction per item (0.1 = 10%) | no limit |
| `--tempo-limite` | solver time limit, in seconds | 30 |
| `--csv-saida` | saves the cutting plan as CSV (`;` separator, opens in Excel) | not saved |

The orders CSV has the columns `cliente,largura_mm,quantidade` (customer, width in mm, quantity). See [dados/pedidos_exemplo.csv](dados/pedidos_exemplo.csv). It also accepts `;` as a separator, the format used by Excel in Portuguese. If a line has an invalid value, the program tells you which line to fix.

You can also use it directly in Python:

```python
from otimizador_corte import Configuracao, Pedido, otimizar, formatar_resultado

cfg = Configuracao(largura_bobina_mm=[500, 800, 1100], facas=17, refile_mm=8)
res = otimizar([Pedido(75, 120), Pedido(70, 90), Pedido(110, 45)], cfg)
print(formatar_resultado(res, cfg))
```

## Demo

The notebook [notebooks/demonstracao.ipynb](notebooks/demonstracao.ipynb) (in Portuguese) shows the steps, with a chart of the cutting patterns, the case with several parent roll widths and the effect of the knife change cost.

## Structure

```
├── otimizador_corte/
│   ├── padroes.py       # cutting pattern generation
│   ├── otimizador.py    # optimization model and comparison
│   └── relatorio.py     # CSV read/write and operator report
├── dados/
│   └── pedidos_exemplo.csv   # fictitious orders
├── docs/
│   ├── cenario_hipotetico.md # one simulated month of production
│   └── img/                  # README images
├── exemplos/
│   ├── cenario_hipotetico.py # builds the scenario
│   └── gerar_figuras.py      # builds the images
├── notebooks/
│   └── demonstracao.ipynb
├── tests/
│   └── test_otimizador.py
├── main.py              # command line
└── requirements.txt
```

To run the tests: `python -m pytest` (they also run on GitHub after each push).

## Limitations and next steps

- Only **width** is considered; length/diameter of the smaller rolls and splices are not handled.
- The number of parent rolls of each width in stock is not limited.
- Extra smaller rolls (when a pattern produces a bit more than ordered) count as product, not loss. In practice, they need a destination.
- In large cases (several widths, change cost), the solver stops at the time limit and reports **how far from the optimum** the solution may be. The next step would be **column generation** (Gilmore-Gomory).
- Possible extensions: priority and due date per customer, parent roll stock, web interface.

## Author

**John Wesley da Silva**, production engineer (processes, quality, production planning and logistics).
[LinkedIn](https://www.linkedin.com/in/john-wesley-da-silva/)

## Disclaimer

All data in this repository is **fictitious** and for demonstration only.

## License

[MIT](LICENSE)
