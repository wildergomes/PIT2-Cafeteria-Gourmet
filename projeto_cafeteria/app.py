# app.py - O CONTROLLER 

# 1. IMPORTAÇÕES NECESSÁRIAS: TUDO NO TOPO!
from flask import (
    Flask, 
    render_template, 
    session, 
    redirect, 
    url_for, 
    request, 
    flash # <-- Adicionado para mensagens de erro
)
import models 

app = Flask(__name__)
# CHAVE SECRETA: ESSENCIAL PARA A SEGURANÇA DA SESSÃO DO CARRINHO
app.secret_key = 'QUEROCAFE' 

# ----------------------------------------------------------------------
# ROTAS (CONTROLLERS)
# ----------------------------------------------------------------------

# Rota principal (URL: http://127.0.0.1:5000/)
@app.route('/')
def listar_produtos():
    lista_de_cafes = models.get_produtos()
    return render_template('produtos.html', produtos=lista_de_cafes)


# Rota para Detalhe do Produto
@app.route('/produto/<int:produto_id>')
def detalhe_produto(produto_id):
    produto = models.get_produto_by_id(produto_id)
    if produto:
        return render_template('detalhe.html', produto=produto)
    else:
        return "Produto não encontrado", 404


# Rota para Adicionar ao Carrinho (Recebe o formulário via POST)
@app.route('/adicionar-carrinho/<int:produto_id>', methods=['POST'])
def adicionar_carrinho(produto_id):
    if 'carrinho' not in session:
        session['carrinho'] = {}
        
    try:
        quantidade = int(request.form.get('quantidade', 1)) 
    except ValueError:
        quantidade = 1 

    session['carrinho'][str(produto_id)] = session['carrinho'].get(str(produto_id), 0) + quantidade
    
    # Redireciona o usuário para a rota que exibe o carrinho
    return redirect(url_for('ver_carrinho'))


# Rota para Visualizar o Carrinho (Refatorada para usar a função do Model)
@app.route('/carrinho')
def ver_carrinho():
    carrinho_sessao = session.get('carrinho', {})
    
    # Usa a função do Model para buscar detalhes e calcular subtotais
    itens_com_detalhes = models.get_carrinho_detalhado(carrinho_sessao)

    # Renderiza a View (carrinho.html), passando a lista detalhada
    return render_template('carrinho.html', itens_carrinho=itens_com_detalhes)


# ROTA NOVO: Checkout (Exibir Formulário e Processar o Pagamento)
@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    carrinho_sessao = session.get('carrinho', {})
    itens_carrinho = models.get_carrinho_detalhado(carrinho_sessao)
    
    if not itens_carrinho:
        flash("Seu carrinho está vazio e não pode ser finalizado!", 'warning')
        return redirect(url_for('listar_produtos'))
    
    if request.method == 'POST':
        # 1. Recebe os dados do cliente
        nome = request.form.get('nome')
        email = request.form.get('email')
        
        # 2. Chama o Model para salvar a transação no SQL Server
        id_pedido = models.finalizar_compra(nome, email, itens_carrinho)
        
        if id_pedido:
            # 3. Limpa o carrinho da sessão e redireciona para confirmação
            session.pop('carrinho', None)
            return redirect(url_for('confirmacao_pedido', id_pedido=id_pedido))
        else:
            # Se o Model retornar None, houve um erro no DB (conexão ou SQL)
            flash("Erro ao processar o pagamento. Tente novamente.", 'danger')
            
    # Exibe o formulário de checkout (ou o erro, se houver)
    return render_template('checkout.html', itens_carrinho=itens_carrinho)


# ROTA NOVO: Confirmação
@app.route('/confirmacao/<int:id_pedido>')
def confirmacao_pedido(id_pedido):
    
    return render_template('confirmacao.html', id_pedido=id_pedido)


# ----------------------------------------------------------------------
# BLOCO DE EXECUÇÃO
# ----------------------------------------------------------------------
if __name__ == '__main__':
    app.run(debug=True)