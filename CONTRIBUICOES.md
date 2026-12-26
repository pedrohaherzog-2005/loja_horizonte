# Registro individual de contribuições | Loja Horizonte

**Disciplina:** Persistência de Dados e Bancos Distribuídos  
**Estudante responsável pela execução local e análise:** Pedro Henrique Alvarenga Herzog  
**Projeto:** Loja_Horizonte • versões T1, T2 e T3

Executei os testes localmente com Docker Compose. A pasta `novas/` reúne as saídas locais. A pasta `evidencias/` contém os ensaios de referência de 20/12/2026, produzidos com assistência de IA na preparação do projeto. As análises de T2 e T3 abaixo identificam os registros de referência utilizados.

## T1 — Escolha e modelagem da persistência

**Contribuição:** Execução do perfil básico, teste das restrições de integridade e conferência das consultas de pedidos e catálogo.  
**Arquivos relacionados:** `basico.py`, `catalogo.py` e `sql/03_consultas.sql`.  
**Evidência local:** `novas/basico/` • execução encerrada em 26/12/2026 às 20h09min11s UTC com `ACEITE OK`.

### Explicação da evidência

O pedido 702 mostra por que a loja precisa guardar o preço de cada item no momento da compra. Bruno pagou R$ 95,00 pela mochila e R$ 50,00 por cada uma das duas garrafas. A consulta retornou R$ 195,00. Se utilizasse o preço atual da mochila, de R$ 100,00, o total subiria para R$ 200,00 sem que o pedido tivesse mudado. Também conferi que o PostgreSQL rejeitou a quantidade zero e a referência a um cliente inexistente. Após os dois rollbacks, as contagens das cinco tabelas permaneceram iguais às da carga inicial.

## T2 — Distribuição e consistência

**Contribuição:** Execução dos perfis de distribuição de chaves e replicação e análise da visibilidade das escritas na réplica.  
**Arquivos relacionados:** `hashes.py` e `replica.py`.  
**Saídas locais:** `novas/hashes/` e `novas/replica/`.  
**Evidência analisada:** `evidencias/replica/20261220140917947751.txt` • IDs 2002 e 2003.

### Explicação da evidência

Comparei duas escritas do ensaio de referência para entender quando uma confirmação permite ler o dado na réplica. Com o modo síncrono `on`, o primário confirmou o registro 2002 enquanto a consulta na réplica ainda retornava vazia. O registro da alteração já estava gravado no disco remoto, mas sua aplicação estava pausada. Com `remote_apply`, a confirmação do registro 2003 continuava pendente após três segundos e terminou quando a aplicação foi retomada. A diferença explica por que uma consulta pode devolver dados antigos mesmo depois de uma gravação confirmada. A pausa controlada não simula uma interrupção da rede.

## T3 — Evolução, transações e recuperação

**Contribuição:** Execução dos testes de migração, dos seis cenários da Saga e da restauração por marcador. Análise da compensação após reinício.  
**Arquivos relacionados:** `migracao.py`, `saga.py` e `pitr.py`.  
**Saídas locais:** `novas/migracao/`, `novas/saga/` e `novas/pitr/`.  
**Evidência analisada:** `evidencias/saga/20261220141101266337.txt` • cenário S5, pedido 805.

### Explicação da evidência

No cenário S5 do ensaio de referência, o estoque começou com cinco unidades e caiu para quatro após a reserva. Com a rejeição do pagamento, o serviço devolveu a unidade. O orquestrador parou antes de registrar o cancelamento e, ao reiniciar, encontrou a compensação ainda pendente. A segunda chamada de liberação teve efeito zero porque a reserva já estava liberada. O pedido terminou cancelado, sem cobrança e com cinco unidades disponíveis. Esse resultado mostra como verificar o estado da reserva e reutilizar o identificador da operação evita que uma repetição indevida eleve o saldo para seis.
