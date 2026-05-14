# Daniel Lin - Python Automation Portfolio

This repository contains Python automation scripts demonstrating practical skills in web scraping, data processing, and file automation.

## Projects

### 1. Stock Data Scraper (`stock_scraper.py`)
Fetches real-time stock data from public Chinese finance APIs (Sina/Tencent). Supports batch fetching, CSV export, and daily price change alerts.

**Skills demonstrated:** Web scraping, API integration, data export, scheduling

### 2. Excel Data Processor (`excel_processor.py`)
Cleans and transforms Excel/CSV files: removes duplicates, fills missing values, normalizes formats, generates summary reports.

**Skills demonstrated:** Pandas, openpyxl, data cleaning, business reporting

### 3. File Automation Tool (`file_automator.py`)
Batch renames, organizes, and categorizes files by extension/date. Can also archive old files and generate directory reports.

**Skills demonstrated:** File I/O, os/shutil, pattern matching, automation

## How to Run

```bash
# Install dependencies
pip install pandas openpyxl requests

# Run each script
python stock_scraper.py
python excel_processor.py
python file_automator.py
```

## Requirements
- Python 3.8+
- See requirements.txt for full dependencies
