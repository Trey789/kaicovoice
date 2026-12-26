#!/usr/bin/env python3
"""Stamp src/pages/**/*.html into deployable HTML with one shared head, nav and footer.
Zero dependencies. `python3 build.py` writes the site and exits 1 on any check failure.
Spec: vault schema/specs/2026-09-07-kaicovoice-site-design.md, section 7."""
import datetime
from html import unescape
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://www.kaicovoice.com"
GA4_ID = ""  # "G-XXXXXXXXXX" once Trey creates the property (spec 11.1); empty means no snippet. It sets cookies, so add it to both privacy pages first. Visits are counted by Vercel (head.html)
TITLE_MAX = 61
BANNED = [r"trey@kaicovoice\.com",  # mailbox lapsed 2026-08-08; the operator inbox is trey.kaico@gmail.com
          r"\$250", r"\bcancel anytime\b", r"\bno contract\b", r"\bsample data\b", "—", "–"]
STATIC = {"/robots.txt", "/sitemap.xml", "/llms.txt"}
LLMS_SECTIONS = (
    ("English: overview", (
        ("/", "Google listing and website services for trade businesses, in three sizes from $299 per month."),
        ("/about", "Trey Jordan started the business in 2022 and runs Kaico Voice, Kaico LLC’s service for the trades, from Tulsa, Oklahoma. Find contact details and examples of the work."),
        ("/pricing", "One package in three sizes: Google Listing $299 per month plus $299 setup, Front Door $499 per month plus $1,500 for the site, Front Door + Growth $1,750 per month plus ad spend. Cancellation requires 30 days’ written notice."),
        ("/proof", "Examples of completed client work and how Kaico checks reported numbers."),
        ("/start", "Request a review of your website, listing, phone or job workflow."),
        ("/tulsa", "Google listing management and websites in Tulsa, Oklahoma for trade businesses: founder-operated, delivered remotely, with pricing."),
    )),
    ("English: services", (
        ("/services/front-door", "Front Door: Google listing management plus a site of up to 8 pages built for Google and AI search, with online booking and a job system. $499 per month plus $1,500 for the site."),
        ("/services/phone", "Reference page: Kaico Voice no longer sells phone answering to new clients. What an answering service does and what to test before buying one."),
        ("/services/websites", "Website builds with contact and quote-request paths."),
        ("/services/job-system", "One jobs board for quote requests and bookings, with phone alerts, quotes and PDF invoices."),
        ("/services/google-business-profile", "Google Business Profile setup and ongoing care."),
        ("/services/google-ads", "Managed search and call advertising; ad spend is separate."),
        ("/services/business-consulting", "Business and AI automation consulting in Tulsa. A workflow map for one process, with implementation quoted separately."),
    )),
    ("English: guides", (
        ("/guides", "Hub for the three guides on answering service and AI receptionist cost, with links to the coverage checker and pricing."),
        ("/guides/answering-service-cost", "Compare per-minute and per-call live answering rates with Kaico Voice’s AI base fees. Free monthly and first-year cost calculator."),
        ("/guides/ai-receptionist-cost", "What drives the price of an AI receptionist and what to confirm in writing before buying one."),
        ("/guides/ai-receptionist-vs-answering-service", "Compare live answering with an AI receptionist for HVAC and plumbing. Compare transfer fees per attempt or connection and download a five-call worksheet."),
    )),
    ("English: policies", (
        ("/client-agreement", "Payment, ownership, cancellation and service terms."),
        ("/privacy", "How information is handled, including calls to the AI receptionist."),
        ("/terms", "Website, service and SMS terms."),
        ("/sms", "SMS consent, message types and opt-out details."),
    )),
    ("English: tools", (
        ("/tools/after-hours-coverage-checker", "Free checker: enter the hours your shop answers and see the unanswered hours, nights and weekend days each week."),
    )),
    ("Español: información general", (
        ("/es", "Servicios de perfil de Google y sitios web para oficios, en tres tamaños desde $299 al mes."),
        ("/es/about", "Trey Jordan inició el negocio en 2022 y dirige Kaico Voice, el servicio de Kaico LLC para empresas de oficios, desde Tulsa, Oklahoma. Contacto y ejemplos de proyectos."),
        ("/es/pricing", "Un paquete en tres tamaños: Google Listing $299 al mes más $299 de configuración, Front Door $499 al mes más $1,500 por el sitio, Front Door + Growth $1,750 al mes más la inversión en anuncios. Para cancelar, avisa por escrito con 30 días de anticipación."),
        ("/es/proof", "Ejemplos de trabajo realizado y cómo Kaico verifica las cifras publicadas."),
        ("/es/start", "Solicita una revisión de tu sitio, perfil, teléfono o proceso de trabajos."),
        ("/es/tulsa", "Gestión de perfiles de Google y sitios web en Tulsa, Oklahoma para negocios de oficios: dirigida por su fundador, entregada a distancia, con precios."),
    )),
    ("Español: servicios", (
        ("/es/services/front-door", "Front Door: gestión del perfil de Google más un sitio de hasta 8 páginas hecho para Google y la búsqueda con IA, con reservas en línea y sistema de trabajos. $499 al mes más $1,500 por el sitio."),
        ("/es/services/phone", "Página de referencia: Kaico Voice ya no vende atención telefónica a clientes nuevos. Qué hace un servicio de atención y qué probar antes de contratar uno."),
        ("/es/services/websites", "Creación de sitios web con opciones de contacto y solicitud de cotización."),
        ("/es/services/job-system", "Un tablero para solicitudes y reservas, con avisos en el teléfono, cotizaciones y facturas en PDF."),
        ("/es/services/google-business-profile", "Configuración y mantenimiento del Perfil de Negocio de Google."),
        ("/es/services/google-ads", "Gestión de anuncios de búsqueda y llamadas; inversión publicitaria aparte."),
        ("/es/services/business-consulting", "Consultoría de automatización en Tulsa. Mapa de un proceso y plan de mejoras con implementación por separado."),
    )),
    ("Español: guías", (
        ("/es/guides", "Índice de las tres guías sobre el costo de un servicio de contestación y de una recepcionista con IA, con enlaces al verificador de cobertura y a los precios."),
        ("/es/guides/answering-service-cost", "Calculadora de costos mensuales y anuales de atención telefónica. Tarifas por minuto, por llamada y base de Kaico Voice."),
        ("/es/guides/ai-receptionist-cost", "Qué determina el precio de una recepcionista con IA y qué confirmar por escrito antes de contratar una."),
        ("/es/guides/ai-receptionist-vs-answering-service", "Atención humana o recepcionista con IA para climatización y plomería. Compara cargos por intento o conexión y descarga cinco pruebas."),
    )),
    ("Español: políticas", (
        ("/es/client-agreement", "Condiciones de pago, propiedad, cancelación y servicio."),
        ("/es/privacy", "Tratamiento de datos, incluidas las llamadas a la recepcionista con IA."),
        ("/es/terms", "Condiciones del sitio web, los servicios y los SMS."),
        ("/es/sms", "Consentimiento, tipos de mensajes y baja del programa de SMS."),
    )),
    ("Español: herramientas", (
        ("/es/tools/after-hours-coverage-checker", "Verificador gratuito: ingresa las horas en que tu negocio contesta y ve las horas, noches y fines de semana sin cobertura."),
    )),
)
GA4_SNIPPET = ('<script async src="https://www.googletagmanager.com/gtag/js?id={id}"></script>'
               '<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}'
               'gtag("js",new Date());gtag("config","{id}");</script>')


