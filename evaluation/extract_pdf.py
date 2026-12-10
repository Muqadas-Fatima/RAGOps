from pypdf import PdfReader

pdf_path = "data/policies/sample_policy.pdf"
reader = PdfReader(pdf_path)

print("Total pages:", len(reader.pages))

for i, page in enumerate(reader.pages):
    print("\n========== PAGE", i + 1, "==========")
    print(page.extract_text() or "No extractable text")
