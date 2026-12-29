from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
POLICY_FILE = PROJECT_ROOT / "knowledge_base" / "loan_policy.txt"

def read_policy() -> str:
    if not POLICY_FILE.exists():
        raise FileNotFoundError(f"Policy file not found: {POLICY_FILE}")
    return POLICY_FILE.read_text(encoding="utf-8")

if __name__ == "__main__":
    print(read_policy())