def read(p):
    return p.read_text(encoding="utf-8")


def parse(path):
    """Return (meta dict, body) from a page whose first thing is a <!-- meta ... --> block."""
    text = read(path)
    m = re.match(r"\s*<!--\s*meta\n(.*?)\n-->\s*", text, re.S)
    if not m:
        return None, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def output_path(route):
    return "index.html" if route == "/" else route.strip("/") + ".html"


def lastmod(root, page):
    """Date the deployed HTML, including changes from shared templates and JSON-LD."""
    path = output_path(page["canonical"])
    try:
        previous = subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, cwd=root)
        if previous.returncode == 0:
            if previous.stdout != page["html"].encode("utf-8"):
                return datetime.date.today().isoformat()
            out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path],
                                 capture_output=True, text=True, cwd=root).stdout.strip()
            if out:
                return out
    except OSError:
        pass
    return datetime.date.fromtimestamp(page["src"].stat().st_mtime).isoformat()


def json_ld(data):
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{payload}</script>\n'


def breadcrumbs(body, route):
    """Use visible links plus the current label. Services and Tools have no hub URL."""
    trail = re.search(r'<p class="breadcrumbs">(.*?)</p>', body, re.S)
    if not trail:
        return ""
    text = trail.group(1)
    parents = re.findall(r'<a href="(/[^"]*)">([^<]+)</a>', text)
    label = text.rsplit(" / ", 1)[-1].strip()
    if not parents or not label or "<" in label:
        return ""
    items = [{"@type": "ListItem", "position": pos, "name": unescape(name), "item": SITE + path}
             for pos, (path, name) in enumerate([*parents, (route, label)], 1)]
    return json_ld({"@context": "https://schema.org", "@type": "BreadcrumbList",
                    "itemListElement": items})


