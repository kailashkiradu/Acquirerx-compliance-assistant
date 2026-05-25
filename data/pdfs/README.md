# Compliance PDFs

Place your compliance PDF documents here before running the ingestion script.

## Recommended documents

1. **PCI-DSS v4.0** — PCI Security Standards Council Quick Reference Guide  
   Download from: https://www.pcisecuritystandards.org/document_library

2. **RBI Master Direction on Digital Payment Security**  
   Download from: https://www.rbi.org.in

## Auto-download

Run the download script to fetch sample documents automatically:

```bash
python -m scripts.download_pdfs
```

## After adding PDFs

Run the ingestion script to build the FAISS vector index:

```bash
python -m scripts.ingest
```
