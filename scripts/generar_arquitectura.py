"""Genera el diagrama de arquitectura del proyecto (evidencias/arquitectura.png).

Uso: python scripts/generar_arquitectura.py
Requiere matplotlib (incluido en el entorno de desarrollo; no es dependencia de la API).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parents[1]
SALIDA = BASE / "evidencias" / "arquitectura.png"

COLORES = {
    "cliente": "#E8F1FB",
    "acceso": "#FDF0DC",
    "drf": "#E6F4EA",
    "dominio": "#EDE8F7",
    "datos": "#F2E5E8",
    "borde": "#43536B",
}


def caja(ax, x, y, ancho, alto, texto, color, tam=10.5, negrita=False):
    parche = FancyBboxPatch(
        (x, y), ancho, alto,
        boxstyle="round,pad=0.35,rounding_size=1.6",
        linewidth=1.4, edgecolor=COLORES["borde"], facecolor=color, zorder=2,
    )
    ax.add_patch(parche)
    ax.text(
        x + ancho / 2, y + alto / 2, texto,
        ha="center", va="center", fontsize=tam,
        fontweight="bold" if negrita else "normal", color="#1F2937", zorder=3,
    )


def fila(ax, etiqueta, y, items, color):
    ax.text(
        1.5, y + 6, etiqueta, ha="left", va="center", fontsize=10.5,
        fontweight="bold", color=COLORES["borde"],
    )
    n = len(items)
    margen = 20
    separacion = 2.5
    ancho = (100 - margen * 2 - separacion * (n - 1)) / n
    posiciones = []
    for i, texto in enumerate(items):
        x = margen + i * (ancho + separacion)
        caja(ax, x, y, ancho, 12, texto, color, tam=9.8 if n == 4 else 11)
        posiciones.append(x + ancho / 2)
    return posiciones


def flechas(ax, y_origen, centros, y_destino):
    for x in centros:
        ax.annotate(
            "", xy=(x, y_destino), xytext=(x, y_origen),
            arrowprops=dict(arrowstyle="-|>", color="#7B8CA6", lw=1.3),
            zorder=1,
        )


def main():
    fig, ax = plt.subplots(figsize=(15, 9.5), dpi=170)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    fig.text(
        0.5, 0.965, "Arquitectura de la API REST UNCP — Práctica Grupal Semana 13",
        ha="center", va="center", fontsize=19, fontweight="bold", color="#1F2937",
    )
    fig.text(
        0.5, 0.928,
        "Caso 1: Biblioteca Central UNCP  ·  Caso 2: TecnoMarket Perú  ·  Django REST Framework",
        ha="center", va="center", fontsize=11, color="#5B687A",
    )

    y_clientes, y_acceso = 78, 59
    y_drf, y_dominio, y_datos = 40, 21, 3

    fuentes = fila(ax, "CLIENTES", y_clientes, [
        "Campus virtual UNCP", "App móvil\niOS / Android",
        "Postman /\nSwagger UI", "Admin Django",
    ], COLORES["cliente"])
    destinos = fila(ax, "ACCESO Y SEGURIDAD", y_acceso, [
        "api_proyecto/urls.py\nDefaultRouter",
        "Token · Session · JWT",
        "CORS · Throttling\n429 + logs",
        "Permisos por rol",
    ], COLORES["acceso"])
    flechas(ax, y_clientes, fuentes, y_acceso + 12)


    fuentes = fila(ax, "CAPA DRF", y_drf, [
        "ViewSets\ny @action",
        "Serializers\n(nested / calculados)",
        "Filtros\ny paginación",
        "drf-spectacular\nOpenAPI 3.0",
    ], COLORES["drf"])
    flechas(ax, y_acceso, destinos, y_drf + 12)


    destinos = fila(ax, "APPS DE DOMINIO", y_dominio, [
        "accounts\nUsuario personalizado",
        "biblioteca\nLibros · Autores\nPréstamos",
        "tecnomarket\nProductos · Carrito\nÓrdenes · Reseñas",
        "common\nPermisos · throttles\nPaginación · logs",
    ], COLORES["dominio"])
    flechas(ax, y_drf, fuentes, y_dominio + 12)

    datos = fila(ax, "PERSISTENCIA", y_datos, [
        "SQLite (db.sqlite3)  ·  ORM de Django  ·  modelos y migraciones",
    ], COLORES["datos"])
    for x in destinos:
        ax.annotate(
            "", xy=(datos[0], y_datos + 12), xytext=(x, y_dominio),
            arrowprops=dict(
                arrowstyle="-|>", color="#7B8CA6", lw=1.1,
                connectionstyle="arc3,rad=0.08",
            ),
            zorder=1,
        )

    fig.text(
        0.5, 0.018,
        "Documentación: /api/docs/ (Swagger UI) · /api/redoc/ · /api/schema/   |   "
        "Datos: python scripts/populate_data.py",
        ha="center", va="center", fontsize=9.5, color="#5B687A",
    )

    SALIDA.parent.mkdir(exist_ok=True)
    fig.savefig(SALIDA, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[OK] Diagrama generado: {SALIDA}")


if __name__ == "__main__":
    main()
