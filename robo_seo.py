#!/usr/bin/env python3
"""
Robô 1 — Motor Automático de SEO por Nicho (Leite Soares Consultoria)
Roda 100% grátis no GitHub Actions (Python stdlib, zero dependências externas).
- Publica lotes automáticos de páginas de nicho (high-intent, baixa concorrência)
- Atualiza hub guias-por-ramo.html, sitemap.xml, sitemap.txt, robots.txt e chave IndexNow
- Monta a pasta limpa _site/ pronta para deploy direto no GitHub Pages
- Notifica buscadores compatíveis via protocolo IndexNow após o deploy
"""

import argparse
import datetime
import html
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://sainho.github.io/guia-regularizacao"
HOST = "sainho.github.io"
VETRA_CTA = "https://vetra-blue-rho.vercel.app/api/go?s=guia-regularizacao"
INDEXNOW_KEY = "a7f3c91d4b8e20569c1a4e7f2b8d6031"
STATE_FILE = Path("seo_state.json")
NICHOS_FILE = Path("nichos.json")
HUB_FILENAME = "guias-por-ramo.html"

CORE_PAGES = [
    ("", "1.0", "Página Principal — Guia & Checklist Prático de Regularização"),
    ("documentos-alvara-funcionamento.html", "0.9", "Documentos para Alvará de Funcionamento"),
    ("checklist-antes-de-alugar-ponto-comercial.html", "0.9", "Checklist Antes de Alugar Ponto Comercial"),
    ("checklist-vistoria-vigilancia-sanitaria.html", "0.9", "Checklist Pré-Vistoria da Vigilância Sanitária"),
]

