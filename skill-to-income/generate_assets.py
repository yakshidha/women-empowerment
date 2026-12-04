import os

IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "images")
os.makedirs(IMAGES_DIR, exist_ok=True)


def write_svg(filename, svg_content):
    with open(os.path.join(IMAGES_DIR, filename), "w", encoding="utf-8") as f:
        f.write(svg_content.strip())


def make_avatar(filename, initials, bg1, bg2, accent):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 160">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
  </defs>
  <rect width="160" height="160" rx="80" fill="url(#g)"/>
  <circle cx="80" cy="60" r="28" fill="#ffffff" opacity="0.92"/>
  <path d="M32 142c6-28 28-42 48-42s42 14 48 42" fill="#ffffff" opacity="0.92"/>
  <circle cx="80" cy="60" r="24" fill="{accent}" opacity="0.16"/>
  <text x="80" y="69" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="22" font-weight="700" fill="{accent}">{initials}</text>
</svg>"""
    write_svg(filename, svg)


def make_product(filename, title, emoji_shape, c1, c2, badge):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 280">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="400" height="280" rx="18" fill="url(#bg)"/>
  <circle cx="340" cy="50" r="70" fill="#ffffff" opacity="0.18"/>
  <circle cx="60" cy="240" r="60" fill="#ffffff" opacity="0.14"/>
  <rect x="115" y="45" width="170" height="140" rx="24" fill="#ffffff" opacity="0.92"/>
  {emoji_shape}
  <rect x="24" y="210" width="352" height="46" rx="12" fill="#ffffff" opacity="0.9"/>
  <text x="200" y="238" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="15" font-weight="700" fill="#3b0764">{title}</text>
  <rect x="20" y="18" width="128" height="26" rx="13" fill="#ffffff" opacity="0.92"/>
  <text x="84" y="35" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="#be185d">{badge}</text>
</svg>"""
    write_svg(filename, svg)


