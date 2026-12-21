import yaml

RULES_FILE = "pipeline/rules/quality_rules.yaml"

with open(RULES_FILE, "r") as file:
    config = yaml.safe_load(file)

print("\n========== LOADED QUALITY RULES ==========")
print("Dataset:", config["dataset"])
print("Total rules:", len(config["rules"]))

for rule in config["rules"]:
    print(
        f"Rule: {rule['name']} | "
        f"Type: {rule['type']} | "
        f"Severity: {rule['severity']}"
    )