SHARED_CSS = """
:root {
  --navy: #0B132B;
  --navy-soft: #162244;
  --teal: #0F766E;
  --teal-hover: #115E59;
  --mint: #5EEAD4;
  --bg: #F8FAFC;
  --card: #FFFFFF;
  --ink: #0F172A;
  --muted: #475569;
  --border: #E2E8F0;
  --warn-bg: #FEF3C7;
  --warn-ink: #92400E;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}
header.topbar {
  background: var(--navy);
  color: #FFFFFF;
  border-bottom: 3px solid var(--teal);
  padding: 16px 20px;
}
.topbar-inner {
  max-width: 860px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.brand {
  color: #FFFFFF;
  text-decoration: none;
  font-weight: 700;
  font-size: 0.95rem;
  letter-spacing: 0.02em;
}
.brand span {
  display: block;
  font-weight: 400;
  font-size: 0.78rem;
  color: #CBD5E1;
}
.top-cta {
  background: var(--teal);
  color: #FFFFFF;
  text-decoration: none;
  font-weight: 600;
  font-size: 0.88rem;
  padding: 9px 16px;
  border-radius: 8px;
  transition: background 0.15s ease;
}
.top-cta:hover { background: var(--teal-hover); }
main {
  max-width: 860px;
  margin: 0 auto;
  padding: 28px 20px 64px;
}
nav.breadcrumb {
  font-size: 0.84rem;
  color: var(--muted);
  margin-bottom: 18px;
}
nav.breadcrumb a {
  color: var(--teal);
  text-decoration: none;
  font-weight: 500;
}
nav.breadcrumb a:hover { text-decoration: underline; }
.hero {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 28px 24px;
  margin-bottom: 24px;
}
.tag {
  display: inline-block;
  background: #F0FDFA;
  color: var(--teal);
  border: 1px solid #99F6E4;
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 4px 10px;
  border-radius: 999px;
  margin-bottom: 12px;
}
h1 {
  font-size: clamp(1.6rem, 3.6vw, 2.2rem);
  line-height: 1.2;
  color: var(--navy);
  margin: 0 0 14px;
}
.lead {
  font-size: 1.04rem;
  color: var(--muted);
  margin: 0;
}
article.content {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 28px 24px;
}
h2 {
  font-size: 1.3rem;
  color: var(--navy);
  margin: 28px 0 12px;
  padding-bottom: 6px;
  border-bottom: 2px solid #F1F5F9;
}
h2:first-child { margin-top: 0; }
h3 {
  font-size: 1.04rem;
  color: var(--teal);
  margin: 20px 0 8px;
}
p { margin: 0 0 14px; }
ul { margin: 0 0 18px; padding-left: 22px; }
li { margin-bottom: 8px; }
.checklist {
  list-style: none;
  padding-left: 0;
}
.checklist li {
  position: relative;
  padding: 10px 12px 10px 38px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-bottom: 10px;
}
.checklist li::before {
  content: "✓";
  position: absolute;
  left: 12px;
  top: 10px;
  width: 18px;
  height: 18px;
  border-radius: 4px;
  background: var(--teal);
  color: #FFFFFF;
  font-size: 0.78rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 18px;
  text-align: center;
}
.errors-list {
  list-style: none;
  padding-left: 0;
}
.errors-list li {
  position: relative;
  padding: 10px 12px 10px 36px;
  background: #FFF7ED;
  border: 1px solid #FED7AA;
  border-radius: 8px;
  margin-bottom: 10px;
  color: #7C2D12;
}
.errors-list li::before {
  content: "!";
  position: absolute;
  left: 12px;
  top: 10px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #EA580C;
  color: #FFFFFF;
  font-size: 0.76rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.notice {
  background: var(--warn-bg);
  color: var(--warn-ink);
  border-left: 4px solid #D97706;
  padding: 14px 16px;
  border-radius: 8px;
  font-size: 0.94rem;
  margin: 20px 0;
}
.cta-box {
  background: var(--navy);
  color: #FFFFFF;
  border-radius: 14px;
  padding: 28px 24px;
  margin: 30px 0 10px;
  border-top: 4px solid var(--mint);
}
.cta-box h2 {
  color: #FFFFFF;
  border-bottom: none;
  margin-top: 0;
  margin-bottom: 10px;
  padding-bottom: 0;
  font-size: 1.38rem;
}
.cta-box p { color: #CBD5E1; margin-bottom: 14px; }
.cta-box ul { color: #E2E8F0; margin-bottom: 20px; }
.cta-btn {
  display: inline-block;
  background: var(--teal);
  color: #FFFFFF;
  text-decoration: none;
  font-weight: 700;
  font-size: 1rem;
  padding: 14px 22px;
  border-radius: 10px;
  transition: background 0.15s ease;
}
.cta-btn:hover { background: var(--teal-hover); }
.cta-meta {
  display: block;
  margin-top: 10px;
  font-size: 0.84rem;
  color: #94A3B8;
}
.faq-item {
  border-top: 1px solid var(--border);
  padding: 14px 0;
}
.faq-item:first-of-type { border-top: none; }
.faq-item h3 { margin-top: 0; color: var(--navy); font-size: 1.02rem; }
.related {
  margin-top: 28px;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 22px 24px;
}
.related h2 { margin-top: 0; font-size: 1.15rem; }
.related ul { margin-bottom: 0; list-style: none; padding-left: 0; }
.related li { margin-bottom: 10px; }
.related a { color: var(--teal); font-weight: 600; text-decoration: none; }
.related a:hover { text-decoration: underline; }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 14px;
  margin-top: 14px;
}
.card-link {
  display: block;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  text-decoration: none;
  color: var(--ink);
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.card-link:hover {
  border-color: var(--teal);
  transform: translateY(-2px);
}
.card-link strong {
  display: block;
  color: var(--navy);
  font-size: 1rem;
  margin-bottom: 6px;
}
.card-link span {
  display: block;
  font-size: 0.86rem;
  color: var(--muted);
}
footer {
  max-width: 860px;
  margin: 0 auto;
  padding: 0 20px 36px;
  font-size: 0.82rem;
  color: var(--muted);
  text-align: center;
}
footer a { color: var(--teal); text-decoration: none; }
@media (max-width: 600px) {
  .hero, article.content, .cta-box, .related { padding: 20px 16px; }
  .cta-btn { width: 100%; text-align: center; }
}
""".strip()


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def filename_for_slug(slug: str) -> str:
    return f"regularizacao-{slug}.html"


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"published": {}, "last_run": None, "last_batch_urls": []}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def render_niche_page(nicho: dict, pub_date: str, mod_date: str, all_published_nichos: list) -> str:
    fname = filename_for_slug(nicho["slug"])
    canonical = f"{BASE_URL}/{fname}"

    alvara_items = "\n".join(
        f"        <li>{esc(item)}</li>" for item in nicho["checklist_alvara"]
    )
    especifico_items = "\n".join(
        f"        <li>{esc(item)}</li>" for item in nicho["checklist_especifico"]
    )
    erro_items = "\n".join(
        f"        <li>{esc(item)}</li>" for item in nicho["erros_comuns"]
    )

    faq_entities = []
    faq_html_parts = []
    for q, a in nicho["faqs"]:
        faq_entities.append({
            "@type": "Question",
            "name": q,
            "acceptedAnswer": {"@type": "Answer", "text": a},
        })
        faq_html_parts.append(
            f'      <div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>'
        )

    # Pick up to 3 already-published peer niche pages (same category first, zero broken links)
    same_cat = [
        p for p in all_published_nichos
        if p["slug"] != nicho["slug"] and p["categoria"] == nicho["categoria"]
    ]
    other_cat = [
        p for p in all_published_nichos
        if p["slug"] != nicho["slug"] and p["categoria"] != nicho["categoria"]
    ]
    peers = (same_cat + other_cat)[:3]

    related_links = [
        (filename_for_slug(p["slug"]), f"Regularização de {p['ramo']}: documentos e checklist")
        for p in peers
    ]
    related_links.extend([
        (HUB_FILENAME, "Ver todos os checklists por ramo de atividade"),
        ("documentos-alvara-funcionamento.html", "Documentos gerais para Alvará de Funcionamento"),
        ("checklist-antes-de-alugar-ponto-comercial.html", "Checklist antes de alugar ponto comercial"),
        ("./", "Página oficial do Guia & Checklist Prático de Regularização (R$ 47)"),
    ])
    related_html = "\n".join(
        f'        <li><a href="{esc(href)}">{esc(label)} &rarr;</a></li>'
        for href, label in related_links
    )

    schema_obj = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": nicho["h1"],
                "description": nicho["meta_description"],
                "datePublished": pub_date,
                "dateModified": mod_date,
                "author": {
                    "@type": "Organization",
                    "name": "Leite Soares Consultoria, Solução e Legalização",
                },
                "mainEntityOfPage": canonical,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Guia de Regularização", "item": f"{BASE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": "Guias por Ramo", "item": f"{BASE_URL}/{HUB_FILENAME}"},
                    {"@type": "ListItem", "position": 3, "name": nicho["ramo"], "item": canonical},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": faq_entities,
            },
        ],
    }
    schema_json = json.dumps(schema_obj, ensure_ascii=False, indent=2)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(nicho["title"])}</title>
  <meta name="description" content="{esc(nicho["meta_description"])}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="pt_BR">
  <meta property="og:title" content="{esc(nicho["title"])}">
  <meta property="og:description" content="{esc(nicho["meta_description"])}">
  <meta property="og:url" content="{esc(canonical)}">
  <style>
{SHARED_CSS}
  </style>
  <script type="application/ld+json">
{schema_json}
  </script>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="./">
        Leite Soares Consultoria
        <span>Solução e Legalização</span>
      </a>
      <a class="top-cta" href="{VETRA_CTA}">Conhecer o Guia Prático (R$ 47)</a>
    </div>
  </header>

  <main>
    <nav class="breadcrumb" aria-label="Navegação estrutural">
      <a href="./">Guia de Regularização</a> &rsaquo; <a href="{HUB_FILENAME}">Guias por Ramo</a> &rsaquo; {esc(nicho["ramo"])}
    </nav>

    <section class="hero">
      <span class="tag">{esc(nicho["categoria"])} &middot; {esc(nicho["ramo"])}</span>
      <h1>{esc(nicho["h1"])}</h1>
      <p class="lead">{esc(nicho["lead"])}</p>
    </section>

    <article class="content">
      <h2>Enquadramento de risco para {esc(nicho["ramo"])}</h2>
      <p>{esc(nicho["risco_nota"])}</p>

      <h2>1. Documentos iniciais, viabilidade e alvará</h2>
      <ul class="checklist">
{alvara_items}
      </ul>

      <h2>2. {esc(nicho["checklist_especifico_titulo"])}</h2>
      <ul class="checklist">
{especifico_items}
      </ul>

      <h2>3. Erros comuns que atrasam a regularização</h2>
      <ul class="errors-list">
{erro_items}
      </ul>

      <div class="notice">
        <strong>Atenção prática:</strong> as exigências, dispensas de baixo risco e taxas variam conforme o CNAE, a metragem e a legislação do seu município e estado. Atos societários, abertura de CNPJ, alteração contratual e DBE são atribuições exclusivas de contador.
      </div>

      <section class="cta-box" aria-label="Oferta do Guia Prático">
        <h2>Quer organizar toda a documentação de {esc(nicho["ramo"])} em um só lugar?</h2>
        <p>O <strong>Guia &amp; Checklist Prático de Regularização para Pequenos Negócios</strong> reúne, em PDF direto ao ponto, a visão organizada das principais etapas e checklists imprimíveis para conferir sua pasta antes de protocolar.</p>
        <ul>
          <li>Linguagem clara e objetiva, sem juridiquês.</li>
          <li>Checklists práticos para conferência prévia (viabilidade, alvará, vigilância sanitária, bombeiros e ambiental).</li>
          <li>Pagamento único de <strong>R$ 47,00</strong> com acesso imediato após confirmação e garantia de 7 dias pela Kiwify.</li>
        </ul>
        <a class="cta-btn" href="{VETRA_CTA}">Ver detalhes do Guia &amp; Checklists (R$ 47)</a>
        <span class="cta-meta">Material digital orientativo em PDF. Não substitui atos exclusivos de contador nem consultoria individual.</span>
      </section>

      <h2>Perguntas frequentes sobre {esc(nicho["ramo"])}</h2>
{chr(10).join(faq_html_parts)}
    </article>

    <aside class="related" aria-label="Conteúdos relacionados">
      <h2>Outros checklists práticos</h2>
      <ul>
{related_html}
      </ul>
    </aside>
  </main>

  <footer>
    <p><strong>Leite Soares Consultoria, Solução e Legalização</strong> &middot; Conteúdo informativo e orientativo.</p>
    <p>Atualizado em {mod_date}. <a href="{HUB_FILENAME}">Ver todos os ramos</a> &middot; <a href="./">Página principal do Guia</a>.</p>
  </footer>
