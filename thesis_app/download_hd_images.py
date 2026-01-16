import os
import requests

# Cesta: thesis_app/assets
base_dir = os.path.dirname(os.path.abspath(__file__))
assets_dir = os.path.join(base_dir, 'assets')

if not os.path.exists(assets_dir):
    os.makedirs(assets_dir)

# Odkazy na HD obrázky
hd_images = {
    # Použijeme SVG pro loga (nekonečná kvalita) nebo velké PNG
    "logo_msmt.svg": "https://upload.wikimedia.org/wikipedia/commons/e/e4/M%C5%A0MT_logo.svg",
    "logo_cermat.png": "https://prijimacky.cermat.cz/images/logo-cermat.png", 
    "logo_npi.svg": "https://upload.wikimedia.org/wikipedia/commons/e/e3/N%C3%A1rodn%C3%AD_pedagogick%C3%BD_institut_%C4%8Cesk%C3%A9_republiky_logo.svg",
    "hero_image.jpg": "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?q=80&w=2070&auto=format&fit=crop",
    "feature_graph.jpg": "https://img.freepik.com/free-vector/gradient-grainy-gradient-texture_23-2148976749.jpg",
    "feature_ai.jpg": "https://img.freepik.com/free-vector/blur-pink-blue-abstract-gradient-background-vector_53876-174836.jpg"
}

print("⬇️ Stahuji HD obrázky...")
for name, url in hd_images.items():
    path = os.path.join(assets_dir, name)
    try:
        r = requests.get(url)
        with open(path, 'wb') as f:
            f.write(r.content)
        print(f"✅ Staženo: {name}")
    except Exception as e:
        print(f"❌ Chyba {name}: {e}")