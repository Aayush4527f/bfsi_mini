
from core.memory import MemoryManager

def verify():
    mm = MemoryManager()
    
    print("--- Verifying Regulations ---")
    regs = mm.regulatory.get_all()
    print(f"Regulations count: {len(regs)}")
    
    print("\n--- Verifying Templates ---")
    templates = mm.historical.get_templates()
    print(f"Total Templates: {len(templates)}")
    
    typologies = [
        "transaction_fraud",
        "elder_exploitation",
        "money_mule",
        "romance_scam",
        "sanctions_evasion",
        "crypto_layering"
    ]
    
    for t in typologies:
        tmpl = mm.historical.get_by_typology(t)
        print(f"Templates for '{t}': {len(tmpl)}")
        if len(tmpl) < 5:
            print(f"❌ WARNING: Only {len(tmpl)} templates for {t} (Expected 5+)")
    
    print("\n--- Verifying Patterns ---")
    patterns = mm.typology.get_patterns("romance_scam")
    print(f"Romance Scam patterns: {len(patterns)}")
    if len(patterns) == 0:
        print("❌ ERROR: Romance Scam patterns missing!")

if __name__ == "__main__":
    verify()