</body>
</html>
"""


def render_hub_page(published_nichos: list, mod_date: str) -> str:
    canonical = f"{BASE_URL}/{HUB_FILENAME}"
    by_cat = {}
    for n in published_nichos:
        by_cat.setdefault(n["categoria"], []).append(n)

    sections_html = []
    for cat, items in by_cat.items():
        cards = []
        for item in items:
            href = filename_for_slug(item["slug"])
            cards.append(
                f'        <a class="card-link" href="{esc(href)}">'
                f'<strong>{esc(item["ramo"])}</strong>'
                f'<span>{esc(item["meta_description"])}</span></a>'
            )
        sections_html.append(
            f'      <h2>{esc(cat)}</h2>\n      <div class="grid">\n'
            + "\n".join(cards)
            + "\n      </div>"
        )

    schema_obj = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Regularização de Empresas por Ramo de Atividade: Checklists Práticos",
        "description": "Índice completo de checklists orientativos de regularização, alvará, vigilância sanitária, bombeiros e licenciamento por tipo de pequeno negócio.",
        "url": canonical,
        "dateModified": mod_date,
    }
    schema_json = json.dumps(schema_obj, ensure_ascii=False, indent=2)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Regularização por Ramo de Atividade: Checklists Práticos | Leite Soares Consultoria</title>
  <meta name="description" content="Encontre o checklist prático de regularização para o seu tipo de negócio: alvará, viabilidade, Vigilância Sanitária, Bombeiros e licenciamento ambiental.">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="pt_BR">
  <meta property="og:title" content="Regularização por Ramo de Atividade: Checklists Práticos">
  <meta property="og:description" content="Checklists orientativos de regularização por tipo de pequeno negócio.">
  <meta property="og:url" content="{esc(canonical)}">
  <style>
{SHARED_CSS}
  </style>
  <script type="application/ld+json">
{schema_json}
  </script>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="./">
        Leite Soares Consultoria
        <span>Solução e Legalização</span>
      </a>
      <a class="top-cta" href="{VETRA_CTA}">Conhecer o Guia Prático (R$ 47)</a>
    </div>
  </header>

  <main>
    <nav class="breadcrumb" aria-label="Navegação estrutural">
      <a href="./">Guia de Regularização</a> &rsaquo; Guias por Ramo
    </nav>

    <section class="hero">
      <span class="tag">Índice de Regularização</span>
      <h1>Regularização por ramo de atividade: escolha o seu tipo de negócio</h1>
      <p class="lead">Consulte os checklists orientativos de viabilidade, alvará, Vigilância Sanitária, Corpo de Bombeiros e meio ambiente organizados por segmento.</p>
    </section>

    <article class="content">
      <h2>Checklists gerais obrigatórios</h2>
      <div class="grid">
        <a class="card-link" href="documentos-alvara-funcionamento.html">
          <strong>Documentos para Alvará</strong>
          <span>Lista organizada da empresa, do imóvel e licenças vinculadas.</span>
        </a>
        <a class="card-link" href="checklist-antes-de-alugar-ponto-comercial.html">
          <strong>Antes de Alugar Ponto Comercial</strong>
          <span>O que conferir em viabilidade, IPTU e Habite-se antes de assinar.</span>
        </a>
        <a class="card-link" href="checklist-vistoria-vigilancia-sanitaria.html">
          <strong>Pré-Vistoria Vigilância Sanitária</strong>
          <span>Pasta documental, estrutura física e controle básico antes da inspeção.</span>
        </a>
      </div>

{chr(10).join(sections_html)}

      <section class="cta-box" aria-label="Oferta do Guia Prático">
        <h2>Prefere o material completo e imprimível em um único PDF?</h2>
        <p>O <strong>Guia &amp; Checklist Prático de Regularização para Pequenos Negócios</strong> reúne a visão organizada das etapas e checklists prontos para uso por pagamento único de <strong>R$ 47,00</strong>.</p>
        <a class="cta-btn" href="{VETRA_CTA}">Acessar o Guia &amp; Checklists (R$ 47)</a>
        <span class="cta-meta">Material digital orientativo em PDF com garantia de 7 dias pela Kiwify.</span>
      </section>
    </article>
  </main>

  <footer>
    <p><strong>Leite Soares Consultoria, Solução e Legalização</strong> &middot; Conteúdo informativo e orientativo.</p>
    <p>Atualizado em {mod_date}. <a href="./">Voltar para a página principal do Guia</a>.</p>
  </footer>
</body>
</html>
"""


