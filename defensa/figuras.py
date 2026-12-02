"""Figuras de la defensa, generadas desde el almacén (spine_dw.db) y la base transaccional (spine_oltp.db).

Uso:  python defensa/figuras.py [carpeta_de_trabajo]
      (por defecto ./proyecto_final, la carpeta que crea Proyecto_final.ipynb fuera de Colab)

Criterios de diseño (Knaflic, *Storytelling with Data*, y fundamentos de la Unidad 5):
* cada figura se dibuja al TAMAÑO EXACTO en que se proyecta (en cm) y la presentación la incluye sin escalar:
  la letra del gráfico (7,5-8,5 pt) mide lo mismo que la de la diapositiva y se lee desde el fondo del aula;
* el título de la diapositiva es la conclusión; el gráfico no repite títulos ni leyendas que no se usan;
* gris para el contexto y un solo color de acento para lo que hay que mirar (atributo preatentivo);
* etiquetas directas junto a las series en lugar de leyendas lejanas (proximidad);
* sin bordes superiores ni derechos, sin grillas, sin escalas logarítmicas; si las barras llevan su valor, sin eje;
* los conteos llevan ticks enteros y separador de miles con punto; los decimales, coma.
"""
import logging
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.ticker import FuncFormatter, MaxNLocator, ScalarFormatter

WORK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("proyecto_final")
OUT = Path(__file__).with_name("fig")
ORDEN = ["L1", "L2", "L3", "L4", "L5"]
CM = 1 / 2.54
ANCHO = 14.8          # ancho útil de la diapositiva (cm): 16 cm menos 0,6 cm de margen a cada lado

AZUL, CLARO, FONDO, GRIS, GRIS_TXT, TINTA, ROJO, NARANJA = ("#02568A", "#7FA9C8", "#EAF1F7", "#C9CED6",
                                                            "#8A949E", "#1F2933", "#C0392B", "#F39C12")
CORTO = {"Normal": "Normal", "Código S (no documentado)": "Código «S»",
         "Escoliosis idiopática (AIS)": "Escoliosis", "Espondilolistesis": "Listesis"}

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.titlecolor": TINTA, "axes.titlepad": 4, "axes.labelsize": 7.5, "axes.labelcolor": GRIS_TXT,
    "axes.edgecolor": GRIS, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": False, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "xtick.color": GRIS_TXT,
    "ytick.color": GRIS_TXT, "xtick.labelcolor": TINTA, "ytick.labelcolor": TINTA, "xtick.major.size": 2.5,
    "ytick.major.size": 2.5, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
    "pdf.fonttype": 42, "figure.constrained_layout.use": True,
    "figure.constrained_layout.h_pad": 0.03, "figure.constrained_layout.w_pad": 0.03,
})


def _letra_de_la_presentacion():
    """Fira Sans, la misma letra de las diapositivas (la instala MiKTeX o TeX Live); si no está, la de matplotlib.
    Es OpenType CFF: se incrusta como Type 3, que todos los visores muestran igual."""
    if not shutil.which("kpsewhich"):
        return
    for estilo in ("Regular", "SemiBold", "Italic"):
        ruta = subprocess.run(["kpsewhich", f"FiraSans-{estilo}.otf"], capture_output=True, text=True).stdout.strip()
        if ruta:
            font_manager.fontManager.addfont(ruta)
    if any(f.name == "Fira Sans" for f in font_manager.fontManager.ttflist):
        plt.rcParams.update({"font.family": "Fira Sans", "pdf.fonttype": 3})
        logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # «bold» se resuelve con SemiBold


_letra_de_la_presentacion()


# ---------------------------------------------------------------- utilidades
def figura(ancho_cm, alto_cm, *args, **kw):
    """Figura del tamaño exacto (cm) con que se proyecta; se guarda sin recortar para que no se reescale."""
    return plt.subplots(*args, figsize=(ancho_cm * CM, alto_cm * CM), **kw)


def miles(v, _=None):
    return f"{v:,.0f}".replace(",", ".")


class _Coma(ScalarFormatter):
    """Los decimales los decide matplotlib según el paso entre ticks (nunca redondea 1,25 a «1,2»); sólo cambia la coma."""
    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", ",")


def coma():
    return _Coma()


def sin_eje(ax, eje="y"):
    """Cuando las barras llevan su valor escrito, el eje es redundante (proporción tinta-dato)."""
    if eje == "y":
        ax.spines["left"].set_visible(False); ax.set_yticks([])
    else:
        ax.spines["bottom"].set_visible(False); ax.set_xticks([])


