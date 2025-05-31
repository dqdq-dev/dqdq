query = """
SELECT *ret ert ert ert 
            FROM (
        SELECT id, COUNT(*) as duplicate_count
        FROM users

        GROUP    BY
          id
        HAVING COUNT(*) > 1
        ) AS duplicates

            WHERE
             
               NOT 
                 (id IS NULL)"""

import sqlparse

# SQLParse formatting
formatted = sqlparse.format(query, reindent=True, keyword_case='upper')
print("Original Query:")
print("----------------------")
print(query)
print("----------------------")
print("SQLParse Formatted:")
print(formatted)
print("----------------------")

# SQLFluff - simple formatting
print("SQLFluff Formatted:")
print("----------------------")
import sqlfluff

def format_sql_simple(sql: str, dialect: str = "ansi"):
    """Format SQL using sqlfluff with default rules"""
    return sqlfluff.api.format(sql, dialect=dialect)

formatted_sqlfluff = format_sql_simple(query)
print(formatted_sqlfluff)