def write_sitemaps_and_robots(published_map: dict, today: str) -> list:
    entries = []
    # Core pages (only include existing files, always include root)
    for rel, prio, _ in CORE_PAGES:
        if rel == "" or Path(rel).exists():
            url = f"{BASE_URL}/{rel}" if rel else f"{BASE_URL}/"
            entries.append((url, today, prio))

    # Hub page
    entries.append((f"{BASE_URL}/{HUB_FILENAME}", today, "0.9"))

    # Published niche pages
    for slug, pub_date in sorted(published_map.items()):
        url = f"{BASE_URL}/{filename_for_slug(slug)}"
        entries.append((url, pub_date, "0.8"))

    # sitemap.xml
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url, lastmod, prio in entries:
        xml_lines.extend([
            "  <url>",
            f"    <loc>{url}</loc>",
            f"    <lastmod>{lastmod}</lastmod>",
            "    <changefreq>monthly</changefreq>",
            f"    <priority>{prio}</priority>",
            "  </url>",
        ])
    xml_lines.append("</urlset>")
    Path("sitemap.xml").write_text("\n".join(xml_lines) + "\n", encoding="utf-8")

    # sitemap.txt (fallback ultra-confiável para Google Search Console)
    txt_lines = [url for url, _, _ in entries]
    Path("sitemap.txt").write_text("\n".join(txt_lines) + "\n", encoding="utf-8")

    # robots.txt
    robots = (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {BASE_URL}/sitemap.xml\n"
        f"Sitemap: {BASE_URL}/sitemap.txt\n"
    )
    Path("robots.txt").write_text(robots, encoding="utf-8")

    # IndexNow key verification file
    Path(f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY + "\n", encoding="utf-8")
    return txt_lines


