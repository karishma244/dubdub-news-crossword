"""Optional packaging dependency: reportlab. Core engine is stdlib-only."""
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'.tools').exists(): sys.path.insert(0,str(ROOT/'.tools'))

def render(source,target):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether
    navy=colors.HexColor('#172b45'); teal=colors.HexColor('#007f78'); muted=colors.HexColor('#526173')
    document=SimpleDocTemplate(str(target),pagesize=A4,rightMargin=37,leftMargin=37,topMargin=30,bottomMargin=30,
                               title='News Crossword Engine - Karishma Jethwani',author='Karishma Jethwani')
    title=ParagraphStyle('Title',fontName='Helvetica-Bold',fontSize=19,leading=23,textColor=navy,spaceAfter=5)
    body=ParagraphStyle('Body',fontName='Helvetica',fontSize=9.1,leading=12.0,textColor=navy,spaceAfter=7)
    small=ParagraphStyle('Small',parent=body,fontSize=8,leading=10,textColor=muted,spaceAfter=6)
    elements=[Paragraph('NEWS CROSSWORD ENGINE',title),Paragraph('Karishma Jethwani  |  dubdub AI Engineer Intern  |  Technical note',small),Spacer(1,5)]
    line=Table([['']],colWidths=[A4[0]-74],rowHeights=[3]); line.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),teal)])); elements += [line,Spacer(1,10)]
    text=Path(source).read_text(encoding='utf-8')
    blocks=re.split(r'\n\s*\n',text)
    for block in blocks:
        if block.startswith('#'): continue
        if block.startswith('|'):
            rows=[[x.strip() for x in line.strip('|').split('|')] for line in block.splitlines() if not re.match(r'^\|[- |]+\|$',line)]
            table=Table([[Paragraph(escape(c),small) for c in row] for row in rows],colWidths=[135,190,190])
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8f3f1')),
                                      ('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),0.5,teal),
                                      ('BOTTOMPADDING',(0,0),(-1,-1),3),('TOPPADDING',(0,0),(-1,-1),3)]))
            elements += [table,Spacer(1,7)]; continue
        clean=escape(block.replace('\n',' ')).replace('→','-&gt;').replace('×','x').replace('—','-').replace('–','-')
        clean=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',clean)
        elements.append(Paragraph(clean,body))
    document.build(elements)

if __name__=='__main__': render(sys.argv[1],sys.argv[2])
