#!/usr/bin/env python3
"""
Generate static index.html from chunks.json.
"""

import csv
import json
import os
import re
from jinja2 import Environment, FileSystemLoader


def load_chunks(chunks_path: str) -> list:
    """Load chunks from JSON file."""
    with open(chunks_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_all_places(places_path: str) -> list:
    """Load all places with coordinates from CSV."""
    places = []
    with open(places_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            places.append({
                'name': row['name'],
                'latitude': float(row['latitude']),
                'longitude': float(row['longitude']),
            })
    return places


# Les titres de chapitre sont en capitales dans la source. Le passage en bas de
# casse ne peut pas être automatique (« LA MARNE » donnerait « La marne »), d'où
# cette table. Toute entrée manquante est signalée à la génération.
CHAPTER_TITLES = {
    "DE SON ORIGINE A 1914": "De son origine à 1914",
    "LE DÉPART": "Le départ",
    "CHARLEROI": "Charleroi",
    "LA RETRAITE": "La retraite",
    "LA MARNE": "La Marne",
    "AISNE (guerre de positions)": "Aisne (guerre de positions)",
    "ARTOIS": "Artois",
    "SECTEURS DE LA SOMME": "Secteurs de la Somme",
    "SOISSONAIS": "Soissonais",
    "VERDUN": "Verdun",
    "CHEMIN DES DAMES": "Chemin des Dames",
    "SAINT-QUENTIN": "Saint-Quentin",
    "TAHURE": "Tahure",
    "L'ARONDE ET LE MATZ": "L'Aronde et le Matz",
    "VESLE ET AISNE": "Vesle et Aisne",
    "SISSONNE": "Sissonne",
    "ARMISTICE - OCCUPATION - RETOUR": "Armistice - occupation - retour",
}


def format_chapter_title(title: str) -> str:
    """Return the cased form of a chapter title, warning about unknown ones."""
    title = (title or "").strip()
    if title in CHAPTER_TITLES:
        return CHAPTER_TITLES[title]
    if title and title == title.upper():
        print(f"  ! Titre de chapitre absent de CHAPTER_TITLES : {title!r}")
        return title.capitalize()
    return title


MONTHS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def parse_month(value: str):
    """Parse a 'MM/YYYY' marker, or return None."""
    match = re.fullmatch(r'\s*(\d{1,2})/(\d{4})\s*', value or '')
    if not match:
        return None
    month, year = int(match.group(1)), int(match.group(2))
    if not 1 <= month <= 12:
        return None
    return month, year


def format_period(start: str, end: str) -> str:
    """Render a MM/YYYY range in French: 'août 1914', 'août – septembre 1914'."""
    first, last = parse_month(start), parse_month(end)
    if not first:
        return start or ""
    if not last or first == last:
        return f"{MONTHS[first[0] - 1]} {first[1]}"
    if first[1] == last[1]:
        return f"{MONTHS[first[0] - 1]} – {MONTHS[last[0] - 1]} {first[1]}"
    return f"{MONTHS[first[0] - 1]} {first[1]} – {MONTHS[last[0] - 1]} {last[1]}"


def prepare_chunks_for_template(chunks: list) -> list:
    """
    Prepare chunks for the template.
    Converts the intermediate format to the template format.
    """
    template_chunks = []

    for chunk in chunks:
        # Build places list with geocoded info
        places = []
        for place in chunk.get('places', []):
            places.append({
                'text': place['name'],
                'display_name': place['name'],
                'geocoded': {
                    'latitude': place['latitude'],
                    'longitude': place['longitude'],
                }
            })

        # Format date for header
        date_display = format_period(chunk.get('date_start'), chunk.get('date_end'))

        template_chunks.append({
            'chapter_number': chunk['chapter'],
            'chapter_title': format_chapter_title(chunk['chapter_title']),
            'text': chunk['text'],
            'date': date_display,
            'dates': chunk.get('dates', []),
            'places': places,
        })

    return template_chunks


def generate_index(chunks: list, all_places: list, template_dir: str, output_path: str):
    """Generate the main index.html page."""
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template('index.html')

    template_chunks = prepare_chunks_for_template(chunks)
    chunks_json = json.dumps(template_chunks, ensure_ascii=False)
    all_places_json = json.dumps(all_places, ensure_ascii=False)

    html = template.render(chunks_json=chunks_json, all_places_json=all_places_json)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"Generated: {output_path} ({len(template_chunks)} chunks, {len(all_places)} places)")


def main():
    # Input/output paths
    chunks_manual = "manual_modifications/chunks.json"
    chunks_default = "output/chunks.json"
    places_path = "output/places_final.csv"
    template_dir = "templates"
    output_path = "output/webapp/index.html"

    # Find chunks file
    if os.path.exists(chunks_manual):
        chunks_path = chunks_manual
        print(f"Using: {chunks_manual}")
    elif os.path.exists(chunks_default):
        chunks_path = chunks_default
        print(f"Using: {chunks_default}")
    else:
        print("Error: No chunks.json found")
        return

    # Load places
    if not os.path.exists(places_path):
        print(f"Error: {places_path} not found")
        return

    chunks = load_chunks(chunks_path)
    print(f"Loaded {len(chunks)} chunks")

    all_places = load_all_places(places_path)
    print(f"Loaded {len(all_places)} places")

    generate_index(chunks, all_places, template_dir, output_path)
    print("\nDone!")


if __name__ == "__main__":
    main()