def page_schema(root, meta, lang):
    if meta.get("about") == "true":
        url = SITE + meta["canonical"]
        return json_ld({"@context": "https://schema.org", "@type": "AboutPage",
                        "@id": url + "#about", "url": url, "inLanguage": lang,
                        "name": unescape(meta["title"].split(" | ")[0]),
                        "description": unescape(meta["description"]),
                        "mainEntity": {"@id": SITE + "/#organization"}})
    if not meta.get("schema"):
        return ""
    raw = read(root / "src" / meta["schema"])
    if lang == "en":
        return f'<script type="application/ld+json">{raw}</script>\n'
    # Keep shared identities, never copy English offers or FAQ answers into Spanish.
    source = json.loads(raw)
    for node in source.get("@graph", [source]):
        if node.get("@type") == "Service":
            return json_ld({"@context": "https://schema.org", "@type": "Service",
                            "@id": node["@id"], "provider": node["provider"],
                            "name": unescape(meta["title"].split(" | ")[0]),
                            "description": unescape(meta["description"]),
                            "url": SITE + meta["canonical"]})
    return ""


def faq_from_body(body):
    """Use only simple, fully visible FAQ entries on opted-in pages."""
    body = re.sub(r'<!--.*?-->', '', body, flags=re.DOTALL)
    pairs = re.findall(r'<details>\s*<summary>([^<]+)</summary>\s*<p>([^<]+)</p>\s*</details>', body)
    if not pairs or len(pairs) != body.count("<details>"):
        raise ValueError("FAQ markup changed. Check the visible questions and answers.")
    return json_ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": unescape(q),
         "acceptedAnswer": {"@type": "Answer", "text": unescape(a)}}
        for q, a in pairs]})