def guardar(fig, nombre):
    fig.savefig(OUT / f"{nombre}.pdf")
    plt.close(fig)
    print("  ", nombre)


def jitter(n, ancho=0.14, semilla=0):
    return np.random.default_rng(semilla).uniform(-ancho, ancho, n)


# ---------------------------------------------------------------- datos (sólo del almacén y de la OLTP)
dw = sqlite3.connect(WORK / "spine_dw.db")
H = pd.read_sql("""
    SELECT f.*, v.codigo AS vertebra, v.orden_craneocaudal AS orden, i.archivo, vi.vista, o.orientacion,
           i.alto_px, d.nombre AS diagnostico, ds.nombre AS dataset, ds.geometria
    FROM fact_vertebra_anotada f
    JOIN dim_vertebra v USING (vertebra_key) JOIN dim_imagen i USING (imagen_key)
    JOIN dim_diagnostico d USING (diagnostico_key) JOIN dim_dataset ds USING (dataset_key)
    JOIN dim_vista vi USING (vista_key) JOIN dim_orientacion o USING (orientacion_key)""", dw)
I = pd.read_sql("""
    SELECT f.*, i.archivo, i.ancho_px, i.alto_px, d.nombre AS diagnostico, ds.nombre AS dataset,
           sx.sexo, ge.grupo AS grupo_edad, vi.vista, o.orientacion
    FROM fact_imagen f JOIN dim_imagen i USING (imagen_key)
    JOIN dim_diagnostico d USING (diagnostico_key) JOIN dim_dataset ds USING (dataset_key)
    JOIN dim_sexo sx USING (sexo_key) JOIN dim_grupo_edad ge USING (grupo_edad_key)
    JOIN dim_vista vi USING (vista_key) JOIN dim_orientacion o USING (orientacion_key)""", dw)
S = pd.read_sql("""
    SELECT f.*, s.nombre AS segmento, d.nombre AS diagnostico, vi.vista
    FROM fact_segmento f JOIN dim_segmento s USING (segmento_key)
    JOIN dim_diagnostico d USING (diagnostico_key) JOIN dim_vista vi USING (vista_key)
    WHERE f.dataset_key = 1""", dw)
dw.close()

P = H[H.geometria == "poligono"].copy()            # Lumbar Spine: polígonos
LS = I[I.dataset_key == 1].copy()
COBB = (P.groupby(["imagen_key", "archivo", "diagnostico", "vista"]).inclinacion
        .agg(cobb=lambda s: s.max() - s.min(), n="size").query("n >= 4").reset_index())

# área relativa a la imagen y contornos: se leen de los vértices de la OLTP (no son métricas del almacén)
oltp = sqlite3.connect(WORK / "spine_oltp.db")
V = pd.read_sql("""SELECT v.imagen_id, v.vertebra_id, v.x_px, v.y_px, i.ancho_px, i.alto_px
                   FROM vertice v JOIN imagen i USING (imagen_id) WHERE i.dataset_id = 1
                   ORDER BY v.imagen_id, v.vertebra_id, v.orden""", oltp)
oltp.close()


def area_rel(g):
    x, y = g.x_px.to_numpy(), g.y_px.to_numpy()
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / (g.ancho_px.iat[0] * g.alto_px.iat[0])


AR = (V.groupby(["imagen_id", "vertebra_id"]).apply(area_rel, include_groups=False).rename("area_rel").reset_index()
      .rename(columns={"imagen_id": "imagen_key", "vertebra_id": "vertebra_key"}))
P = P.merge(AR, on=["imagen_key", "vertebra_key"], how="left")
OUT.mkdir(exist_ok=True)
print("Figuras en", OUT)

DIAGS = list(CORTO)
COL_D = {"Normal": GRIS_TXT, "Código S (no documentado)": GRIS_TXT, "Escoliosis idiopática (AIS)": AZUL,
         "Espondilolistesis": ROJO}


def strip(ax, var, resaltar, s=9, s_resaltado=22):
    """Puntos por vértebra: contexto en azul claro, lo que importa en rojo."""
    for k, v in enumerate(ORDEN):
        g = P[P.vertebra == v]
        x = k + jitter(len(g), semilla=k)
        m = resaltar.loc[g.index].to_numpy()
        ax.scatter(x[~m], g[var][~m], s=s, color=CLARO, lw=0)
        ax.scatter(x[m], g[var][m], s=s_resaltado, color=ROJO, lw=0, zorder=3)
    ax.set_xticks(range(5), ORDEN)
    ax.yaxis.set_major_formatter(coma())


