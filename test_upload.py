import requests
import json
import PyPDF2

# First, let's see what the PDF text looks like
pdf_reader = PyPDF2.PdfReader(r'D:\Downloads2\gold_statement.pdf')
full_text = ''
for page in pdf_reader.pages:
    full_text += page.extract_text() + '\n'

# Print first 2000 characters to see the format
print("PDF TEXT SAMPLE:")
print(full_text[:2000])
print("\n" + "="*50 + "\n")

# Now test the API
url = 'http://localhost:5000/convert'
files = {'file': open(r'D:\Downloads2\gold_statement.pdf', 'rb')}

response = requests.post(url, files=files)
print(json.dumps(response.json(), indent=2, ensure_ascii=False))