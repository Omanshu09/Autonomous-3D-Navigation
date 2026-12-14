from pathlib import Path
from zipfile import ZipFile
from docx import Document

p=Path(__file__).resolve().parents[1]/'VAVETEK_Technical_Implementation_Report.docx'
with ZipFile(p) as archive:
    assert archive.testzip() is None
doc=Document(p)
breaks=sum('w:type="page"' in paragraph._p.xml for paragraph in doc.paragraphs)
assert len(doc.tables)>=8
assert breaks>=15
text='\n'.join(paragraph.text for paragraph in doc.paragraphs)
assert '13 tests passed' in text and 'WALL_SEPARATES_START_GOAL' in text
print(f'DOCX structure valid: {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables, {breaks} explicit page breaks, {p.stat().st_size} bytes.')
