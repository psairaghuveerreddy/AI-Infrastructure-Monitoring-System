from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def generate_interview_guide_pdf():
    doc = SimpleDocTemplate("AI_Infra_Monitoring_Interview_Guide.pdf", pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Title
    story.append(Paragraph("AI Infrastructure Monitoring Interview Guide", styles['Title']))
    story.append(Spacer(1, 12))

    # Summary
    story.append(Paragraph("Project Summary", styles['Heading2']))
    story.append(Paragraph(
        "A real-time monitoring system for server metrics (CPU, RAM, response time). "
        "It uses a sliding window (deque) to maintain the last 20 readings per server, "
        "calculates running mean and standard deviation, and flags anomalies when CPU > mean + 2*std.",
        styles['Normal']
    ))
    story.append(Spacer(1, 12))

    # Technical Details
    story.append(Paragraph("Technical Details", styles['Heading2']))
    story.append(Paragraph("• <b>Backend:</b> FastAPI (Async, Pydantic validation)", styles['Normal']))
    story.append(Paragraph("• <b>Storage:</b> MongoDB (Time-series optimization)", styles['Normal']))
    story.append(Paragraph("• <b>Anomaly Detection:</b> Sliding window (deque), O(1) complexity", styles['Normal']))
    story.append(Paragraph("• <b>Dashboard:</b> Streamlit + Plotly", styles['Normal']))
    story.append(Spacer(1, 12))

    # Cheat Sheet
    story.append(Paragraph("Interview Cheat Sheet", styles['Heading2']))
    story.append(Paragraph("<b>Q: How does anomaly detection work?</b>", styles['Heading3']))
    story.append(Paragraph("A: I use a sliding window of the last 20 CPU readings per server. I compute the mean and standard deviation. If the current reading is greater than (mean + 2*standard deviation), it is flagged as an anomaly.", styles['Normal']))
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Q: Why use a deque?</b>", styles['Heading3']))
    story.append(Paragraph("A: `collections.deque(maxlen=20)` automatically keeps only the last 20 items, dropping the oldest. This is O(1) for adding new readings.", styles['Normal']))
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Q: How would you scale?</b>", styles['Heading3']))
    story.append(Paragraph("A: Distributed caching (Redis), sharding MongoDB by server_id, and adding a message queue (Kafka) for high-throughput ingestion.", styles['Normal']))
    story.append(Spacer(1, 12))

    # Build
    doc.build(story)
    print("PDF generated: AI_Infra_Monitoring_Interview_Guide.pdf")

if __name__ == "__main__":
    generate_interview_guide_pdf()
