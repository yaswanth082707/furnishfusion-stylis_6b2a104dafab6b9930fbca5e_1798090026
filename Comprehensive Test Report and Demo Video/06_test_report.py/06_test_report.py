"""Task 6: Basic end-to-end checks and text report for FurnishFusion."""
import os, time, json, urllib.request, urllib.error
from datetime import datetime

BASE_URL = os.getenv("FURNISHFUSION_URL", "http://127.0.0.1:5000")
checks = []

def check(name, path, expected=200):
    url = BASE_URL.rstrip("/") + path
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=10) as res:
            ok = res.status == expected
            detail = f"HTTP {res.status}"
    except Exception as exc:
        ok, detail = False, str(exc)
    checks.append({"test": name, "passed": ok, "detail": detail})
    print(("PASS" if ok else "FAIL") + f" | {name} | {detail}")

if __name__ == "__main__":
    started = time.time()
    check("Home page", "/")
    check("Health endpoint", "/health")
    check("Catalog/search endpoint", "/?q=sofa")
    elapsed = round((time.time() - started) * 1000, 2)
    report = {
        "project": "FurnishFusion",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "base_url": BASE_URL,
        "response_check_duration_ms": elapsed,
        "passed": sum(x["passed"] for x in checks),
        "failed": sum(not x["passed"] for x in checks),
        "checks": checks,
        "manual_aws_checks": [
            "Confirm DynamoDB order item is written after checkout.",
            "Confirm S3 product image object exists.",
            "Confirm Lambda invocation succeeds and SES email arrives.",
            "Confirm ALB target health is healthy.",
            "Increase CPU/load and confirm Auto Scaling activity."
        ]
    }
    with open("furnishfusion_test_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("Report saved to furnishfusion_test_report.json")