def build_site_artifact(out_dir: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    exclude_names = {
        ".git",
        ".github",
        "_site",
        "__pycache__",
        "robo_seo.py",
        "nichos.json",
        "seo_state.json",
        "README.md",
        "LICENSE",
    }
    exclude_exts = {".py", ".json", ".yml", ".yaml", ".md"}

    for item in Path(".").iterdir():
        if item.name in exclude_names or item.name.startswith("."):
            continue
        if item.is_file():
            if item.suffix.lower() in exclude_exts:
                continue
            shutil.copy2(item, out_dir / item.name)
        elif item.is_dir():
            shutil.copytree(item, out_dir / item.name)

    # Disable Jekyll processing on GitHub Pages artifact for speed & reliability
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")


def notify_indexnow(urls: list) -> None:
    if not urls:
        print("IndexNow: nenhuma URL nova para notificar.")
        return
    payload = {
        "host": HOST,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{BASE_URL}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            print(f"IndexNow OK: HTTP {resp.status} ({len(urls)} URLs enviadas)")
    except urllib.error.HTTPError as e:
        print(f"IndexNow HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:200]}")
    except Exception as e:
        print(f"IndexNow aviso (não bloqueante): {e}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor Automático de SEO por Nicho")
    parser.add_argument("--batch", type=int, default=5, help="Novas páginas por execução")
    parser.add_argument("--build-site", default="_site", help="Pasta de saída para GitHub Pages")
    parser.add_argument("--notify-indexnow", action="store_true", help="Envia último lote ao IndexNow")
    args = parser.parse_args()

    state = load_state()

    if args.notify_indexnow:
        notify_indexnow(state.get("last_batch_urls", []))
        return 0

    if not NICHOS_FILE.exists():
        print("Erro: nichos.json não encontrado.", file=sys.stderr)
        return 1

    nichos = json.loads(NICHOS_FILE.read_text(encoding="utf-8"))
    today = datetime.date.today().isoformat()
    published_map = state.get("published", {})

    pending = [n for n in nichos if n["slug"] not in published_map]
    to_publish = pending[: max(0, args.batch)]

    new_urls = []
    for n in to_publish:
        published_map[n["slug"]] = today
        new_urls.append(f"{BASE_URL}/{filename_for_slug(n['slug'])}")

    # Always re-render all published niche pages so internal cross-links stay fresh & complete
    published_nichos = [n for n in nichos if n["slug"] in published_map]
    for n in published_nichos:
        pub_date = published_map[n["slug"]]
        html_out = render_niche_page(n, pub_date, today, published_nichos)
        Path(filename_for_slug(n["slug"])).write_text(html_out, encoding="utf-8")

    # Render hub page
    if published_nichos:
        hub_html = render_hub_page(published_nichos, today)
        Path(HUB_FILENAME).write_text(hub_html, encoding="utf-8")
        if new_urls:
            new_urls.append(f"{BASE_URL}/{HUB_FILENAME}")

    all_urls = write_sitemaps_and_robots(published_map, today)

    state["published"] = published_map
    state["last_run"] = today
    state["last_batch_urls"] = new_urls
    save_state(state)

    build_site_artifact(Path(args.build_site))

    # Write GitHub Actions outputs when running in CI
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"new_count={len(to_publish)}\n")
            f.write(f"total_published={len(published_nichos)}\n")
            f.write(f"has_new_urls={'true' if new_urls else 'false'}\n")

    print(
        f"Robô SEO concluído: +{len(to_publish)} novas páginas | "
        f"Total nichos publicados: {len(published_nichos)}/{len(nichos)} | "
        f"URLs no sitemap: {len(all_urls)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
