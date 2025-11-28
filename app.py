from flask import Flask, request, jsonify
import PyPDF2
import re
import json
from datetime import datetime

app = Flask(__name__)

# def extract_header_info(text):
#     """Extract header information from Kaspi Bank statement"""
#     header = {}
#
#     # Extract card holder name
#     name_match = re.search(r'Kaspi Gold\s+balance statement.*?\n(.+?)\s+Card number', text, re.DOTALL)
#     if name_match:
#         header['card_holder'] = name_match.group(1).strip()
#
#     # Extract card number
#     card_match = re.search(r'Card number:\s*\*(\d+)', text)
#     if card_match:
#         header['card_number'] = '*' + card_match.group(1)
#
#     # Extract account number
#     account_match = re.search(r'Account number:\s*(KZ\d+)', text)
#     if account_match:
#         header['account_number'] = account_match.group(1)
#
#     # Extract statement period
#     period_match = re.search(r'for the period from ([\d.]+) to ([\d.]+)', text)
#     if period_match:
#         header['statement_period'] = f"{period_match.group(1)} to {period_match.group(2)}"
#         header['period_start'] = period_match.group(1)
#         header['period_end'] = period_match.group(2)
#
#     # Extract currency
#     currency_match = re.search(r'Currency:\s*(\w+)', text)
#     if currency_match:
#         header['currency'] = currency_match.group(1)
#
#     # Bank information
#     header['bank_name'] = 'JSC Kaspi Bank'
#     header['bank_bic'] = 'CASPKZKA'
#
#     return header


# def parse_kaspi_date(date_str):
#     """Parse Kaspi date format DD.MM.YY to YYYY-MM-DD"""
#     try:
#         # Handle format like "28.11.25"
#         dt = datetime.strptime(date_str.strip(), '%d.%m.%y')
#         return dt.strftime('%Y-%m-%d')
#     except ValueError:
#         return date_str


def clean_amount(amount_str):
    """Clean and convert amount string to float"""
    # Remove currency symbol and spaces
    amount_str = amount_str.replace('₸', '').replace(' ', '').replace(',', '')
    # Handle + and - signs
    amount_str = amount_str.strip()
    return float(amount_str)


def extract_transactions(text):
    """Extract transactions from Kaspi Bank statement"""
    transactions = []

    # Find the transactions section
    trans_start = text.find('Date Amount Transaction Details')
    if trans_start == -1:
        return transactions

    # Get text after the header
    trans_text = text[trans_start:]

    # Split by lines and process each line
    lines = trans_text.split('\n')

    for line in lines:
        # Skip header line and empty lines
        if 'Date Amount Transaction Details' in line or not line.strip():
            continue

        # Stop if we hit the footer
        # if 'The amount is blocked' in line or 'JSC «Kaspi Bank»' in line:
        #     break

        # Pattern: DD.MM.YY + or - amount ₸ TransactionType Details
        pattern = r'^(\d{2}\.\d{2}\.\d{2})\s+([\+\-])\s*([\d\s]+,\d{2})\s*₸\s+(\w+)\s+(.+)$'
        match = re.match(pattern, line.strip())

        if match:
            date_str = match.group(1)
            sign = match.group(2)
            amount_str = match.group(3)
            transaction_type = match.group(4)
            details = match.group(5).strip()

            try:
                amount = clean_amount(amount_str)
                if sign == '-':
                    amount = -amount

                transactions.append({
                    # 'date': parse_kaspi_date(date_str),
                    'amount': amount,
                    'transaction': transaction_type,
                    'details': details
                })
            except (ValueError, AttributeError):
                continue

    return transactions


# def extract_summary(text):
#     """Extract transaction summary from Kaspi statement"""
#     summary = {}
#
#     # Extract opening balance
#     opening_match = re.search(r'Card balance \d{2}\.\d{2}\.\d{2}\s+([\+\-])\s*([\d\s,]+,\d{2})\s*₸', text)
#     if opening_match:
#         amount = clean_amount(opening_match.group(2))
#         if opening_match.group(1) == '-':
#             amount = -amount
#         summary['opening_balance'] = amount
#
#     # Extract closing balance
#     closing_matches = re.findall(r'Card balance \d{2}\.\d{2}\.\d{2}\s+([\+\-])\s*([\d\s,]+,\d{2})\s*₸', text)
#     if len(closing_matches) >= 2:
#         amount = clean_amount(closing_matches[-1][1])
#         if closing_matches[-1][0] == '-':
#             amount = -amount
#         summary['closing_balance'] = amount
#
#     # Extract transaction totals
#     replenishment_match = re.search(r'Replenishment\s+([\+\-])\s*([\d\s,]+,\d{2})\s*₸', text)
#     if replenishment_match:
#         amount = clean_amount(replenishment_match.group(2))
#         summary['total_replenishment'] = amount
#
#     transfers_match = re.search(r'Transfers\s+([\+\-])\s*([\d\s,]+,\d{2})\s*₸', text)
#     if transfers_match:
#         amount = clean_amount(transfers_match.group(2))
#         summary['total_transfers'] = amount
#
#     purchases_match = re.search(r'Purchases\s+([\+\-])\s*([\d\s,]+,\d{2})\s*₸', text)
#     if purchases_match:
#         amount = clean_amount(purchases_match.group(2))
#         summary['total_purchases'] = amount
#
#     withdrawals_match = re.search(r'Withdrawals\s+([\+\-])\s*([\d\s,]+,\d{2})\s*₸', text)
#     if withdrawals_match:
#         amount = clean_amount(withdrawals_match.group(2))
#         summary['total_withdrawals'] = amount
#
#     return summary


@app.route('/convert', methods=['POST'])
def convert_pdf_to_json():
    """
    Endpoint to convert Kaspi Bank PDF to JSON
    Expects a PDF file in the request
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not file.filename.endswith('.pdf'):
        return jsonify({'error': 'File must be a PDF'}), 400

    try:
        # Read PDF
        pdf_reader = PyPDF2.PdfReader(file)

        # Extract text from all pages
        full_text = ''
        for page in pdf_reader.pages:
            full_text += page.extract_text() + '\n'

        # Extract all information
        # header = extract_header_info(full_text)
        transactions = extract_transactions(full_text)
        # summary = extract_summary(full_text)

        # Return only transactions
        return jsonify(transactions), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# @app.route('/convert-text', methods=['POST'])
# def convert_text_to_json():
#     """
#     Alternative endpoint that accepts raw text instead of PDF
#     Useful for testing
#     """
#     data = request.get_json()
#
#     if not data or 'text' not in data:
#         return jsonify({'error': 'No text provided'}), 400
#
#     text = data['text']
#
#     try:
#         header = extract_header_info(text)
#         transactions = extract_transactions(text)
#
#         # Return only transactions
#         return jsonify(transactions), 200
#
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)