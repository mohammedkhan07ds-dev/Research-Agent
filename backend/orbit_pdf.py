"""Local Windows PDF fallback when upstream WeasyPrint native libraries are absent."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import re


def report_title(markdown):
    match = re.search(r'^#\s+(.+)$', markdown, re.M)
    return re.sub(r'[*_`]', '', match.group(1)).strip()[:200] if match else 'Research Report'


def clean_pdf_metadata(path, markdown):
    """Keep the report's title/dates; omit renderer/product metadata, not content."""
    from pypdf import PdfReader, PdfWriter
    path = Path(path)
    reader = PdfReader(path)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    writer.metadata = None
    metadata = {'/Title': report_title(markdown)}
    for key in ('/CreationDate', '/ModDate', '/Author'):
        value = (reader.metadata or {}).get(key)
        if value and not re.search(r'nexus|gpt researcher|reportlab|weasyprint', str(value), re.I):
            metadata[key] = str(value)
    writer.add_metadata(metadata)
    temporary = path.with_suffix('.clean.tmp')
    try:
        with temporary.open('wb') as stream:
            writer.write(stream)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def write_pdf(markdown: str, target: Path):
    import mistune
    from bs4 import BeautifulSoup, NavigableString
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    font='Helvetica'
    for directory, regular, bold, italic in [(Path('C:/Windows/Fonts'),'arial.ttf','arialbd.ttf','ariali.ttf'),(Path('/usr/share/fonts/truetype/dejavu'),'DejaVuSans.ttf','DejaVuSans-Bold.ttf','DejaVuSans-Oblique.ttf')]:
        if (directory/regular).exists():
            for name,file in [('OrbitBody',regular),('OrbitBold',bold),('OrbitItalic',italic)]:
                if name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(name,str(directory/file)))
            pdfmetrics.registerFontFamily('OrbitBody',normal='OrbitBody',bold='OrbitBold',italic='OrbitItalic',boldItalic='OrbitBold')
            font='OrbitBody'
            break
    styles=getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName=font
        style.textColor=colors.HexColor('#182237')
    styles['BodyText'].fontSize=10
    styles['BodyText'].leading=15
    styles['BodyText'].spaceAfter=8
    styles['BodyText'].splitLongWords=True
    styles.add(ParagraphStyle('Cell',parent=styles['BodyText'],fontSize=8,leading=11,spaceAfter=0))

    def inline(node):
        if isinstance(node,NavigableString):
            return escape(str(node))
        content=''.join(inline(child) for child in node.children)
        if node.name in ('strong','b'):
            return '<b>'+content+'</b>'
        if node.name in ('em','i'):
            return '<i>'+content+'</i>'
        if node.name=='br':
            return '<br/>'
        if node.name=='a':
            href=node.get('href','')
            if urlsplit(href).scheme in ('http','https'):
                return '<link href="'+escape(href,quote=True)+'" color="#254fa3">'+content+'</link>'
        if node.name=='img':
            href=node.get('src','')
            if urlsplit(href).scheme in ('http','https'):
                return '<link href="'+escape(href,quote=True)+'">Source figure: '+escape(node.get('alt') or href)+'</link>'
        if node.name in ('script','style'):
            return ''
        return content

    html=mistune.create_markdown(plugins=['table','strikethrough'])(markdown)
    soup=BeautifulSoup(html,'html.parser')
    story=[]
    def blocks(nodes):
        for node in nodes:
            if isinstance(node,NavigableString):
                if node.strip():story.append(Paragraph(escape(str(node)),styles['BodyText']))
            elif node.name=='table':
                rows=[[Paragraph(inline(cell),styles['Cell']) for cell in row.find_all(['th','td'],recursive=False)] for row in node.find_all('tr')]
                rows=[row for row in rows if row]
                if rows:
                    columns=max(map(len,rows))
                    table=Table(rows,colWidths=[(A4[0]-100)/columns]*columns,repeatRows=1,hAlign='LEFT')
                    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef7')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#b9c5d8')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
                    story.extend([table,Spacer(1,12)])
            elif node.name in ('ul','ol'):
                for index,item in enumerate(node.find_all('li',recursive=False),1):
                    bullet=str(index)+'. ' if node.name=='ol' else '\u2022 '
                    story.append(Paragraph(escape(bullet)+inline(item),styles['BodyText']))
            elif node.name in ('h1','h2','h3','h4','h5','h6'):
                story.append(Paragraph(inline(node),styles['Heading'+str(min(int(node.name[1]),3))]))
            elif node.name=='pre':
                for line in node.get_text().splitlines():
                    story.append(Paragraph(escape(line) or ' ',styles['Code']))
            elif node.name in ('p','blockquote'):
                story.append(Paragraph(inline(node),styles['BodyText']))
            elif node.name not in ('script','style'):
                blocks(node.children)
    blocks(soup.children)
    target.parent.mkdir(parents=True,exist_ok=True)
    def footer(canvas,doc):
        canvas.setFont(font,8);canvas.setFillColor(colors.HexColor('#6b7586'))
        canvas.drawRightString(A4[0]-50,25,str(doc.page))
    doc=SimpleDocTemplate(str(target),pagesize=A4,rightMargin=50,leftMargin=50,topMargin=45,bottomMargin=45,title=report_title(markdown),author='',creator='',subject='')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return str(target)
