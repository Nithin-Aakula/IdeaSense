import logging
from typing import List, Dict, Any
from apps.public_intelligence.models import PublicEntity

logger = logging.getLogger(__name__)

GLOBAL_INNOVATIONS_SEED: List[Dict[str, Any]] = [
    {
        "entity_name": "Commonwealth Fusion Systems",
        "entity_type": "STARTUP",
        "domain": "Clean Energy & DeepTech",
        "industry": "Energy",
        "sector": "Commercial Fusion Power",
        "stage": "VALIDATION",
        "city": "Cambridge",
        "state": "Massachusetts",
        "country": "United States",
        "description": "Developing commercial net-energy magnetic confinement fusion reactors utilizing high-temperature superconducting (HTS) magnets to deliver clean, limitless zero-carbon electricity.",
        "source_name": "Global ClimateTech Registry",
        "source_url": "https://cfs.energy",
        "source_date": "2026"
    },
    {
        "entity_name": "Mistral AI",
        "entity_type": "STARTUP",
        "domain": "Artificial Intelligence & LLMs",
        "industry": "IT & AI Infrastructure",
        "sector": "Generative Foundation Models",
        "stage": "SCALING",
        "city": "Paris",
        "state": "Île-de-France",
        "country": "France",
        "description": "Building open-weight, high-efficiency frontier language models and enterprise generative AI solutions for transparent and portable AI deployment.",
        "source_name": "European Tech Index",
        "source_url": "https://mistral.ai",
        "source_date": "2026"
    },
    {
        "entity_name": "Climeworks",
        "entity_type": "STARTUP",
        "domain": "Carbon Removal & ClimateTech",
        "industry": "Environmental Engineering",
        "sector": "Direct Air Capture (DAC)",
        "stage": "EARLY_TRACTION",
        "city": "Zurich",
        "state": "Zurich",
        "country": "Switzerland",
        "description": "Pioneering industrial direct air capture technology that captures CO2 directly from ambient air and permanently mineralizes it underground in basaltic rock formations.",
        "source_name": "Global Carbon Registry",
        "source_url": "https://climeworks.com",
        "source_date": "2026"
    },
    {
        "entity_name": "Figure AI",
        "entity_type": "STARTUP",
        "domain": "Humanoid Robotics & Embodied AI",
        "industry": "Robotics & Hardware",
        "sector": "General-Purpose Humanoid Robotics",
        "stage": "VALIDATION",
        "city": "Sunnyvale",
        "state": "California",
        "country": "United States",
        "description": "Developing autonomous general-purpose humanoid robots designed for warehouse operations, logistics, and manufacturing automation utilizing vision-language-action (VLA) neural networks.",
        "source_name": "Robotics Global Index",
        "source_url": "https://figure.ai",
        "source_date": "2026"
    },
    {
        "entity_name": "Isomorphic Labs",
        "entity_type": "RESEARCH_LAB",
        "domain": "Biotechnology & AI Drug Discovery",
        "industry": "Healthcare & Life Sciences",
        "sector": "Computational Molecular Design",
        "stage": "EARLY_TRACTION",
        "city": "London",
        "state": "Greater London",
        "country": "United Kingdom",
        "description": "Applying deep-learning bio-molecular modeling (evolution of AlphaFold) to revolutionize structural biology and de novo small molecule drug discovery.",
        "source_name": "BioPharma Innovation Hub",
        "source_url": "https://isomorphiclabs.com",
        "source_date": "2026"
    },
    {
        "entity_name": "Astroscale",
        "entity_type": "STARTUP",
        "domain": "Aerospace & Space Sustainability",
        "industry": "SpaceTech",
        "sector": "Active Orbital Debris Removal",
        "stage": "VALIDATION",
        "city": "Tokyo",
        "state": "Kanto",
        "country": "Japan",
        "description": "Providing on-orbit servicing, satellite life extension, and autonomous active orbital debris removal to safeguard Earth orbital lanes for sustainable space infrastructure.",
        "source_name": "Space Foundation Global Directory",
        "source_url": "https://astroscale.com",
        "source_date": "2026"
    },
    {
        "entity_name": "Hugging Face",
        "entity_type": "OPEN_SOURCE",
        "domain": "Open-Source AI & Collaborative ML",
        "industry": "Developer Tools",
        "sector": "Model Repositories & Machine Learning Hub",
        "stage": "SCALING",
        "city": "New York",
        "state": "New York",
        "country": "United States",
        "description": "The open-source AI platform enabling researchers, data scientists, and developers worldwide to share models, datasets, spaces, and reproducible evaluation benchmarks.",
        "source_name": "Open-Source Innovation Index",
        "source_url": "https://huggingface.co",
        "source_date": "2026"
    },
    {
        "entity_name": "Aleph Alpha",
        "entity_type": "STARTUP",
        "domain": "Sovereign AI & Explainability",
        "industry": "Artificial Intelligence",
        "sector": "Explainable Multimodal Models",
        "stage": "VALIDATION",
        "city": "Heidelberg",
        "state": "Baden-Württemberg",
        "country": "Germany",
        "description": "Building European sovereign multimodal foundation models with patent-pending explainability and source attribution layers for regulated industries.",
        "source_name": "European AI Alliance",
        "source_url": "https://aleph-alpha.com",
        "source_date": "2026"
    },
    {
        "entity_name": "Form Energy",
        "entity_type": "STARTUP",
        "domain": "Long-Duration Grid Energy Storage",
        "industry": "CleanTech",
        "sector": "Iron-Air Battery Systems",
        "stage": "VALIDATION",
        "city": "Somerville",
        "state": "Massachusetts",
        "country": "United States",
        "description": "Developing low-cost multi-day (100-hour) iron-air energy storage battery systems to enable reliable 100% renewable electric grids through severe weather.",
        "source_name": "Global Clean Energy Consortium",
        "source_url": "https://formenergy.com",
        "source_date": "2026"
    },
    {
        "entity_name": "BioNTech RNA Platform",
        "entity_type": "RESEARCH_LAB",
        "domain": "mRNA Therapeutics & Oncology",
        "industry": "Biopharmaceuticals",
        "sector": "Personalized Cancer Vaccines",
        "stage": "VALIDATION",
        "city": "Mainz",
        "state": "Rhineland-Palatinate",
        "country": "Germany",
        "description": "Pioneering tailored neoantigen mRNA immunotherapies engineered to stimulate individualized patient immune responses against solid tumors.",
        "source_name": "Global Biotech Tracker",
        "source_url": "https://biontech.com",
        "source_date": "2026"
    }
]

class GlobalInnovationsImporter:
    """Ingests global innovation records across North America, Europe, Asia, and open-source ecosystems."""

    def import_records(self) -> int:
        count = 0
        for item in GLOBAL_INNOVATIONS_SEED:
            obj, created = PublicEntity.objects.update_or_create(
                entity_name=item["entity_name"],
                country=item["country"],
                defaults=item
            )
            if created:
                count += 1
        return count
