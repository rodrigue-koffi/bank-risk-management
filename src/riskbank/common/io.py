import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from . import config

palette = ["#1d4fd8", "#c2410c", "#1a7f37", "#7c3aed", "#9a6700", "#57606a"]
plt.rcParams.update(
    {
        "figure.dpi": 130,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "font.size": 9,
        "axes.prop_cycle": plt.cycler(color=palette),
    }
)


def ensureDirs():
    for d in (config.figDir, config.tabDir):
        d.mkdir(parents=True, exist_ok=True)


def saveFig(fig, name):
    ensureDirs()
    fig.tight_layout()
    fig.savefig(config.figDir / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def saveTable(df, name, index=False):
    ensureDirs()
    df.to_csv(config.tabDir / f"{name}.csv", index=index, float_format="%.6g")
    return df


def _clean(obj):
    """NaN / inf → null (JSON valide, relisible par R jsonlite ou tout autre outil)."""
    import math
    import numpy as np

    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return None if not math.isfinite(float(obj)) else float(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    return obj


def saveJson(obj, name):
    import json

    ensureDirs()
    with open(config.tabDir / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(_clean(obj), f, indent=2, ensure_ascii=False, default=str)
