import csv
import logging
import openpyxl
from typing import Generator, Dict, Any, Optional
from apps.public_intelligence.models import PublicEntity

logger = logging.getLogger(__name__)

class DPIITImporter:
    """
    Ingests and normalizes DPIIT-recognized startup records from CSV or Excel (.xlsx).
    Handles format magic-byte detection, schema normalization, and bulk creation.
    """

    def __init__(self, file_path: str = "DPIIT info .csv"):
        self.file_path = file_path

    def _is_zip_archive(self) -> bool:
        with open(self.file_path, "rb") as f:
            header = f.read(4)
            return header == b"PK\x03\x04"

    def iter_records(self) -> Generator[Dict[str, Any], None, None]:
        if self._is_zip_archive():
            with open(self.file_path, "rb") as f:
                wb = openpyxl.load_workbook(f, read_only=True)
                sheet = wb.active
                row_iter = sheet.iter_rows(values_only=True)
                headers = [str(h).strip().lower() if h else "" for h in next(row_iter)]
                
                header_map = {}
                for idx, h in enumerate(headers):
                    if 'entity' in h or 'company' in h or 'startup' in h:
                        header_map['entity_name'] = idx
                    elif 'state' in h:
                        header_map['state'] = idx
                    elif 'city' in h:
                        header_map['city'] = idx
                    elif 'industry' in h:
                        header_map['industry'] = idx
                    elif 'sector' in h:
                        header_map['sector'] = idx
                    elif 'stage' in h:
                        header_map['stage'] = idx
                    elif 'status' in h:
                        header_map['status'] = idx

                for row in row_iter:
                    if not row or not any(row):
                        continue
                    status_val = str(row[header_map.get('status', -1)] or '').strip().upper()
                    if status_val and status_val != 'APPROVE':
                        continue

                    name = str(row[header_map.get('entity_name', -1)] or '').strip()
                    if not name:
                        continue

                    state = str(row[header_map.get('state', -1)] or '').strip()
                    city = str(row[header_map.get('city', -1)] or '').strip()
                    industry = str(row[header_map.get('industry', -1)] or '').strip()
                    sector = str(row[header_map.get('sector', -1)] or '').strip()
                    stage = str(row[header_map.get('stage', -1)] or '').strip()

                    yield {
                        'entity_name': name,
                        'state': state,
                        'city': city,
                        'industry': industry,
                        'sector': sector,
                        'stage': stage,
                    }
                wb.close()
        else:
            with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    status_val = str(row.get('status', '')).strip().upper()
                    if status_val and status_val != 'APPROVE':
                        continue
                    name = str(row.get('entity-name') or row.get('entity_name') or '').strip()
                    if not name:
                        continue
                    yield {
                        'entity_name': name,
                        'state': str(row.get('state', '')).strip(),
                        'city': str(row.get('city', '')).strip(),
                        'industry': str(row.get('industry', '')).strip(),
                        'sector': str(row.get('sector', '')).strip(),
                        'stage': str(row.get('current-stage') or row.get('stage', '')).strip(),
                    }

    def import_records(self, limit: Optional[int] = None, batch_size: int = 500) -> int:
        batch = []
        total_created = 0
        seen_keys = set()

        # Pre-seed seen keys from existing database to prevent duplicate entries
        existing_keys = PublicEntity.objects.filter(country='India').values_list('entity_name', 'state', 'city')
        for e, s, c in existing_keys:
            seen_keys.add((e.lower(), (s or '').lower(), (c or '').lower()))

        for rec in self.iter_records():
            key = (rec['entity_name'].lower(), rec['state'].lower(), rec['city'].lower())
            if key in seen_keys:
                continue
            seen_keys.add(key)

            industry = rec['industry'] or "Technology"
            sector = rec['sector'] or ""
            domain = industry if not sector else f"{industry} - {sector}"
            description = (
                f"{rec['entity_name']} is a recognized startup headquartered in {rec['city']}, {rec['state']}. "
                f"Developing innovations within the {industry} domain ({sector}), actively at {rec['stage'] or 'growth'} stage."
            )

            entity = PublicEntity(
                entity_name=rec['entity_name'],
                entity_type='STARTUP',
                domain=domain[:150],
                industry=industry[:150],
                sector=sector[:150],
                stage=rec['stage'][:100],
                city=rec['city'][:100],
                state=rec['state'][:100],
                country='India',
                description=description,
                source_name='DPIIT India Startup Database',
                source_url='https://www.startupindia.gov.in',
                source_date='2026-27'
            )
            batch.append(entity)

            if len(batch) >= batch_size:
                PublicEntity.objects.bulk_create(batch, ignore_conflicts=True)
                total_created += len(batch)
                batch = []
                logger.info("Imported %d DPIIT records so far...", total_created)

            if limit and total_created + len(batch) >= limit:
                break

        if batch:
            PublicEntity.objects.bulk_create(batch, ignore_conflicts=True)
            total_created += len(batch)

        return total_created
