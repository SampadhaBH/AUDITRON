import argparse
from .core import audit_pdf_file, render_html_report

def main():
    parser = argparse.ArgumentParser(description="Auditron PDF scanning tool")
    parser.add_argument("pdf", help="Path to PDF file to scan")
    parser.add_argument("--html", help="Write HTML report to this path")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    try:
        results = audit_pdf_file(args.pdf)
        if args.html:
            html_path = render_html_report(results, output_path=args.html)
            print(f"✅ HTML report generated at: {html_path}")
        if args.json:
            import json
            print(json.dumps(results, indent=2))
    except FileNotFoundError:
        print(f"❌ Error: file not found: {args.pdf}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
