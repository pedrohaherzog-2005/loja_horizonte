SELECT p.id AS pedido_id,c.nome AS cliente,
 CASE p.estado WHEN 1 THEN 'CRIADO' WHEN 2 THEN 'PAGO' ELSE p.estado::text END AS estado,
 sum(i.quantidade*i.preco_unitario) AS total
FROM pedido p JOIN cliente c ON c.id=p.cliente_id JOIN item_pedido i ON i.pedido_id=p.id
GROUP BY p.id,c.nome ORDER BY p.id;
SELECT id,nome,preco_atual FROM produto WHERE categoria='TRILHA' AND preco_atual BETWEEN 80 AND 120 ORDER BY id;
SELECT id,nome,preco_atual FROM produto WHERE categoria='TRILHA' AND preco_atual BETWEEN 40 AND 60 ORDER BY id;