def render(root, meta, body, partials, lang="en"):
    c = meta["canonical"]
    org = "organization.es.json" if lang == "es" else "organization.json"
    schema = f'<script type="application/ld+json">{read(root / "src" / "schema" / org)}</script>\n'
    schema += page_schema(root, meta, lang) + breadcrumbs(body, c)
    if meta.get("faq_from_body") == "true":
        schema += faq_from_body(body)
    noindex = meta.get("noindex", "false").lower() == "true"
    nav = re.sub(rf'(<a href="{re.escape(c)}")', r'\1 aria-current="page"', partials["nav"])
    html = partials["head"] + nav + body + partials["footer"]
    # Focused offers keep the global navigation and footer without the WebGL
    # background or the extra mobile action. Standard pages render as before.
    focused = meta.get("layout") == "focused"
    html = re.sub(r"{{#standard}}(.*?){{/standard}}", "" if focused else r"\1", html, flags=re.S)
    english = c[3:] or "/" if lang == "es" else c
    spanish = c if lang == "es" else "/es" + ("" if c == "/" else c)
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{code}" href="{SITE}{path}" />'
        for code, path in (("en", english), ("es", spanish), ("x-default", english)))
    switch = ('<div class="lang-switch" role="group" aria-label="Language / Idioma">'
              f'<a href="{english}" lang="en" hreflang="en"' + (' aria-current="page"' if lang == "en" else '') + '>EN</a>'
              f'<a href="{spanish}" lang="es" hreflang="es"' + (' aria-current="page"' if lang == "es" else '') + '>ES</a></div>')
    fills = {
        "{{page_css}}": (f'<link rel="stylesheet" href="/assets/{meta["stylesheet"]}.css" />\n'
                         if meta.get("stylesheet") else ""),
        "{{title}}": meta["title"],
        "{{description}}": meta["description"],
        "{{canonical}}": SITE + c,
        "{{og_title}}": meta.get("og_title", meta["title"]),
        "{{schema_jsonld}}": schema,
        "{{ga4}}": GA4_SNIPPET.format(id=GA4_ID) if GA4_ID else "",
        "{{robots}}": '<meta name="robots" content="noindex, nofollow" />' if noindex else "",
        "{{lead_form}}": partials["lead-form"].rstrip("\n"),
        "{{phone_limits}}": partials["phone-limits"].rstrip("\n"),
        "{{lang}}": lang,
        "{{skip_link}}": "Ir al contenido" if lang == "es" else "Skip to content",
        "{{hreflang}}": alternates,
        "{{language_switch}}": switch,
        "{{og_locale}}": "es_US" if lang == "es" else "en_US",
        "{{og_image_alt}}": "Kaico Voice, asistente que atiende llamadas las 24 horas" if lang == "es" else "Kaico Voice, AI receptionist that answers and books 24/7",
    }
    for k, v in fills.items():
        html = html.replace(k, v)
    return html


def check(root, pages):
    errs, seen = [], {"title": {}, "description": {}, "canonical": {}}
    paths = {p["canonical"] for p in pages} | STATIC
    for p in pages:
        # checks run on what a browser renders; HTML comments (the P0-T8 / P1 pending-link markers) are not content
        c, m, html = p["canonical"], p["meta"], re.sub(r"<!--.*?-->", "", p["html"], flags=re.S)
        t, d = m.get("title", ""), m.get("description", "")
        for k in ("title", "description", "canonical"):
            if not m.get(k):
                errs.append(f"{c}: missing {k}")
        if t and ("|" not in t or " - " in t or len(t) > TITLE_MAX):
            errs.append(f"{c}: bad title {t!r}")
        if d and not 70 <= len(d) <= 160:
            errs.append(f"{c}: description length {len(d)}")
        for k, v in (("title", t), ("description", d), ("canonical", c)):
            if v and v in seen[k]:
                errs.append(f"{c}: duplicate {k} with {seen[k][v]}")
            seen[k][v] = c
        for b in BANNED:
            if re.search(b, html, re.I):
                errs.append(f"{c}: banned string {b!r}")
        h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        if len(h1s) != 1:
            errs.append(f"{c}: {len(h1s)} h1 tags")
        for h in h1s:
            if re.search(r"\bAI\b|receptionist", h, re.I):
                errs.append(f"{c}: h1 mentions AI/receptionist")
        for img in re.findall(r"<img[^>]*>", html):
            if "alt=" not in img:
                errs.append(f"{c}: img without alt")
        for href in set(re.findall(r'href="(/[^"#?]*)"', html)):
            if href.endswith(".html"):
                errs.append(f"{c}: .html link {href}")
            elif href not in paths and not (root / href.strip("/")).exists() \
                    and not (root / (href.strip("/") + ".html")).exists():
                errs.append(f"{c}: dead link {href}")
    return errs


