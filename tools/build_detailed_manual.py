"""Build the current operator manual; source is kept alongside the project."""
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

import re
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs'
SOURCE=OUT/'HUONG-DAN-HE-THONG.md'
VERSION=re.search(r'APP_VERSION\s*=\s*"([^"]+)"',(ROOT/'app.py').read_text(encoding='utf-8'))[1]
SHORT='.'.join(VERSION.split('.')[:2])
# The Markdown manual is the single source; skip its title block before "# 1.".
_text=SOURCE.read_text(encoding='utf-8')
BODY=_text[_text.index('\n# 1.')+1:]
DATE=(re.search(r'Cập nhật ([0-9/]+)',_text) or [None,''])[1]

def field(p,instruction):
    run=p.add_run()
    for tag,text in [('begin',None),(None,instruction),('separate',None),('end',None)]:
        el=OxmlElement('w:fldChar' if tag else 'w:instrText')
        if tag:el.set(qn('w:fldCharType'),tag)
        else:el.text=text;el.set(qn('xml:space'),'preserve')
        run._r.append(el)

def build():
    doc=Document();sec=doc.sections[0]
    sec.page_width=Inches(8.5);sec.page_height=Inches(11)
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
    sec.header_distance=sec.footer_distance=Inches(.45)
    for st in doc.styles:
        if st.type==1:
            st.font.name='Times New Roman';st.font.size=Pt(12);st.font.color.rgb=RGBColor(0,0,0)
            st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Times New Roman')
            fonts=st.element.get_or_add_rPr().rFonts
            fonts.set(qn('w:cs'),'Times New Roman')
            for attr in list(fonts.attrib):
                if 'Theme' in attr:del fonts.attrib[attr]
            for x in st.element.xpath('.//w:pBdr'):x.getparent().remove(x)
    normal=doc.styles['Normal'];normal.paragraph_format.line_spacing=1.1;normal.paragraph_format.space_after=Pt(6)
    for name,size in [('Title',19),('Heading 1',15),('Heading 2',13)]:
        st=doc.styles[name];st.font.size=Pt(size);st.font.bold=True
        st.paragraph_format.space_before=Pt(12);st.paragraph_format.space_after=Pt(6)
        st.paragraph_format.keep_with_next=True
    header=sec.header.paragraphs[0];header.text='EDU-6R   Hướng dẫn vận hành dây chuyền robot xử lý pin';header.runs[0].font.size=Pt(9)
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run(f'Bản {VERSION}, {DATE}     Trang ');field(footer,'PAGE')
    for run in footer.runs:run.font.size=Pt(9)
    doc.add_paragraph('HƯỚNG DẪN SỬ DỤNG HỆ THỐNG',style='Title')
    doc.add_paragraph('Dây chuyền robot xử lý pin EDU-6R (R3 ∥ R1 ∥ R2)',style='Subtitle')
    doc.add_paragraph(f'Phiên bản {VERSION}\nNgày cập nhật: {DATE}\nNguồn nội dung: docs\\HUONG-DAN-HE-THONG.md')
    doc.add_paragraph('Dùng tài liệu này để khởi động, vận hành dây chuyền song song, điều khiển TEACH R1/R2, dạy điểm, lập JOB và xử lý sự cố. Đọc phần chạy nhanh trước, sau đó tra cứu từng chức năng theo mục lục.')
    doc.add_paragraph('Phạm vi: phần mềm mô phỏng phục vụ học tập. Các quy tắc trong tài liệu không thay thế quy trình vận hành thiết bị công nghiệp thật.')
    doc.add_page_break()
    doc.add_heading('Mục lục',1)
    for index,title in enumerate([x[2:] for x in BODY.splitlines() if x.startswith('# ')],1):
        p=doc.add_paragraph();p.paragraph_format.space_after=Pt(4)
        link=OxmlElement('w:hyperlink');link.set(qn('w:anchor'),f'chapter{index}')
        run=OxmlElement('w:r');text=OxmlElement('w:t');text.text=title;run.append(text);link.append(run);p._p.append(link)
    doc.add_page_break()
    lines=BODY.strip().splitlines();i=0;code=False;code_lines=[]
    while i<len(lines):
        line=lines[i].strip();i+=1
        if line.startswith('```'):
            if code:
                p=doc.add_paragraph('\n'.join(code_lines));p.paragraph_format.space_after=Pt(9)
                for run in p.runs:run.font.size=Pt(10)
                p.paragraph_format.keep_together=True
                code_lines=[]
            code=not code;continue
        if code:code_lines.append(line);continue
        if not line:continue
        if line.startswith('|'):
            rows=[line.strip('|').split('|')]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=lines[i].strip().strip('|').split('|');i+=1
                if not all(set(c.strip())<=set('-:') and c.strip() for c in row):rows.append(row)
            t=doc.add_table(rows=0,cols=len(rows[0]));t.autofit=False
            widths=[2.05,4.45] if len(rows[0])==2 else [1.55,2.25,2.7] if len(rows[0])==3 else [6.5/len(rows[0])]*len(rows[0])
            for col,w in zip(t.columns,widths):col.width=Inches(w)
            for ri,row in enumerate(rows):
                cells=t.add_row().cells
                for ci,(cell,text) in enumerate(zip(cells,row)):
                    cell.width=Inches(widths[ci]);cell.text=text
                    tcPr=cell._tc.get_or_add_tcPr()
                    borders=OxmlElement('w:tcBorders')
                    for edge in ('top','left','bottom','right'):
                        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
                    tcPr.append(borders)
                    for p in cell.paragraphs:
                        p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(3)
                        for run in p.runs:run.font.size=Pt(11);run.bold=ri==0
                    if ri==0:
                        sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E8EDF2');tcPr.append(sh)
                trPr=t.rows[-1]._tr.get_or_add_trPr();trPr.append(OxmlElement('w:cantSplit'))
                if ri==0:trPr.append(OxmlElement('w:tblHeader'))
            doc.add_paragraph().paragraph_format.space_after=Pt(0)
        elif line.startswith('# '):
            p=doc.add_heading(line[2:],1);index=line[2:].split('.',1)[0]
            begin=OxmlElement('w:bookmarkStart');begin.set(qn('w:id'),index);begin.set(qn('w:name'),'chapter'+index)
            end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),index)
            p._p.insert(1,begin);p._p.append(end)
        elif line.startswith('## '):doc.add_heading(line[3:],2)
        elif line.startswith('### '):doc.add_heading(line[4:],3)
        elif line[0].isdigit() and '. ' in line[:5]:
            if line.startswith('1. '):
                base=doc.styles['List Number'].element.xpath('./w:pPr/w:numPr/w:numId')[0].get(qn('w:val'))
                numbering=doc.part.numbering_part.element
                abstract=numbering.xpath(f'./w:num[@w:numId="{base}"]/w:abstractNumId')[0].get(qn('w:val'))
                num=numbering.add_num(int(abstract));num.add_lvlOverride(ilvl=0).add_startOverride(1)
                list_id=num.numId
            p=doc.add_paragraph(line.split('. ',1)[1],style='List Number')
            numPr=p._p.get_or_add_pPr().get_or_add_numPr();numPr.get_or_add_ilvl().val=0;numPr.get_or_add_numId().val=list_id
        else:doc.add_paragraph(line)
    OUT.mkdir(exist_ok=True,parents=True)
    name=f'Huong_dan_chi_tiet_he_thong_Robot_thay_pin_v{SHORT}.docx'
    doc.save(OUT/name)
    # The Markdown source is never rewritten by this tool.
    print(OUT/name)

if __name__=='__main__':build()
