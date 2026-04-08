import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.nl_to_sql import process_nl_query

result = process_nl_query("Find 5 pilots who are captains")
with open('debug.txt', 'w') as f:
    f.write(str(result.get('execution_error')))
