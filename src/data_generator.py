import os
from pathlib import Path
import openpyxl
from docx import Document
from pptx import Presentation
from pptx.util import Inches, Pt
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_pdf(path: Path):
    doc = SimpleDocTemplate(str(path), pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Custom style for readability
    style_body = ParagraphStyle('Body', parent=styles['Normal'], fontSize=10, leading=14)
    style_title = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=18, leading=22, spaceAfter=12)
    
    story.append(Paragraph("MIT 6.0001: Introduction to Computer Science and Python", style_title))
    story.append(Spacer(1, 10))
    story.append(Paragraph("[Professor Sora]: Welcome to Lecture 1. Today we are discussing Recursion, Object-Oriented Programming, and Big-O algorithm complexity.", style_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("A recursive function must have two components: a base case and a recursive step. Without a base case, the function will execute indefinitely, leading to a stack overflow. OOP allows us to encapsulate data and behavior into classes using dunder methods like __init__.", style_body))
    
    doc.build(story)
    print(f"Generated PDF at: {path}")

def generate_docx(path: Path):
    doc = Document()
    doc.add_heading('Cloud Systems Architecture & SRE Operations', 0)
    
    doc.add_heading('1. Distributed Caching & Scaling', level=1)
    doc.add_paragraph('Distributed systems rely heavily on caching patterns to reduce latency. Write-through caches update the database and cache simultaneously, ensuring consistency. Write-back caches update the cache first, updating the database asynchronously to maximize write speeds.')
    
    doc.add_heading('2. Cascading Failure Mitigation', level=1)
    doc.add_paragraph('When database connection pools exhaust, microservices can face cascading failures. Implementing the circuit-breaker pattern allows services to fail fast and recover gracefully under high load.')
    
    doc.save(path)
    print(f"Generated DOCX at: {path}")

def generate_xlsx(path: Path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Accounting Standards"
    
    # Header
    ws.append(["Topic", "German HGB Treatment", "US GAAP Treatment", "Reconciliation Adjustment"])
    
    # Data Rows
    ws.append([
        "Capitalized R&D", 
        "Optional capitalization allowed under § 248 HGB", 
        "Mandatory expensing as incurred", 
        "Expense capitalized development assets on conversion"
    ])
    ws.append([
        "Pension Provisions", 
        "Discounted at 10-year Bundesbank historical averages", 
        "Discounted at current high-quality corporate bond yields", 
        "Adjust liabilities to current bond yield curve"
    ])
    
    wb.save(path)
    print(f"Generated XLSX at: {path}")

def generate_pptx(path: Path):
    prs = Presentation()
    slide_layout = prs.slide_layouts[1] # Title and Content
    
    # Slide 1: Title
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    content = slide.placeholders[1]
    title.text = "M&A Regulatory Antitrust & Compliance"
    tf = content.text_frame
    tf.text = "Understanding Transaction Filing Thresholds"
    
    # Slide 2: HHI
    slide2 = prs.slides.add_slide(slide_layout)
    title2 = slide2.shapes.title
    content2 = slide2.placeholders[1]
    title2.text = "Herfindahl-Hirschman Index (HHI)"
    tf2 = content2.text_frame
    tf2.text = "1. HHI measures market concentration: HHI = sum(s_i ^ 2)\n"
    p2 = tf2.add_paragraph()
    p2.text = "2. Delta > 200 and post-merger HHI > 2500 triggers DOJ/FTC structural reviews."
    
    prs.save(path)
    print(f"Generated PPTX at: {path}")

def main():
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    generate_pdf(data_dir / "topic_python_cs.pdf")
    generate_docx(data_dir / "topic_cloud_architecture.docx")
    generate_xlsx(data_dir / "topic_international_compliance.xlsx")
    generate_pptx(data_dir / "topic_cognitive_science.pptx")
    print("All binary learning assets generated successfully!")

if __name__ == "__main__":
    main()
