# Identity Document OCR

## Description

Identity Document OCR is a structured data extraction engine focused on Colombian identity documents. It processes document images and converts them into machine-readable data using a modular OCR pipeline.

**Motivation**  
This project was developed as part of a biometric electoral system, where fast and accurate identity verification is critical. Manual data entry is slow, error-prone, and not scalable in real-world scenarios.

**Why was this project built?**  
To automate the extraction of information from official documents in environments with multiple formats, visual variations, and inconsistent image quality.

**What problem does it solve?**  
- Automates extraction of key identity fields (ID number, names, etc.)  
- Reduces human error in data entry  
- Enables integration with biometric and identity verification systems  

**What did I learn?**  
- Designing modular architectures using SOLID and GRASP principles  
- Integrating OpenCV with OCR engines such as PaddleOCR  
- Handling real-world image processing challenges  
- Building parsers for heterogeneous document formats  

---

## Table of Contents

- [Installation](#installation)
- [Usage](#usage)
- [Features](#features)
- [Tests](#tests)
- [Credits](#credits)
- [License](#license)

---

## Installation

### Requirements

- Python 3.11
- Virtual environment (recommended)

### Setup

```bash
git clone https://github.com/your-username/identity-document-ocr.git
cd identity-document-ocr

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt



##credits

Developed by:

## Author

Daniel Turizo  
Systems Engineering Student — Universidad Popular del Cesar  
GitHub: https://github.com/ddturizo-eng
