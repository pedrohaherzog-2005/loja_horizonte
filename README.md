# Loja Horizonte | Persistência de Dados e Bancos Distribuídos

Este material de apoio resolve o caso dos quatro PDFs. Os enunciados indicam um kit docente separado, ausente nos anexos. Esta implementação independente usa Python e psycopg, permitidos no T1. Confirme a aceitação pelo professor ou adapte ao kit quando recebido. Não são necessárias APIs de pagamento, nuvem ou bancos adicionais.

Os testes em evidencias foram feitos pelo assistente em Linux, PostgreSQL 18.7 nativo, Python 3.12.16 e psycopg 3.2.12. Não representam execuções pessoais do grupo. Não havia Docker neste ambiente. A configuração Compose abaixo é uma opção de reprodução ainda sem teste no Docker Desktop. As versões e os caminhos reais constam dos logs. A imagem proposta usa Python 3 do Debian trixie e pode diferir do interpretador nativo.

## Windows 11 com Docker Desktop em modo Linux

Extraia o ZIP. Abra o PowerShell na pasta com compose.yaml, inicie o Docker Desktop e execute um bloco de cada vez. A imagem local é compartilhada pelos perfis. O laboratório não publica portas no host.

```powershell
docker version
docker compose version
New-Item -ItemType Directory -Force novas
docker compose --profile basico build basico
docker image inspect horizonte:18.7 --format '{{.Id}}' | Set-Content novas/imagem.txt
docker compose --profile basico run --rm basico
Get-Content (Get-ChildItem novas/basico/*.txt | Sort-Object LastWriteTime | Select-Object -Last 1).FullName
```

No Linux ou macOS com Docker, faça o mesmo em terminal substituindo New-Item por `mkdir -p novas`, Set-Content e o pipe anterior por `> novas/imagem.txt` e Get-Content por `cat novas/basico/*.txt`. A pasta novas precisa aceitar gravação pelo usuário postgres do contêiner. No Linux, se necessário, conceda permissão apenas nessa pasta ao UID indicado por `docker run --rm --entrypoint id horizonte:18.7 -u`.

Cada comando imprime o caminho do log. Procure ACEITE OK e encerramento do servidor. Se houver erro, preserve o arquivo completo, inclusive comando, hora, SO e versão. Não use dados pessoais. As instâncias novas recebem credenciais aleatórias e só escutam em loopback. Para repetir, rode o mesmo comando. Não use limpeza global do Docker. Arquivos CSV da distribuição são determinísticos e são regravados em novas/hashes. Copie a pasta antes de alterar o simulador.

## T1 • perfil basico

Leia relatorios/T1.pdf. E1 cria sql/01_schema.sql e 02_seed.sql e testa rejeições com rollback. E2–E3 executam 03_consultas.sql. E4 chama catalogo.py TRILHA com limites 80 120, 40 60, 200 300 e 90 10. O cliente precisa da conexão temporária criada pelo controlador. Para testar outra faixa, acrescente uma tupla de entrada e saída em basico.py e reconstrua a imagem. E5–E11 são análises no PDF. O log inicial e inicial.log preservam a tentativa com socket Unix indisponível. A execução posterior usa TCP.

## Reprodução nativa em Linux

Use usuário sem privilégios, Python 3.12, psycopg com binários 3.2.12, ferramentas PostgreSQL 18.7 no PATH e portas locais 55431–55433 livres. Instale com `python -m pip install "psycopg[binary]==3.2.12"` em ambiente virtual. Execute `python lab.py basico`. Para cada perfil adicional abaixo substitua basico pelo nome correspondente. Não use python -O, que desativa as verificações. O controlador inicia apenas instâncias próprias e as encerra ao terminar. Dados nativos ficam em diretórios temporários exclusivos indicados no log.

## Antes de entregar

Complete CONTRIBUICOES.md por integrante e etapa, revise os resultados, repita no ambiente da turma e anexe as saídas textuais próprias, sem volumes, segredos ou binários. O PDF T1 indica 09/10/2016, T2 e T3 indicam 09/10/2026 e o slide 65 usa D+4, D+9 e D+14. Confirme o calendário no AVA. O trabalho aceita pacote compactado. Não há exigência de vídeo em T3.

## T2 • distribuição e replicação

