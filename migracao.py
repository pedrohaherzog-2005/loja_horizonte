from lab import *
from collections import defaultdict


def fly(final=False):
    os.environ["FLYWAY_PASSWORD"] = os.environ["PGPASSWORD"]
    run(
        "flyway",
        "-url=jdbc:postgresql://127.0.0.1:55431/postgres",
        "-user=laboratorio",
        "-baselineOnMigrate=true",
        "-locations=filesystem:fases/expandir"
        + (",filesystem:fases/contrair" if final else ""),
        "migrate",
    )


def main(root, folder):
    stats = defaultdict(list)

    def op(c, q, args=()):
        t = clock()
        ok = False
        try:
            rows = c.execute(q, args).fetchall()
            ok = True
            return rows
        finally:
            ms = (clock() - t) * 1000
            stats[phase].append((ok, ms))
            print(
                utc(),
                phase,
                c.info.get_parameters().get("application_name"),
                q,
                args,
                rows if ok else "erro",
                round(ms, 3),
            )

    def verify():
        n = one(
            c, "select count(*) from cliente where email is distinct from contato_email"
        )
        print("divergências esperadas 0, obtidas", n)
        assert n == 0

    def batch(c, again=False):
        with c.transaction():
            lo = one(c, "select ultimo from progresso for update")
            hi = one(
                c,
                "select max(id) from (select id from cliente where id>%s order by id limit 25)t",
                (lo,),
            )
            if not hi:
                return False
            sql = "update cliente set email=contato_email where id>%s and id<=%s and email is distinct from contato_email"
            n = c.execute(sql, (lo, hi)).rowcount
            c.execute("update progresso set ultimo=%s", (hi,))
        print(
            "lote (início exclusivo, fim inclusivo]",
            lo,
            hi,
            "alteradas",
            n,
            "checkpoint",
            one(c, "select ultimo from progresso"),
        )
        if again:
            k = c.execute(sql, (lo, hi)).rowcount
            print("repetição", k)
            assert not k
        return True

    with db() as c:
        phase = "inicial"
        read = "select id,contato_email from cliente where id in (18,42,55) order by id"
        write = (
            "update cliente set contato_email=%s where id=42 returning contato_email"
        )
        with db(app="v1") as old:
            op(old, read)
            op(old, write, ("ana.v1@exemplo.test",))
            c.execute(
                "insert into cliente select i,'Teste '||i,'t'||i||'@exemplo.test' from generate_series(1,200) i where i not in (18,42,55)"
            )
            phase = "expansão"
            fly()
            op(old, write, ("ana.nova@exemplo.test",))
            op(
                old,
                "insert into cliente values(55,'Teste',NULL) returning id,contato_email,email",
            )
            print(c.execute("select * from cliente where id in (42,55)").fetchall())
            assert one(c, "select count(*) from cliente") == 200
            phase = "backfill"
            compat = "select id,coalesce(email,contato_email) from cliente where id in (18,42,55) order by id"
            with db(app="v2c") as new:
                for n in range(8):
                    with db(app="job") as job:
                        assert batch(job, n == 2)
                    op(old if n % 2 == 0 else new, write, (f"c{n}@exemplo.test",))
                    assert op(old, read) == op(new, compat)
                    if n == 1:
                        print(
                            "job encerrado após dois lotes, nova sessão lê checkpoint"
                        )
                verify()
                op(old, write, (None,))
                verify()
                op(new, write, ("ok@exemplo.test",))
                verify()
        with db(app="v2c") as new:
            for j in range(2):
                phase = "janela" + str(j + 1)
                for n in range(10):
                    value = f"janela{j}{n}@exemplo.test"
                    op(new, write, (value,))
                    assert op(new, "select email from cliente where id=42") == [
                        (value,)
                    ]
                    sleep(1)
                if not j:
                    phase = "retorno"
                    with db(app="v1") as old:
                        op(old, read)
        verify()
        t = clock()
        print("entrada suspensa; operações sequenciais concluídas")
        assert not one(
            c,
            "select count(*) from pg_stat_activity where application_name in ('v1','v2c','job')",
        )
        assert one(c, "select ultimo from progresso") == 200
        phase = "final"
        with db(app="v2final") as final:
            print("v2 final selecionado, escrita bloqueada até remover trigger")
            fly(True)
            print("pausa de controle s", clock() - t)
            op(
                final,
                "update cliente set email='final@exemplo.test' where id=42 returning email",
            )
            assert op(final, "select email from cliente where id=42") == [
                ("final@exemplo.test",)
            ]
            assert not one(
                c,
                "select count(*) from information_schema.columns where table_name='cliente' and column_name='contato_email'",
            )
            print(
                c.execute(
                    "select version,description,success from flyway_schema_history order by installed_rank"
                ).fetchall()
            )
        for k, v in stats.items():
            ok = sum(a for a, b in v)
            print(
                "MÉTRICA",
                k,
                len(v),
                ok,
                len(v) - ok,
                round(max(b for a, b in v), 3),
                "ms",
            )