# ================================================================ réplicas del tablero (mismo diseño que app.py)
# ---------------------------------------------------------------- P1 · grilla imagen × vértebra
def fig_cobertura(ancho, alto, nombre="tab_cobertura"):
    estado = (P.assign(e=np.where(P.es_atipico == 1, 2, 1))
              .pivot_table(index="imagen_key", columns="vertebra", values="e", aggfunc="first"))
    grilla = estado.reindex(index=LS.imagen_key, columns=ORDEN).fillna(0)
    grilla = grilla.loc[(grilla > 0).sum(axis=1).sort_values(ascending=False, kind="stable").index]
    n_comp = int(((grilla > 0).sum(axis=1) == 5).sum())
    n_sin = int((grilla.sum(axis=1) == 0).sum())
    fig, ax = figura(ancho, alto)
    ax.imshow(grilla.values, cmap=ListedColormap([GRIS, AZUL, ROJO]), vmin=0, vmax=2, aspect="auto",
              interpolation="nearest")
    ax.set_xticks(np.arange(-0.5, 5), minor=True); ax.set_yticks(np.arange(-0.5, len(grilla)), minor=True)
    ax.grid(which="minor", color="white", lw=0.35); ax.tick_params(which="minor", length=0)
    ax.set_xticks(range(5), ORDEN); ax.set_yticks([]); ax.xaxis.tick_top()
    ax.tick_params(axis="x", length=0, labelsize=8)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(2, (n_comp - 1) / 2, f"{n_comp} completas", ha="center", va="center", color="white", fontsize=9,
            fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", fc=AZUL, ec="none"))
    ax.text(2, len(grilla) - n_sin / 2 - 0.5, f"{n_sin} sin anotar", ha="center", va="center", color=TINTA,
            fontsize=9, fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none"))
    guardar(fig, nombre)


# ---------------------------------------------------------------- P1 · completas por fuente
def fig_fuentes(ancho, alto, nombre="tab_fuentes"):
    comp = I.groupby("dataset").completa.sum().reindex(["lumbar-spine-vpxwf", "nhanes-l1-l5"])
    fig, ax = figura(ancho, alto)
    ax.barh(["Lumbar Spine", "NHANES"], comp, color=[ROJO, AZUL], height=0.55)
    etiquetas = [f"{miles(comp.iloc[0])}: no alcanza", f"{miles(comp.iloc[1])} completas"]
    for i, (v, t) in enumerate(zip(comp, etiquetas)):
        ax.text(v + 0.03 * comp.max(), i, t, va="center", fontsize=8.5, color=[ROJO, AZUL][i], fontweight="bold")
    ax.axvline(200, color=TINTA, lw=0.8, ls="--")
    ax.text(200 + 0.02 * comp.max(), 1.5, "mínimo supuesto: 200", fontsize=7.5, color=TINTA, va="center")
    ax.set_xlim(0, comp.max() * 1.42); ax.set_ylim(-0.5, 1.75)
    sin_eje(ax, "x"); ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0, labelsize=8)
    guardar(fig, nombre)


# ---------------------------------------------------------------- P2 · calidad de los contornos
def fig_calidad(ancho, alto, nombre="tab_calidad"):
    fig, ax = figura(ancho, alto)
    at = P.es_atipico == 1
    strip(ax, "area_norm", at)
    ax.axhline(1, color=GRIS, lw=0.8, ls="--", zorder=0)
    ax.text(4.42, 1, "1 = mismo tamaño\nque sus vecinas", color=GRIS_TXT, fontsize=7, va="center")
    ax.set_xlim(-0.45, 5.35); ax.set_ylabel("área / mediana de sus vecinas")
    alto_ = P[at & P.motivo_atipico.str.contains("area_norm", na=False)]
    ax.annotate("1 por área alta", xy=(2.08, alto_.area_norm.max()), xytext=(2.55, 1.58),
                color=ROJO, fontsize=8, fontweight="bold", arrowprops=dict(arrowstyle="-", color=ROJO, lw=0.7))
    bajo = P[at & P.motivo_atipico.str.contains("relleno", na=False)]
    ax.annotate("4 por relleno bajo\n(su tamaño es normal)", xy=(2.1, bajo.area_norm.median()), xytext=(2.55, 0.66),
                color=ROJO, fontsize=8, fontweight="bold", arrowprops=dict(arrowstyle="-", color=ROJO, lw=0.7))
    guardar(fig, nombre)


# ---------------------------------------------------------------- P3 · orden L1 → L5
def fig_orden(ancho, alto, nombre="tab_orden"):
    fig, ax = figura(ancho, alto)
    for _, g in P.sort_values("orden").groupby("imagen_key"):
        ax.plot(g.orden - 1, g.cy_rel, "-o", color=CLARO, lw=0.8, ms=1.8)
    med = P.groupby("orden").cy_rel.median()
    ax.plot(med.index - 1, med, "-o", color=AZUL, lw=2, ms=3.5)
    ax.text(4.2, med.iloc[-1], "mediana", color=AZUL, fontsize=7.5, va="center")
    ax.invert_yaxis(); ax.set_xticks(range(5), ORDEN); ax.set_xlim(-0.2, 5.0); ax.tick_params(axis="x", length=0)
    ax.yaxis.set_major_formatter(coma()); ax.set_ylabel("altura en la radiografía (0 = arriba)")
    n = P.imagen_key.nunique()
    ax.text(0.98, 0.98, f"{n} de {n}\nbajan de\nL1 a L5", transform=ax.transAxes, ha="right", va="top", color=AZUL,
            fontsize=8.5, fontweight="bold")
    guardar(fig, nombre)


# ---------------------------------------------------------------- P3 · orientación (NHANES)
def fig_orientacion(ancho, alto, nombre="tab_orientacion", holgura=1.3):
    on = I[I.dataset_key == 2].orientacion.value_counts().reindex(["vertical", "girada 90°", "invertida"])
    tot = on.sum()
    fig, ax = figura(ancho, alto)
    ax.barh(range(3), on, color=[GRIS, ROJO, ROJO], height=0.6)
    for i, v in enumerate(on):
        ax.text(v + 0.02 * on.max(), i, f"{miles(v)}  ({100 * v / tot:.0f} %)", va="center", fontsize=8,
                color=ROJO if i else TINTA, fontweight="bold" if i else None)
    ax.set_yticks(range(3), ["derecha", "girada 90°", "invertida"]); ax.invert_yaxis()
    ax.tick_params(axis="y", length=0, labelsize=8); ax.spines["left"].set_visible(False)
    sin_eje(ax, "x"); ax.set_xlim(0, on.max() * holgura)
    ax.text(0.99, 0.28, f"{miles(on.iloc[1:].sum())} ({100 * on.iloc[1:].sum() / tot:.0f} %)\nhay que enderezarlas",
            transform=ax.transAxes, ha="right", va="center", color=ROJO, fontsize=8.5, fontweight="bold")
    guardar(fig, nombre)


# ---------------------------------------------------------------- P4 · diagnóstico
def fig_diagnostico(ancho, alto, nombre="tab_diagnostico"):
    img = LS.assign(estado=np.where(LS.anotada == 0, "sin anotar", np.where(LS.completa == 1, "completa", "incompleta")))
    t = (img.groupby(["diagnostico", "estado"]).size().unstack(fill_value=0)
         .reindex(columns=["completa", "incompleta", "sin anotar"], fill_value=0).reindex(DIAGS))
    colores = {"completa": AZUL, "incompleta": CLARO, "sin anotar": ROJO}
    fig, ax = figura(ancho, alto)
    izq = np.zeros(len(t))
    for estado, c in colores.items():
        vals = t[estado].to_numpy()
        ax.barh(range(len(t)), vals, left=izq, color=c, height=0.62)
        for i, (l, v) in enumerate(zip(izq, vals)):
            if v >= 2:
                ax.text(l + v / 2, i, str(int(v)), ha="center", va="center", color="white", fontsize=8, fontweight="bold")
        izq += vals
    ax.set_yticks(range(len(t)), [CORTO[d] for d in DIAGS]); ax.invert_yaxis()
    sin_eje(ax, "x"); ax.tick_params(axis="y", length=0, labelsize=8); ax.spines["left"].set_visible(False)
    x = 0
    for estado, c in colores.items():           # leyenda directa sobre la primera barra
        ax.text(x, -0.6, estado, color=c, fontsize=8, fontweight="bold", va="bottom")
        x += {"completa": 4.3, "incompleta": 5.0, "sin anotar": 0}[estado]
    ax.set_ylim(len(t) - 0.5, -1.05)
    guardar(fig, nombre)


# ---------------------------------------------------------------- P5 · Cobb aproximado
def fig_cobb(ancho, alto, nombre="tab_cobb", titulo=None):
    fig, ax = figura(ancho, alto)
    for k, d in enumerate(DIAGS):
        v = COBB.loc[COBB.diagnostico == d, "cobb"]
        c = COL_D[d]
        ax.boxplot([v], positions=[k], widths=0.5, showfliers=False, medianprops=dict(color=c, lw=1.8),
                   boxprops=dict(color=c, lw=0.8), whiskerprops=dict(color=c, lw=0.8), capprops=dict(color=c, lw=0.8))
        ax.scatter(k + jitter(len(v), 0.1, k), v, s=12, color=c, alpha=0.75, lw=0, zorder=3)
        ax.text(k + 0.3, v.median(), f"{v.median():.0f}°", color=c, fontsize=8.5, fontweight="bold", va="center")
    ax.axvline(2.5, color=GRIS, lw=0.8, ls=":")
    ax.set_xticks(range(4), [CORTO[d] for d in DIAGS]); ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Cobb aproximado (°)")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    techo = ax.get_ylim()[1]
    ax.set_ylim(top=techo * 1.08)
    ax.text(1, techo * 1.07, "radiografías de frente", ha="center", va="top", color=GRIS_TXT, fontsize=7.5)
    ax.text(3, techo * 1.07, "de perfil", ha="center", va="top", color=GRIS_TXT, fontsize=7.5)
    if titulo:
        ax.set_title(titulo)
    guardar(fig, nombre)


# ================================================================ atípicos: elegir la variable
def fig_encuadre(ancho, alto, nombre="encuadre"):
    fig, axes = figura(ancho, alto, 1, 2)
    for ax, var, color, titulo, fmt in [
            (axes[0], "area_rel", GRIS_TXT, "Área / imagen: depende del encuadre",
             FuncFormatter(lambda v, _: f"{100 * v:.0f} %")),
            (axes[1], "area_norm", AZUL, "Área / sus vecinas: comparable", coma())]:
        datos = [P.loc[P.vertebra == v, var] for v in ORDEN]
        ax.boxplot(datos, whis=2.0, widths=0.5, patch_artist=True,
                   flierprops=dict(marker="o", ms=2.2, mfc=color, mec="none", alpha=0.8),
                   medianprops=dict(color="white", lw=1.4), boxprops=dict(facecolor=color, edgecolor=color),
                   whiskerprops=dict(color=color, lw=0.8), capprops=dict(color=color, lw=0.8))
        ax.set_xticks(range(1, 6), ORDEN); ax.tick_params(axis="x", length=0); ax.yaxis.set_major_formatter(fmt)
        ax.set_title(titulo)
    lo, hi = P.area_rel.min(), P.area_rel.max()
    axes[0].set_ylabel("% del área de la imagen")
    axes[0].text(0.02, 0.98, f"de {100 * lo:.1f} % a {100 * hi:.1f} %:\n×{hi / lo:.0f} entre imágenes".replace(".", ","),
                 transform=axes[0].transAxes, ha="left", va="top", color=TINTA, fontsize=7.5)
    axes[1].set_ylabel("1 = igual a sus vecinas")
    axes[1].axhline(1, color=GRIS, lw=0.8, ls="--", zorder=0)
    guardar(fig, nombre)


def fig_atipicos(ancho, alto, nombre="atipicos"):
    fig, axes = figura(ancho, alto, 1, 2)
    at = P.es_atipico == 1
    strip(axes[0], "relleno", at & P.motivo_atipico.str.contains("relleno", na=False), s=6, s_resaltado=16)
    axes[0].set_title("Relleno: 4 L3 bajos", color=ROJO)
    strip(axes[1], "area_norm", at & P.motivo_atipico.str.contains("area_norm", na=False), s=6, s_resaltado=16)
    axes[1].axhline(1, color=GRIS, lw=0.8, ls="--", zorder=0)
    axes[1].set_title("Área: 1 L3 alta", color=ROJO)
    for ax in axes:
        ax.tick_params(axis="x", length=0, labelsize=7)
    guardar(fig, nombre)


# ================================================================ coherencia anatómica
def fig_anatomia(ancho, alto, nombre="anatomia"):
    fig, axes = figura(ancho, alto, 1, 2)
    ax = axes[0]
    for _, g in P.sort_values("orden").groupby("imagen_key"):
        ax.plot(g.orden - 1, g.cy_rel, color=GRIS, lw=0.7)
    med = P.groupby("orden").cy_rel.median()
    ax.plot(med.index - 1, med, "-o", color=AZUL, lw=2, ms=3.5)
    ax.text(4.2, med.iloc[-1], "mediana", color=AZUL, fontsize=7.5, va="center")
    ax.invert_yaxis(); ax.set_xticks(range(5), ORDEN); ax.set_xlim(-0.2, 5.0)
    ax.yaxis.set_major_formatter(coma()); ax.set_ylabel("altura (0 = arriba)")
    ax.set_title("Las 34 radiografías bajan de L1 a L5")
    ax = axes[1]
    q = P.groupby("orden").alto_norm.quantile([0.25, 0.5, 0.75]).unstack()
    ax.fill_between(q.index - 1, q[0.25], q[0.75], color=FONDO, lw=0)
    ax.plot(q.index - 1, q[0.5], "-o", color=AZUL, lw=2, ms=3.5)
    for k in (0, 4):
        ax.text(k, q[0.5].iloc[k] + 0.012, f"{q[0.5].iloc[k]:.2f}".replace(".", ","), ha="center", va="bottom",
                color=AZUL, fontsize=8, fontweight="bold")
    ax.text(4.1, q[0.75].iloc[-1], "RIC", color=CLARO, fontsize=7.5, va="center")
    ax.set_xticks(range(5), ORDEN); ax.set_xlim(-0.2, 4.6); ax.yaxis.set_major_formatter(coma())
    ax.set_ylabel("alto / mediana de su imagen")
    ax.set_title("Las vértebras crecen hacia caudal")
    for a in axes:
        a.tick_params(axis="x", length=0)
    guardar(fig, nombre)


# ================================================================ P5 completo: Cobb y desplazamiento por segmento
def fig_p5(ancho, alto, nombre="p5"):
    fig, axes = figura(ancho, alto, 1, 2)
    ax = axes[0]
    for k, d in enumerate(DIAGS):
        v = COBB.loc[COBB.diagnostico == d, "cobb"]
        c = COL_D[d]
        ax.boxplot([v], positions=[k], widths=0.5, showfliers=False, medianprops=dict(color=c, lw=1.8),
                   boxprops=dict(color=c, lw=0.8), whiskerprops=dict(color=c, lw=0.8), capprops=dict(color=c, lw=0.8))
        ax.scatter(k + jitter(len(v), 0.1, k), v, s=9, color=c, alpha=0.7, lw=0, zorder=3)
        ax.text(k + 0.3, v.median(), f"{v.median():.0f}°", color=c, fontsize=8, fontweight="bold", va="center")
    ax.axvline(2.5, color=GRIS, lw=0.8, ls=":")
    ax.set_xticks(range(4), [CORTO[d] for d in DIAGS]); ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Cobb aproximado (°)"); ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax.set_title("Cobb: escoliosis 36°, normales 7°")
    ax = axes[1]
    segs = ["L1-L2", "L2-L3", "L3-L4", "L4-L5"]
    md = (S.assign(d=S.desplazamiento_rel.abs())
          .pivot_table(index="diagnostico", columns="segmento", values="d", aggfunc="median")[segs])
    for d in DIAGS:
        destacado = d == "Espondilolistesis"
        c, lw = (ROJO, 2) if destacado else (GRIS, 1.1)
        ax.plot(range(4), md.loc[d], "-o", color=c, lw=lw, ms=3, zorder=3 if destacado else 2)
        ax.text(3.12, md.loc[d].iloc[-1], CORTO[d], color=ROJO if destacado else GRIS_TXT, fontsize=7.5, va="center")
    ax.set_xticks(range(4), [s.replace("-", "–") for s in segs]); ax.set_xlim(-0.2, 3.95)
    ax.tick_params(axis="x", length=0)
    ax.yaxis.set_major_formatter(coma()); ax.set_ylabel("|desplazamiento| / ancho")
    ax.set_title("Listesis: L4–L5, el más desplazado")
    guardar(fig, nombre)


# ================================================================ análisis exploratorio
DESC = ["area_norm", "alto_norm", "aspecto", "relleno", "incl_abs", "excentricidad", "circularidad", "solidez",
        "hu1", "hu2", "intensidad_media", "contraste"]
D = P.assign(incl_abs=P.inclinacion.abs()).dropna(subset=DESC)
Z = D[DESC].to_numpy(float); Z = (Z - Z.mean(0)) / Z.std(0)
U, Sv, Vt = np.linalg.svd(Z, full_matrices=False)
VE = Sv**2 / np.sum(Sv**2); SC = U * Sv


def fig_acp(ancho, alto, nombre="eda_acp"):
    fig, axes = figura(ancho, alto, 1, 2, sharex=True, sharey=True)
    ax = axes[0]
    azules = dict(zip(ORDEN, plt.cm.Blues(np.linspace(0.35, 0.95, 5))))
    for v in ORDEN:
        m = (D.vertebra == v).to_numpy()
        ax.scatter(SC[m, 0], SC[m, 1], s=9, color=azules[v], lw=0)
        ax.text(0.03 + 0.08 * ORDEN.index(v), 0.03, v, transform=ax.transAxes, color=azules[v], fontsize=8,
                fontweight="bold")
    ax.set_title("Por vértebra: L1 a L5 se mezclan")
    ax = axes[1]
    lis = (D.diagnostico == "Espondilolistesis").to_numpy()
    ax.scatter(SC[~lis, 0], SC[~lis, 1], s=9, color=GRIS, lw=0)
    ax.scatter(SC[lis, 0], SC[lis, 1], s=11, color=ROJO, lw=0)
    ax.text(0.98, 0.03, "espondilolistesis\n(radiografías de perfil)", transform=ax.transAxes, ha="right", va="bottom",
            color=ROJO, fontsize=8, fontweight="bold")
    ax.text(0.03, 0.97, "resto de los diagnósticos", transform=ax.transAxes, color=GRIS_TXT, fontsize=7.5, va="top")
    ax.set_title("Por diagnóstico: la listesis se separa")
    for a in axes:
        a.set_xlabel(f"CP1 · alargamiento ({100 * VE[0]:.0f} % de la varianza)")
        a.xaxis.set_major_locator(MaxNLocator(integer=True)); a.yaxis.set_major_locator(MaxNLocator(integer=True))
    axes[0].set_ylabel(f"CP2 ({100 * VE[1]:.0f} %)")
    guardar(fig, nombre)


def fig_perfiles(ancho, alto, nombre="eda_perfiles"):
    forma_ = ["aspecto", "excentricidad", "circularidad", "solidez", "hu1", "hu2"]   # 6 de los 12: los de forma
    corr = D[forma_].corr(method="spearman")
    fig, axes = figura(ancho, alto, 1, 2, width_ratios=[1.1, 1])
    ax = axes[0]
    mask = np.triu(np.ones_like(corr, dtype=bool))
    ax.imshow(np.where(mask, np.nan, corr.abs().values), cmap="Blues", vmin=0, vmax=1)
    for i in range(len(forma_)):
        for j in range(i):
            r = corr.iat[i, j]
            ax.text(j, i, f"{r:+.2f}".replace(".", ","), ha="center", va="center", fontsize=7,
                    color="white" if abs(r) > 0.75 else TINTA, fontweight="bold" if abs(r) > 0.95 else None)
    ax.set_xticks(range(len(forma_) - 1), forma_[:-1], rotation=35, ha="right", fontsize=7.5)
    ax.set_yticks(range(1, len(forma_)), forma_[1:], fontsize=7.5)
    ax.set_xlim(-0.5, len(forma_) - 1.5); ax.set_ylim(len(forma_) - 0.5, 0.5)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Spearman entre descriptores de forma")
    ax = axes[1]
    zdf = pd.DataFrame(Z, columns=DESC).assign(diagnostico=D.diagnostico.to_numpy())
    medias = zdf.groupby("diagnostico")[DESC].mean()
    dist = np.sqrt(((medias - medias.loc["Normal"]) ** 2).sum(axis=1)).drop("Normal").sort_values()
    cols = [ROJO if d == "Espondilolistesis" else GRIS for d in dist.index]
    ax.barh(range(len(dist)), dist, color=cols, height=0.6)
    for i, (d, v) in enumerate(dist.items()):
        ax.text(v + 0.06, i, f"{v:.2f}".replace(".", ","), va="center", fontsize=8,
                color=ROJO if d == "Espondilolistesis" else TINTA, fontweight="bold" if d == "Espondilolistesis" else None)
    ax.set_yticks(range(len(dist)), [CORTO[d] for d in dist.index]); ax.tick_params(axis="y", length=0, labelsize=8)
    sin_eje(ax, "x"); ax.spines["left"].set_visible(False); ax.set_xlim(0, dist.max() * 1.3)
    ax.set_title("Distancia al perfil normal")
    ax.set_xlabel("distancia entre vectores de medias (z)")
    guardar(fig, nombre)


# ================================================================ representatividad
def fig_representatividad(ancho, alto, nombre="representatividad"):
    G = ["<18", "18-39", "40-64", "65+"]
    t = (LS[LS.sexo.isin(["F", "M"])].groupby(["grupo_edad", "sexo"]).size().unstack(fill_value=0)
         .reindex(G, fill_value=0))
    x = np.arange(len(G))
    fig, ax = figura(ancho, alto)
    for dx, sexo, c in [(-0.2, "F", AZUL), (0.2, "M", CLARO)]:
        ax.bar(x + dx, t[sexo], width=0.38, color=c)
        for xi, v in zip(x + dx, t[sexo]):
            ax.text(xi, v + 0.3, str(v), ha="center", va="bottom", fontsize=7.5, color=TINTA)
    ax.text(-0.2, t.loc["<18", "F"] / 2, "mujeres", rotation=90, ha="center", va="center", color="white", fontsize=7.5,
            fontweight="bold")
    ax.text(0.2, t.loc["<18", "M"] / 2, "varones", rotation=90, ha="center", va="center", color=TINTA, fontsize=7.5)
    ax.set_xticks(x, ["menores de 18", "18–39", "40–64", "65 o más"]); ax.tick_params(axis="x", length=0)
    sin_eje(ax); ax.set_ylim(0, t.values.max() * 1.15)
    ax.set_title("La mayoría son mujeres menores de 18 años")
    guardar(fig, nombre)


# ================================================================ momentos: eje principal de cada vértebra
def fig_momentos(ancho, alto, nombre="momentos"):
    """Dos radiografías con el contorno de cada vértebra y su eje principal (momentos centrales de OpenCV)."""
    oltp = sqlite3.connect(WORK / "spine_oltp.db")
    ejemplos = [("N21-N-F-17", "Normal"), ("N148-Rt-TAIS", "Escoliosis")]
    fig, axes = figura(ancho, alto, 1, 2)
    for ax, (prefijo, rotulo) in zip(axes, ejemplos):
        im = pd.read_sql("SELECT imagen_id, archivo, split FROM imagen WHERE archivo LIKE ?", oltp,
                         params=(prefijo + "%",)).iloc[0]
        vert = pd.read_sql("SELECT vertebra_id, x_px, y_px FROM vertice WHERE imagen_id = ? ORDER BY vertebra_id, orden",
                           oltp, params=(int(im.imagen_id),))
        ruta = next((WORK / "raw").rglob(im.archivo))
        gris = cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)
        x0, x1 = vert.x_px.min(), vert.x_px.max(); y0, y1 = vert.y_px.min(), vert.y_px.max()
        mx, my = 0.55 * (x1 - x0), 0.12 * (y1 - y0)
        ax.imshow(gris, cmap="gray")
        for _, g in vert.groupby("vertebra_id"):
            pts = g[["x_px", "y_px"]].to_numpy(np.float32)
            ax.fill(pts[:, 0], pts[:, 1], color=CLARO, alpha=0.55, lw=0.6, ec=AZUL)
            m = cv2.moments(pts.reshape(-1, 1, 2))
            cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
            th = 0.5 * np.arctan2(2 * m["mu11"], m["mu20"] - m["mu02"])
            r = 0.75 * (pts[:, 0].max() - pts[:, 0].min())
            ax.plot([cx - r * np.cos(th), cx + r * np.cos(th)], [cy - r * np.sin(th), cy + r * np.sin(th)],
                    color=NARANJA, lw=1.3)
        ax.set_xlim(max(0, x0 - mx), min(gris.shape[1], x1 + mx)); ax.set_ylim(min(gris.shape[0], y1 + my), max(0, y0 - my))
        ax.set_axis_off()
        cobb = COBB.loc[COBB.archivo == im.archivo, "cobb"].iloc[0]
        ax.set_title(f"{rotulo}\nCobb ≈ {cobb:.0f}°", loc="center", fontsize=8.5)
    oltp.close()
    guardar(fig, nombre)


# ================================================================ tamaños: los mismos cm con que defensa.tex las incluye
# Exposición (debajo de cada gráfico queda una línea «Cómo leerlo»)
fig_cobertura(4.6, 4.9)
fig_fuentes(9.8, 2.8)
fig_calidad(12.5, 4.9)
fig_orden(5.8, 4.9)
fig_orientacion(8.6, 2.9)
fig_cobb(10.5, 4.9)
fig_encuadre(ANCHO, 3.6)
fig_anatomia(ANCHO, 3.5)
fig_acp(ANCHO, 4.1)
fig_momentos(6.4, 5.1)
# Anexo
fig_orientacion(6.6, 2.9, "tab_orientacion_anexo", holgura=1.8)
fig_diagnostico(9.4, 3.6)
fig_atipicos(7.0, 4.3)
fig_p5(ANCHO, 3.7)
fig_perfiles(ANCHO, 5.2)
fig_representatividad(7.0, 4.0)
