"""
Crawler para el sitio de BBVA Colombia.
Parte de unas URLs raíz, descubre enlaces internos y los recorre en cascada,
guardando HTML crudo, texto limpio y un mapa filename -> URL real.
"""

import os
import time
import json
from collections import deque
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
}

SEED_URLS = [
    "https://www.bbva.com.co/personas.html",
    "https://www.bbva.com.co/empresas.html",
    "https://www.bbva.com.co/personas/sitemap.html",
    "https://www.bbva.com.co/personas/productos/cuentas.html",
    "https://www.bbva.com.co/personas/productos/tarjetas.html",
    "https://www.bbva.com.co/personas/productos/prestamos.html",
    "https://www.bbva.com.co/personas/productos/inversion.html",
    "https://www.bbva.com.co/personas/productos/seguros.html",
    "https://www.bbva.com.co/personas/servicios-digitales.html",
    "https://www.bbva.com.co/personas/atencion-al-cliente.html",
    "https://www.bbva.com.co/personas/informacion-de-interes/tramites-certificados-y-consultas.html",
    "https://www.bbva.com.co/personas/informacion-practica.html",
    "https://www.bbva.com.co/personas/blog.html",
    "https://www.bbva.com.co/empresas/productos/cuentas.html",
    "https://www.bbva.com.co/empresas/productos/tarjetas.html",
    "https://www.bbva.com.co/empresas/productos/prestamos.html",
    "https://www.bbva.com.co/empresas/productos/comex.html",
    "https://www.bbva.com.co/empresas/servicios-digitales.html",
]

DOMINIO = "www.bbva.com.co"

EXCLUIR = ("/content/dam/", ".pdf", "#", "javascript:", "mailto:", "tel:",
           "personas.bbvanet", "cuenta.bbva", "bbvanet", "e-bbva",
           ".pag-") 

MAX_PAGINAS = 600

RAW_DIR = "data/raw"
CLEAN_DIR = "data/clean"


def es_pagina_de_error(html: str) -> bool:
    return "Algo salió mal" in html or "Reference ID" in html


def url_valida(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.netloc != DOMINIO:
        return False
    if any(x in url for x in EXCLUIR):
        return False
    if url.endswith(".html") or parsed.path.endswith("/") or "." not in parsed.path.split("/")[-1]:
        return True
    return False


def url_to_filename(url: str) -> str:
    path = url.split("bbva.com.co/")[-1]
    path = path.replace(".html", "").replace("/", "_").strip("_")
    return path or "index"


def extraer_enlaces(html: str, url_base: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    enlaces = set()
    for a in soup.find_all("a", href=True):
        url_abs = urljoin(url_base, a["href"])
        url_abs = url_abs.split("#")[0].split("?")[0]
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


def guardar_mapa_urls(visitadas: set):
    """Guarda un JSON: filename -> URL real. Complementa 'visitadas' con
    los archivos ya en disco cuyas URLs se pueden reconstruir."""
    mapa = {url_to_filename(url): url for url in visitadas}

    # Complementar con archivos huérfanos ya descargados
    if os.path.exists(RAW_DIR):
        for archivo in os.listdir(RAW_DIR):
            if not archivo.endswith(".html"):
                continue
            filename = archivo[:-5]
            if filename in mapa:
                continue
            # Reconstruir URL a partir del nombre-archivo (aproximado pero funcional)
            ruta = filename.replace("_", "/")
            url_reconstruida = f"https://www.bbva.com.co/{ruta}.html"
            mapa[filename] = url_reconstruida

    ruta_out = os.path.join(RAW_DIR, "_url_map.json")
    with open(ruta_out, "w", encoding="utf-8") as f:
        json.dump(mapa, f, ensure_ascii=False, indent=2)
    print(f"  Mapa de URLs guardado en {ruta_out} ({len(mapa)} entradas).")


def crawl():
    por_visitar = deque(SEED_URLS)
    visitadas = set()
    exitosas = 0
    reutilizadas = 0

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

            nuevos = extraer_enlaces(html, url)
            agregados = 0
            for n in nuevos:
                if n not in visitadas and n not in por_visitar:
                    por_visitar.append(n)
                    agregados += 1
            print(f"    +{agregados} enlaces nuevos encontrados, cola: {len(por_visitar)}")

        browser.close()

    # Guardamos el mapa filename -> URL real, para la ingesta
    guardar_mapa_urls(visitadas)

    print(f"\nCrawl terminado. {exitosas} páginas nuevas, {reutilizadas} reutilizadas de disco, "
          f"{len(visitadas)} visitadas en total.")


if __name__ == "__main__":
    crawl()