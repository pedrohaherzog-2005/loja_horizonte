from lab import *
from concurrent.futures import ThreadPoolExecutor


def main(root, folder):
    d = root / "standby"
    with db() as p:
        p.execute(
            "create table evento_lab(id int primary key,versao int not null check(versao>0),descricao text)"
        )
        backup(d, "-R")
        conf_file = d / "postgresql.auto.conf"
        with conf_file.open("a") as f:
            print(
                "primary_conninfo='host=127.0.0.1 port=55431 user=laboratorio application_name=standby1 password="
                + os.environ["PGPASSWORD"]
                + "'",
                file=f,
            )
        start(d, 55432)
        with db(55432, app="leitor") as r, db(55432, app="admin") as a, db(
            app="escritor"
        ) as w:

            def state():
                return one(a, "select pg_get_wal_replay_pause_state()")

            def sync(value):
                p.execute("alter system set synchronous_standby_names='" + value + "'")
                p.execute("select pg_reload_conf()")
                until(
                    lambda: one(w, "show synchronous_standby_names") == value
                    and one(
                        p,
                        "select exists(select from pg_stat_replication where application_name='standby1' and state='streaming' and sync_state=%s)",
                        ("sync" if value else "async",),
                    )
                )

            def read(c, i):
                q = "select id,versao from evento_lab where id=%s"
                rs = c.execute(q, (i,)).fetchall()
                print(utc(), c.info.port, q, i, rs)
                return rs

            for c in (p, w, r, a):
                print(
                    c.execute(
                        "select current_setting('application_name'),inet_server_port(),pg_is_in_recovery(),version()"
                    ).fetchone()
                )
                assert one(c, "select pg_is_in_recovery()") == (c in (r, a))
            sync("")
            p.execute("insert into evento_lab values(2000,7,'controle')")
            until(lambda: read(r, 2000))
            w.execute("set statement_timeout='30s'")
            try:
                for i, mode in [(2001, "on"), (2002, "on"), (2003, "remote_apply")]:
                    if i == 2002:
                        sync("FIRST 1 (standby1)")
                    w.execute("set synchronous_commit=" + mode)
                    print(
                        i,
                        repr(one(w, "show synchronous_standby_names")),
                        one(w, "show synchronous_commit"),
                        p.execute(
                            "select application_name,state,sync_state from pg_stat_replication"
                        ).fetchall(),
                    )
                    a.execute("select pg_wal_replay_pause()")
                    until(lambda: state() == "paused")
                    print(state(), "previsto ausente, espera só em 2003")

                    def write():
                        w.execute("begin")
                        w.execute(
                            "insert into evento_lab values(%s,%s,%s)",
                            (i, i - 1993, mode),
                        )
                        print("commit início", utc())
                        t = clock()
                        w.execute("commit")
                        print(
                            "commit fim", i, utc(), round((clock() - t) * 1000, 3), "ms"
                        )

                    with ThreadPoolExecutor(1) as pool:
                        job = pool.submit(write)
                        try:
                            if i == 2003:
                                sleep(3)
                                print("3s pendente", not job.done())
                                assert not job.done()
                            else:
                                job.result(29)
                            print(
                                p.execute(
                                    "select write_lsn,flush_lsn,replay_lsn from pg_stat_replication"
                                ).fetchone()
                            )
                            assert not read(r, i)
                        finally:
                            t = clock()
                            a.execute("select pg_wal_replay_resume()")
                        job.result(30)
                    until(lambda: read(r, i) == [(i, i - 1993)])
                    print("retomada ms", round((clock() - t) * 1000, 3), state())
                    assert read(p, i) == read(r, i)
            except Exception:
                print("resultado incerto, reconciliar", read(p, i))
                raise
            finally:
                a.execute("select pg_wal_replay_resume()")
                sync("")
                print("final", state(), repr(one(w, "show synchronous_standby_names")))