def main():
    make_avatar("avatar_kavitha.svg", "KM", "#f472b6", "#9333ea", "#9d174d")
    make_avatar("avatar_meenakshi.svg", "MS", "#a855f7", "#38bdf8", "#6b21a8")
    make_avatar("avatar_selvi.svg", "SA", "#ec4899", "#6366f1", "#831843")
    make_avatar("avatar_anitha.svg", "AR", "#38bdf8", "#a855f7", "#0369a1")
    make_avatar("avatar_lakshmi.svg", "LN", "#db2777", "#7c3aed", "#86198f")
    make_avatar("avatar_devi.svg", "DS", "#f43f5e", "#a855f7", "#9f1239")
    make_avatar("avatar_customer.svg", "PV", "#60a5fa", "#a855f7", "#1d4ed8")
    make_avatar("avatar_admin.svg", "AD", "#7c3aed", "#ec4899", "#4c1d95")

    make_product(
        "prod_aari.svg",
        "Aari Bridal Embroidery",
        '<path d="M160 80 L240 80 L255 150 L145 150 Z" fill="#ec4899" opacity="0.85"/><circle cx="200" cy="115" r="22" fill="none" stroke="#facc15" stroke-width="5"/><circle cx="200" cy="115" r="9" fill="#a855f7"/>',
        "#fbcfe8",
        "#ddd6fe",
        "HANDCRAFTED",
    )
    make_product(
        "prod_tote.svg",
        "Quilted Cotton Tote",
        '<path d="M175 82 C175 62 225 62 225 82" fill="none" stroke="#7c3aed" stroke-width="6"/><rect x="160" y="82" width="80" height="75" rx="10" fill="#38bdf8" opacity="0.85"/><circle cx="200" cy="120" r="14" fill="#fbcfe8"/>',
        "#e0f2fe",
        "#f5d0fe",
        "ECO COTTON",
    )
    make_product(
        "prod_pickle.svg",
        "Madurai Mango Pickle",
        '<rect x="172" y="75" width="56" height="82" rx="12" fill="#f97316" opacity="0.85"/><rect x="168" y="64" width="64" height="16" rx="5" fill="#7c3aed"/><circle cx="200" cy="116" r="16" fill="#fef08a"/>',
        "#fce7f3",
        "#e0f2fe",
        "HOMEMADE",
    )
    make_product(
        "prod_laddu.svg",
        "Ragi Millet Laddus",
        '<circle cx="180" cy="125" r="22" fill="#92400e"/><circle cx="220" cy="125" r="22" fill="#78350f"/><circle cx="200" cy="95" r="22" fill="#b45309"/>',
        "#f3e8ff",
        "#bae6fd",
        "MILLET HEALTH",
    )
    make_product(
        "prod_basket.svg",
        "Palm-Leaf Basket",
        '<path d="M155 105 L245 105 L230 155 L170 155 Z" fill="#ec4899" opacity="0.85"/><path d="M165 105 C165 65 235 65 235 105" fill="none" stroke="#7c3aed" stroke-width="6"/>',
        "#fce7f3",
        "#e9d5ff",
        "UDANGUDI CRAFT",
    )
    make_product(
        "prod_box.svg",
        "Palm Storage Box Set",
        '<rect x="155" y="105" width="90" height="50" rx="8" fill="#a855f7" opacity="0.85"/><rect x="150" y="92" width="100" height="18" rx="6" fill="#ec4899"/>',
        "#dbeafe",
        "#f3e8ff",
        "ARTISAN SET",
    )
    make_product(
        "prod_soap.svg",
        "Neem & Turmeric Soap",
        '<rect x="158" y="88" width="84" height="52" rx="14" fill="#22c55e" opacity="0.78"/><rect x="172" y="102" width="84" height="52" rx="14" fill="#facc15" opacity="0.78"/>',
        "#e0f2fe",
        "#fce7f3",
        "100% HERBAL",
    )
    make_product(
        "prod_terracotta.svg",
        "Terracotta Jewellery",
        '<path d="M165 92 Q200 148 235 92" fill="none" stroke="#c2410c" stroke-width="7"/><circle cx="200" cy="126" r="14" fill="#ec4899"/><circle cx="172" cy="112" r="7" fill="#38bdf8"/><circle cx="228" cy="112" r="7" fill="#38bdf8"/>',
        "#f5d0fe",
        "#bae6fd",
        "SRIRANGAM ART",
    )
    make_product(
        "prod_diya.svg",
        "Lotus Clay Diyas",
        '<path d="M155 125 Q200 165 245 125 Z" fill="#db2777"/><path d="M200 78 Q216 104 200 122 Q184 104 200 78 Z" fill="#facc15"/>',
        "#fdf2f8",
        "#e0f2fe",
        "FESTIVE PACK",
    )
    make_product(
        "prod_mehndi.svg",
        "Organic Henna Cones",
        '<polygon points="175,152 225,152 200,72" fill="#15803d" opacity="0.88"/><circle cx="200" cy="126" r="10" fill="#fde047"/>',
        "#ede9fe",
        "#fce7f3",
        "ORGANIC HENNA",
    )

    cert_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 280">
  <rect width="420" height="280" rx="16" fill="#ffffff" stroke="#a855f7" stroke-width="6"/>
  <rect x="16" y="16" width="388" height="248" rx="10" fill="#fdf4ff" stroke="#ec4899" stroke-width="2" stroke-dasharray="6 4"/>
  <text x="210" y="64" text-anchor="middle" font-family="Georgia, serif" font-size="22" font-weight="700" fill="#6b21a8">SKILL CERTIFICATE</text>
  <text x="210" y="96" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="13" fill="#475569">Tamil Nadu Women Skill Development Training</text>
  <line x1="85" y1="138" x2="335" y2="138" stroke="#cbd5e1" stroke-width="2"/>
  <text x="210" y="166" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#64748b">Verified Practical Craft &amp; Entrepreneurship Assessment</text>
  <circle cx="340" cy="210" r="28" fill="#ec4899" opacity="0.18"/>
  <circle cx="340" cy="210" r="20" fill="#7c3aed"/>
  <text x="340" y="215" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="#ffffff">SEAL</text>
</svg>"""
    write_svg("cert_sample.svg", cert_svg)
    print("Generated all local SVG assets successfully.")


if __name__ == "__main__":
    main()