```powershell
docker compose --profile hashes run --rm hashes
docker compose --profile replica run --rm replica
Get-Content novas/hashes/metricas1.csv
Get-Content novas/replica/*.txt
```

E1 e E4 usam hashes.py. Os dois CSV de chaves devem coincidir, com mil destinos por configuração. E2 e E3 usam replica.py. As sessões do primário, da réplica e do administrador rodam no mesmo contêiner, com duas instâncias e diretórios separados. O cliente bloqueado usa uma thread independente. O log registra a configuração efetiva, a pausa, a consulta vazia, a retomada e a leitura final. O modo volta ao assíncrono. E4 e E5 e as duas falhas estão analisadas em relatorios/T2.pdf.

Se o COMMIT atingir o limite, não reenvie a escrita. A sessão administrativa deve executar SELECT pg_wal_replay_resume() na porta 55432 e a sessão de controle deve consultar SELECT * FROM evento_lab WHERE id=2003 na porta 55431, ou o ID original correspondente. O tratamento de exceções registra a consulta e o bloco finally solicita retomada. Confirme o resultado depois da retomada antes de qualquer reenvio. O laboratório não repete a escrita automaticamente. Para investigação interativa, use execução nativa com depurador antes de encerrar as instâncias. Uma nova execução cria outra massa e não resolve a incerteza da anterior.

## T3 • um perfil por vez

```powershell
docker compose --profile migracao run --rm migracao
docker compose --profile saga run --rm saga
docker compose --profile pitr run --rm pitr
Get-ChildItem novas -Recurse -Filter *.txt | Select-String 'ACEITE OK|MÉTRICA|RTO|Traceback'
```

- E1–E2 usam migracao.py e fases/. Em execução nativa inclua Java 21 e Flyway CLI 11.8.2 no PATH. O aviso de compatibilidade com PostgreSQL 18 foi preservado. Não invoque V3 isoladamente. A janela leva pelo menos 20 segundos. Confira divergência zero, 73 operações de cliente e histórico concluído.
- E3–E4 usam saga.py. S4 e S5 encerram subprocessos intencionalmente. Confira os seis resultados finais. E5 é o traço simulado em relatorios/T3.pdf.
- E6–E7 usam pitr.py. Em modo nativo reserve espaço para base e WAL no diretório de trabalho e ao menos 512 MB em /dev/shm. ACERVO e DESTINO podem apontar para diretórios existentes com espaço em dispositivos separados. Em Compose a origem usa a camada temporária do contêiner, o destino usa /dev/shm e a base com WAL permanece no volume acervo. Não use down -v. Cada teste cria subpastas exclusivas. Só o laboratório T3 exclui linhas da própria tabela descartável.
- Compare o CSV b375993b7f10, seu log de recuperação e o TXT 20261220141036292453 em evidencias/pitr. A primeira tentativa 34051263f5bd está preservada, com diagnóstico na página 5. Em nova execução os nomes e tempos mudam. Verifique a linha recovery stopping at restore point, origem vazia, destino com 1 e 2. Se faltar WAL necessário, preserve a tentativa e procure o segmento no acervo. Não considere uma mensagem de inicialização suficiente. E8 ocupa as últimas duas páginas.

## Histórico da entrega

As tags T1, T2 e T3 são pontos de consolidação após os ensaios. Não havia commit anterior fornecido pela turma. O código foi formatado após execução. Os arquivos de evidência permanecem originais. O ZIP inclui historico.bundle, fora do próprio histórico. Para abrir o repositório completo, execute na pasta extraída

```powershell
git clone ./historico.bundle ../loja-horizonte-git
git -C ../loja-horizonte-git log --oneline --decorate
git -C ../loja-horizonte-git tag
```

Para registrar o commit usado na sua reprodução execute `git rev-parse HEAD` na cópia clonada e guarde a saída junto às novas evidências. O ZIP já tem a versão T3 expandida. Os relatórios também estão em Markdown editável.

## Material utilizado

- Persistência de Dados e Bancos Distribuídos, slides da disciplina, especialmente 65–72.
- T1_Escolha_e_Modelagem.pdf, páginas 1–7.
- T2_Distribuicao_e_Consistencia.pdf, páginas 1–7.
- T3_Evolucao_Transacoes_e_Recuperacao.pdf, páginas 1–9.
