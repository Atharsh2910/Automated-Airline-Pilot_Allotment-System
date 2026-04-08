import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.nl_to_sql import process_nl_query

result = process_nl_query("Find 5 pilots who are captains")
print("Natural Query:", result['natural_query'])
print("Generated SQL:", result['generated_sql'])
print("Justification:", result['explanation'])
print("Results count:", result['result_count'])
print("Sample Results:", result['results'][:2] if result['results'] else [])
print("Error:", repr(result.get('execution_error')))
