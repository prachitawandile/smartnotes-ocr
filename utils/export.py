"""Document exporters for converting saved notes into downloadable TXT and ReportLab PDF files."""

import io
from datetime import datetime

def _build_export_filename(title, ext):
    """Sanitize note title into a safe download filename with the given extension."""
    clean_filename = "".join([c if c.isalnum() or c in (' ', '_', '-') else '_' for c in title]).strip()
    return f"{clean_filename or 'smartnotes_export'}.{ext}"


def export_note_txt(note):
    """Format a note dictionary into a plain-text export string and filename."""
    title = note.get('title', 'Untitled Note')
    subject = note.get('subject', 'General')
    topic = note.get('topic', '')
    tags = note.get('tags', [])
    tags_str = " ".join([f"#{t}" if not t.startswith('#') else t for t in tags])
    created_at = note.get('created_at', str(datetime.now().strftime('%Y-%m-%d %H:%M')))
    confidence = note.get('ocr_confidence', 0.0)
    text = note.get('extracted_text', '')

    separator = "=" * 60

    content = f"""{separator}
SMARTNOTES — DIGITAL NOTE EXPORT
{separator}

Title:          {title}
Subject:        {subject}
Topic:          {topic if topic else 'N/A'}
Date:           {created_at}
OCR Confidence: {confidence}%
Tags:           {tags_str if tags_str else 'None'}

{separator}
NOTE CONTENT:
{separator}

{text}

{separator}
Exported from SmartNotes — OCR-Based Handwritten Notes Organizer
"Turn handwritten pages into organized digital knowledge."
{separator}
"""
    return content, _build_export_filename(title, 'txt')

def _build_pdf_styles():
    """Create the ReportLab paragraph styles used in exported PDF notes."""
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    styles = getSampleStyleSheet()
    return {
        'brand': ParagraphStyle(
            'BrandStyle', parent=styles['Normal'], fontName='Helvetica-Bold',
            fontSize=16, textColor=colors.HexColor('#0f172a'), leading=20
        ),
        'tagline': ParagraphStyle(
            'TaglineStyle', parent=styles['Normal'], fontName='Helvetica',
            fontSize=9, textColor=colors.HexColor('#64748b'), leading=12
        ),
        'title': ParagraphStyle(
            'NoteTitle', parent=styles['Heading1'], fontName='Helvetica-Bold',
            fontSize=18, textColor=colors.HexColor('#1e293b'), leading=22, spaceAfter=6
        ),
        'meta': ParagraphStyle(
            'MetaValue', parent=styles['Normal'], fontName='Helvetica',
            fontSize=9, textColor=colors.HexColor('#1e293b'), leading=12
        ),
        'body': ParagraphStyle(
            'NoteBody', parent=styles['Normal'], fontName='Helvetica',
            fontSize=10.5, textColor=colors.HexColor('#1e293b'), leading=16,
            spaceBefore=8, spaceAfter=8
        ),
        'footer': ParagraphStyle(
            'DocFooter', parent=styles['Normal'], fontName='Helvetica',
            fontSize=8, textColor=colors.HexColor('#94a3b8'), alignment=1
        ),
    }


def export_note_pdf(note):
    """Generate a formatted ReportLab PDF document in memory and return (buffer, filename)."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib import colors

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
        )

        title = note.get('title', 'Untitled Note')
        subject = note.get('subject', 'General')
        topic = note.get('topic', '')
        tags = note.get('tags', [])
        tags_str = "  ".join([f"#{t}" if not t.startswith('#') else t for t in tags])
        created_at = str(note.get('created_at', datetime.now().strftime('%Y-%m-%d')))
        confidence = note.get('ocr_confidence', 0.0)
        text = note.get('extracted_text', '')

        pdf_styles = _build_pdf_styles()
        story = [
            Paragraph("SmartNotes", pdf_styles['brand']),
            Paragraph("Turn handwritten pages into organized digital knowledge", pdf_styles['tagline']),
            Spacer(1, 10),
            HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563eb'), spaceBefore=2, spaceAfter=14),
            Paragraph(title, pdf_styles['title']),
            Spacer(1, 4),
        ]

        meta_data = [
            [
                Paragraph("<b>Subject:</b> " + subject, pdf_styles['meta']),
                Paragraph("<b>Topic:</b> " + (topic if topic else 'N/A'), pdf_styles['meta'])
            ],
            [
                Paragraph(f"<b>OCR Confidence:</b> {confidence}%", pdf_styles['meta']),
                Paragraph("<b>Date:</b> " + created_at[:16], pdf_styles['meta'])
            ]
        ]
        meta_table = Table(meta_data, colWidths=[260, 260])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        story.extend([meta_table, Spacer(1, 14)])

        for para in text.split('\n'):
            clean_para = para.strip()
            if clean_para:
                # Escape XML reserved characters so ReportLab does not parse raw text as markup
                safe_para = clean_para.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(safe_para, pdf_styles['body']))
            else:
                story.append(Spacer(1, 6))

        story.append(Spacer(1, 16))
        if tags_str:
            story.extend([
                HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#cbd5e1'), spaceBefore=6, spaceAfter=8),
                Paragraph(f"<b>Tags:</b> {tags_str}", pdf_styles['meta']),
                Spacer(1, 10),
            ])

        story.extend([
            Spacer(1, 15),
            Paragraph("Generated by SmartNotes • Student Productivity & OCR Knowledge System", pdf_styles['footer']),
        ])

        doc.build(story)
        buffer.seek(0)
        return buffer, _build_export_filename(title, 'pdf')

    except Exception as e:
        raise RuntimeError(f"PDF generation failed: {e}")
