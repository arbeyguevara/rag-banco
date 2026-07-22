"""
Crawler para el sitio de BBVA Colombia.
Parte de unas URLs raíz, descubre enlaces internos y los recorre en cascada,
guardando HTML crudo y texto limpio. Mapea el sitio automáticamente.
"""

import os
import time
from collections import deque
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
}

# Puntos de entrada del crawler
SEED_URLS = [
    # Raíces principales
    "https://www.bbva.com.co/personas.html",
    "https://www.bbva.com.co/empresas.html",
    "https://www.bbva.com.co/personas/sitemap.html",
    # Hubs de cada categoría de personas (por si algún enlace no se sigue)
    "https://www.bbva.com.co/personas/productos/cuentas.html",
    "https://www.bbva.com.co/personas/productos/tarjetas.html",
    "https://www.bbva.com.co/personas/productos/prestamos.html",
    "https://www.bbva.com.co/personas/productos/inversion.html",
    "https://www.bbva.com.co/personas/productos/seguros.html",
    "https://www.bbva.com.co/personas/servicios-digitales.html",
    "https://www.bbva.com.co/personas/atencion-al-cliente.html",
    # Secciones informativas que suelen colgar aparte
    "https://www.bbva.com.co/personas/informacion-de-interes/tramites-certificados-y-consultas.html",
    "https://www.bbva.com.co/personas/informacion-practica.html",
    "https://www.bbva.com.co/personas/blog.html",
    # Hubs de empresas
    "https://www.bbva.com.co/empresas/productos/cuentas.html",
    "https://www.bbva.com.co/empresas/productos/tarjetas.html",
    "https://www.bbva.com.co/empresas/productos/prestamos.html",
    "https://www.bbva.com.co/empresas/productos/comex.html",
    "https://www.bbva.com.co/empresas/servicios-digitales.html",
]

# Solo seguimos enlaces dentro de este dominio
DOMINIO = "www.bbva.com.co"

# No queremos seguir estos (PDFs, login, enlaces externos disfrazados, etc.)
EXCLUIR = ("/content/dam/", ".pdf", "#", "javascript:", "mailto:", "tel:",
           "personas.bbvanet", "cuenta.bbva", "bbvanet", "e-bbva")

MAX_PAGINAS = 1000   # tope de seguridad para no crawlear infinito

RAW_DIR = "data/raw"
CLEAN_DIR = "data/clean"


def es_pagina_de_error(html: str) -> bool:
    return "Algo salió mal" in html or "Reference ID" in html


def url_valida(url: str) -> bool:
    """Decide si una URL debe crawlearse: mismo dominio, no excluida, es .html o carpeta."""
    parsed = urlparse(url)
    if parsed.netloc != DOMINIO:
        return False
    if any(x in url for x in EXCLUIR):
        return False
    # Nos quedamos con páginas de contenido (.html) o rutas sin extensión
    if url.endswith(".html") or parsed.path.endswith("/") or "." not in parsed.path.split("/")[-1]:
        return True
    return False


def url_to_filename(url: str) -> str:
    path = url.split("bbva.com.co/")[-1]
    path = path.replace(".html", "").replace("/", "_").strip("_")
    return path or "index"


def extraer_enlaces(html: str, url_base: str) -> list[str]:
    """Saca todos los enlaces internos de una página."""
    soup = BeautifulSoup(html, "lxml")
    enlaces = set()
    for a in soup.find_all("a", href=True):
        url_abs = urljoin(url_base, a["href"])
        url_abs = url_abs.split("#")[0].split("?")[0]  # quita anclas y query params
        if url_valida(url_abs):
            enlaces.add(url_abs)
    return list(enlaces)


def extract_clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    ruido = {"Días", "Horas", "Minutos", "Segundos", "Pie de página",
             "PUBLICIDAD", "Anterior", "Siguiente", "Cerrar", "Ver más",
             "Ver menos", "Más información", "Conoce más", "Conocer más",
             "Abrir cuenta", "Abrir una cuenta", "Abre tu cuenta",
             "Solicitar tarjeta", "Solicítalo ya", "Ir a la App",
             "Términos y condiciones", "Descárgala",
             "1 de 1", "1 de 2", "1 de 3", "1 of 3", "1 of 4"}

    text = soup.get_text(separator="\n")
    limpias = []
    for l in text.splitlines():
        l = l.strip()
        if not l or l in ruido or len(l) < 3:
            continue
        limpias.append(l)
    return "\n".join(limpias)


def save_raw_html(html: str, filename: str):
    os.makedirs(RAW_DIR, exist_ok=True)
    with open(os.path.join(RAW_DIR, f"{filename}.html"), "w", encoding="utf-8") as f:
        f.write(html)


def save_clean_text(text: str, filename: str):
    os.makedirs(CLEAN_DIR, exist_ok=True)
    with open(os.path.join(CLEAN_DIR, f"{filename}.txt"), "w", encoding="utf-8") as f:
        f.write(text)


def crawl():
    """Recorre el sitio en anchura (BFS). Si una página ya fue descargada
    en una corrida anterior, la reutiliza desde disco en vez de re-scrapearla."""
    por_visitar = deque(SEED_URLS)
    visitadas = set()
    exitosas = 0
    reutilizadas = 0

    # Mapa de "nombre de archivo ya en disco" -> por si ya lo scrapeamos antes
    ya_en_disco = set()
    if os.path.exists(RAW_DIR):
        ya_en_disco = {f[:-5] for f in os.listdir(RAW_DIR) if f.endswith(".html")}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent=HEADERS["User-Agent"], locale="es-CO",
            viewport={"width": 1366, "height": 768},
        )
        page = context.new_page()

        while por_visitar and len(visitadas) < MAX_PAGINAS:
            url = por_visitar.popleft()
            if url in visitadas:
                continue
            visitadas.add(url)
            filename = url_to_filename(url)

            if filename in ya_en_disco:
                # Ya la tenemos: la leemos del disco, sin tocar el navegador
                with open(os.path.join(RAW_DIR, f"{filename}.html"), "r", encoding="utf-8") as f:
                    html = f.read()
                reutilizadas += 1
                print(f"[reutilizada] {filename} (ya estaba en disco)")
            else:
                try:
                    page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    page.wait_for_timeout(2500)
                    html = page.content()
                    if es_pagina_de_error(html):
                        print(f"  [BLOQUEADO] {url}")
                        continue
                except Exception as e:
                    print(f"  [ERROR] {url}: {type(e).__name__}")
                    continue

                save_raw_html(html, filename)
                clean = extract_clean_text(html)
                save_clean_text(clean, filename)
                exitosas += 1
                print(f"[{exitosas} nuevas] OK {filename} ({len(clean)} chars)")
                time.sleep(0.5)

            # En ambos casos (nueva o reutilizada), seguimos extrayendo enlaces para avanzar el crawl
            nuevos = extraer_enlaces(html, url)
            agregados = 0
            for n in nuevos:
                if n not in visitadas and n not in por_visitar:
                    por_visitar.append(n)
                    agregados += 1
            print(f"    +{agregados} enlaces nuevos encontrados, cola: {len(por_visitar)}")

        browser.close()

    print(f"\nCrawl terminado. {exitosas} páginas nuevas, {reutilizadas} reutilizadas de disco, "
          f"{len(visitadas)} visitadas en total.")


if __name__ == "__main__":
    crawl()