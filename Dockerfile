FROM postgres:18.7-trixie
RUN apt-get update && apt-get install -y --no-install-recommends python3-venv openjdk-21-jre-headless ca-certificates curl && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir 'psycopg[binary]==3.2.12'
RUN curl -fsSL https://repo.maven.apache.org/maven2/org/flywaydb/flyway-commandline/11.8.2/flyway-commandline-11.8.2.tar.gz -o /tmp/fw.tar.gz && echo "b01677117b6be97e669314cc502da85bdce20b426bafc291738368ab980c8ca5  /tmp/fw.tar.gz" | sha256sum -c - && tar -xzf /tmp/fw.tar.gz -C /opt && rm /tmp/fw.tar.gz
ENV PATH=/opt/venv/bin:/opt/flyway-11.8.2:/usr/lib/postgresql/18/bin:$PATH PYTHONDONTWRITEBYTECODE=1 HOME=/var/lib/postgresql ACERVO=/acervo IMAGEM=horizonte:18.7
WORKDIR /opt/loja
COPY . .
RUN mkdir -p /acervo novas && chown postgres:postgres /acervo novas
USER postgres
ENTRYPOINT ["python","-u","lab.py"]
