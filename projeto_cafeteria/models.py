# models.py - O MODEL (Comunicação com o DB)

import pyodbc
from config import DATABASE_CONNECTION 
from flask import session 

# ----------------------------------------------------------------------
# 1. FUNÇÕES DE LEITURA (SELECT) -
# ----------------------------------------------------------------------

def get_produtos():
    """Busca a lista de todos os produtos (cafés) no SQL Server."""
    produtos = []
    
    try:
        with pyodbc.connect(DATABASE_CONNECTION) as conn:
            cursor = conn.cursor()
            
            query = "SELECT id_produto, nome, preco, tipo_moagem FROM Produtos"
            cursor.execute(query)
            
            for row in cursor.fetchall():
                produtos.append({
                    'id': row[0],
                    'nome': row[1],
                    'preco': f"R$ {row[2]:.2f}", 
                    'moagem': row[3]
                })
    except pyodbc.Error as ex:
        sqlstate = ex.args[0]
        print(f"Erro ao conectar ou executar SQL: {sqlstate}")
        
    return produtos


def get_produto_by_id(produto_id):
    """Busca um único produto (detalhes) no banco de dados pelo ID."""
    produto = None
    try:
        with pyodbc.connect(DATABASE_CONNECTION) as conn:
            cursor = conn.cursor()
            
            query = "SELECT id_produto, nome, preco, descricao, tipo_moagem FROM Produtos WHERE id_produto = ?"
            cursor.execute(query, produto_id) 
            
            row = cursor.fetchone() 
            
            if row:
                 produto = {
                    'id': row[0],
                    'nome': row[1],
                    'preco': f"R$ {row[2]:.2f}",
                    'descricao': row[3],
                    'moagem': row[4]
                }
    except pyodbc.Error as ex:
        print(f"Erro ao buscar produto por ID: {ex}")
        
    return produto

# ----------------------------------------------------------------------
# 2. FUNÇÕES DE CÁLCULO/PREPARAÇÃO 
# ----------------------------------------------------------------------

def get_carrinho_detalhado(carrinho_sessao):
    """
    Recebe o carrinho da sessão e retorna uma lista com os detalhes e subtotais.
    Esta função é usada pelo Controller para ver o carrinho e para o Checkout.
    """
    itens_com_detalhes = []
    
    # Busca os detalhes de cada produto na sessão
    for id_produto_str, quantidade in carrinho_sessao.items():
        produto = get_produto_by_id(int(id_produto_str)) # Chama a função de SELECT já existente
        if produto:
            produto['quantidade'] = quantidade
            
            # Tratamento e cálculo do subtotal
            # É necessário tratar a string 'R$ xx.xx' de volta para float para calcular
            preco_float = float(produto['preco'].replace('R$', '').replace(',', '.').strip()) 
            produto['subtotal'] = f"R$ {(preco_float * quantidade):.2f}"
            itens_com_detalhes.append(produto)
            
    return itens_com_detalhes


# ----------------------------------------------------------------------
# 3. FUNÇÃO DE TRANSAÇÃO (INSERT) - FINALIZAÇÃO DA COMPRA
# ----------------------------------------------------------------------

def finalizar_compra(nome_cliente, email_cliente, itens_carrinho):
    """
    Grava o cliente e o pedido nas tabelas do SQL Server (Clientes, Pedidos, ItensPedido).
    Retorna o ID do pedido criado.
    """
    conn = None # Declara conn fora do try para ser acessível no rollback
    try:
        conn = pyodbc.connect(DATABASE_CONNECTION)
        cursor = conn.cursor()
        
        # 1. TENTA ENCONTRAR O CLIENTE PELO E-MAIL (OU INSERE UM NOVO)
        cursor.execute("SELECT id_cliente FROM Clientes WHERE email = ?", email_cliente)
        cliente_row = cursor.fetchone()
        
        if cliente_row:
            id_cliente = cliente_row[0]
        else:
            # Se o cliente não existe, insere um novo e pega o ID gerado
            # GETDATE() é a função do SQL Server para data/hora atual
            sql_insert_cliente = "INSERT INTO Clientes (nome, email, senha_hash, data_cadastro) VALUES (?, ?, 'hash_ficticio', GETDATE()); SELECT SCOPE_IDENTITY();"
            cursor.execute(sql_insert_cliente, nome_cliente, email_cliente)
            
            cursor.nextset() 
            id_cliente = cursor.fetchval() 

        # 2. INSERE O PEDIDO NA TABELA PEDIDOS
        valor_total_pedido = sum(float(item['subtotal'].replace('R$', '').replace(',', '.').strip()) for item in itens_carrinho)
        
        sql_insert_pedido = "INSERT INTO Pedidos (id_cliente, data_pedido, status_pedido, valor_total) VALUES (?, GETDATE(), 'Processando', ?); SELECT SCOPE_IDENTITY();"
        cursor.execute(sql_insert_pedido, id_cliente, valor_total_pedido)
        
        # Avança o cursor para obter o ID gerado pelo IDENTITY
        cursor.nextset() 
        id_pedido = cursor.fetchval()

        # 3. INSERE OS ITENS NA TABELA ITENSPEDIDO
        for item in itens_carrinho:
            preco_unitario_float = float(item['preco'].replace('R$', '').replace(',', '.').strip())

            sql_insert_item = "INSERT INTO ItensPedido (id_pedido, id_produto, quantidade, preco_unitario) VALUES (?, ?, ?, ?)"
            cursor.execute(sql_insert_item, id_pedido, item['id'], item['quantidade'], preco_unitario_float)
        
        # Confirma todas as operações da transação
        conn.commit()
        return id_pedido

    except pyodbc.Error as ex:
        # Se ocorrer qualquer erro, desfazemos todas as operações para manter a integridade
        if conn:
            conn.rollback()
        print(f"Erro CRÍTICO na finalização da compra (Transação desfeita): {ex}")
        return None
    finally:
        # Garante que a conexão seja fechada
        if conn:
            conn.close()