def build(root=ROOT, write=True):
    """Render every page. Returns (errors, outputs). Writes files only when write=True and there are no errors."""
    src = root / "src"
    partials = {n: read(src / "partials" / f"{n}.html") for n in ("head", "nav", "footer", "lead-form", "phone-limits")}
    spanish = dict(partials)
    if (src / "pages" / "es").exists():
        spanish.update({n: read(src / "partials" / f"{n}.es.html") for n in ("nav", "footer", "lead-form", "phone-limits")})
    pages, errs = [], []
    for path in sorted((src / "pages").rglob("*.html")):
        meta, body = parse(path)
        if meta is None:
            errs.append(f"{path}: missing meta block")
            continue
        rel = "/" + str(path.relative_to(src / "pages"))[:-5]
        meta.setdefault("canonical", {"/index": "/", "/es/index": "/es"}.get(rel, rel))
        if rel in ("/404", "/es/404"):
            meta["noindex"] = "true"
        for k in ("title", "description"):
            meta.setdefault(k, "")
        lang = "es" if path.relative_to(src / "pages").parts[0] == "es" else "en"
        pages.append({"meta": meta, "canonical": meta["canonical"], "src": path,
                      "html": render(root, meta, body, spanish if lang == "es" else partials, lang)})
    errs += check(root, pages)
    indexable = [p for p in pages if p["meta"].get("noindex", "false").lower() != "true"]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"  <url><loc>{SITE}{p['canonical']}</loc><lastmod>{lastmod(root, p)}</lastmod></url>"
                for p in indexable]
    sitemap.append("</urlset>")
    llms = ["# Kaico Voice",
            "> Kaico Voice is Kaico LLC’s service for trade businesses. Founder Trey Jordan runs it from Tulsa, Oklahoma. "
            "Services include Google listing management, websites with prices and online booking, job systems and Google Ads.", ""]
    by_canonical = {p["canonical"]: p for p in indexable}
    for heading, entries in LLMS_SECTIONS:
        links = [f"- [{by_canonical[path]['meta']['title']}]({SITE}{path}): {summary}"
                 for path, summary in entries if path in by_canonical]
        if links:
            llms += [f"## {heading}", *links, ""]
    for heading, prefix in (("English: industries", "/industries/"), ("Español: sectores", "/es/industries/")):
        links = [f"- [{p['meta']['title']}]({SITE}{path}): {p['meta']['description']}"
                 for path, p in by_canonical.items() if path.startswith(prefix)]
        if links:
            llms += [f"## {heading}", *links, ""]
    out = {p["canonical"]: p["html"] for p in pages}
    out["sitemap.xml"] = "\n".join(sitemap) + "\n"
    out["llms.txt"] = "\n".join(llms) + "\n"
    if errs or not write:
        return errs, out
    for p in pages:
        op = root / output_path(p["canonical"])
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(p["html"], encoding="utf-8")
    (root / "sitemap.xml").write_text(out["sitemap.xml"], encoding="utf-8")
    (root / "llms.txt").write_text(out["llms.txt"], encoding="utf-8")
    return errs, out


if __name__ == "__main__":
    errors, result = build()
    if errors:
        print("\n".join("FAIL " + e for e in errors))
        sys.exit(1)
    n = len([k for k in result if k.startswith("/")])
    print(f"OK {n} pages, {result['sitemap.xml'].count('<loc>')} indexable, sitemap.xml and llms.txt written")
