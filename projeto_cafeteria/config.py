# config.py

# String de conexão para o SQL Server (usando Autenticação do Windows)

DATABASE_CONNECTION = (
    r'DRIVER={ODBC Driver 17 for SQL Server};'
    r'SERVER=MUNDO\SQLEXPRESS;' 
    r'DATABASE=CafeteriaGourmetDB;'
    r'Trusted_Connection=yes;'
)