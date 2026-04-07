import json
from app.services.nl_to_sql import process_nl_query

if __name__ == "__main__":
    result = process_nl_query("Find all captains", 5)
    with open("test_result.json", "w") as f:
        json.dump(result, f, indent=2)
