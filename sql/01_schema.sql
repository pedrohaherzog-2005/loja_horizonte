CREATE TABLE cliente(id int PRIMARY KEY,nome text NOT NULL,contato_email text);
CREATE TABLE produto(id int PRIMARY KEY,nome text NOT NULL,categoria text NOT NULL,
 preco_atual numeric(12,2) NOT NULL CHECK(preco_atual>=0), atributos jsonb NOT NULL);
CREATE TABLE estoque(produto_id int PRIMARY KEY REFERENCES produto,
 disponivel int NOT NULL CHECK(disponivel>=0));
CREATE TABLE pedido(id int PRIMARY KEY,cliente_id int NOT NULL REFERENCES cliente,
 estado int NOT NULL CHECK(estado>0),versao int NOT NULL CHECK(versao>0));
CREATE TABLE item_pedido(pedido_id int REFERENCES pedido,produto_id int REFERENCES produto,
 quantidade int NOT NULL CHECK(quantidade>0),preco_unitario numeric(12,2) NOT NULL CHECK(preco_unitario>=0),
 PRIMARY KEY(pedido_id,produto_id));
