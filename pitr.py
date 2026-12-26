from lab import *
import csv, shutil, uuid


def main(root, folder):
    ident = uuid.uuid4().hex[:12]
    mark = "lab_grupo_" + ident
    wal = (root / "wal").resolve()
    base = wal / "base"
    times = {}
    print(
        "E6",
        ident,
        mark,
        "previsto origem vazia, destino 1,2",
        time.get_clock_info("monotonic"),
    )
    with db() as c, (folder / (ident + ".csv")).open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["execucao_id", "operacao_id", "descricao", "utc_confirmacao", "resultado"]
        )

        def event(i, name):
            if i:
                c.execute(
                    "insert into registro_recuperacao values(%s,%s,clock_timestamp())",
                    (i, name),
                )
            else:
                c.execute("DELETE FROM registro_recuperacao")
            times[i] = clock()
            writer.writerow([ident, i, name, utc(), "CONFIRMADO"])
            f.flush()

        c.execute(
            "create table registro_recuperacao(id int primary key,descricao text,instante timestamptz)"
        )
        event(1, "BASE")
        print(one(c, "show archive_mode"), one(c, "show archive_command"))

        def rotate():
            target = one(c, "select pg_walfile_name(pg_switch_wal())")
            until(
                lambda: (wal / target).exists()
                and (wal / target).stat().st_size == 16777216
                and (
                    root / "origem/pg_wal/archive_status" / (target + ".done")
                ).exists()
            )
            print("arquivado", target, utc())

        rotate()
        print("backup início", base, utc())
        backup(base)
        print("fim", utc(), (base / "backup_label").read_text())
        run("pg_verifybackup", base)
        event(2, "ANTES_DO_MARCADOR")
        lsn = one(c, "select pg_create_restore_point(%s)", (mark,))
        print("marcador", mark, lsn, utc())
        event(3, "DEPOIS_DO_MARCADOR")
        event(0, "INCIDENTE")
        count = "select count(*) from registro_recuperacao"
        print("origem", one(c, count))
        assert one(c, count) == 0
        rotate()
        print("WAL", sorted(x.name for x in wal.iterdir()))
        dest = Path(tempfile.mkdtemp(dir=os.getenv("DESTINO", "/dev/shm"))) / "destino"
        print(
            "diretórios/dispositivos",
            [(str(x), x.stat().st_dev) for x in [root / "origem", wal, dest.parent]],
        )
        t1 = clock()
        shutil.copytree(base, dest)
        cfg = f"""archive_mode=off
restore_command='cp {wal}/%f %p'
recovery_target_name='{mark}'
recovery_target_action='promote'
primary_conninfo=''"""
        print(cfg)
        conf(dest, cfg)
        (dest / "recovery.signal").touch()
        t2 = clock()
        try:
            start(dest, 55433)
            with db(55433) as check:
                until(lambda: not one(check, "select pg_is_in_recovery()"))
        finally:
            log = (dest.parent / "destino.log").read_text()
            (folder / (ident + ".log")).write_text(log)
        t3 = clock()
        assert any(
            mark in line and "recovery stopping" in line for line in log.splitlines()
        )
        with db(55433) as r:
            assert not one(r, "select pg_is_in_recovery()")
            q = "select id,descricao from registro_recuperacao order by id"
            rows = r.execute(q).fetchall()
            print(q, rows, "destino", one(r, count), "origem", one(c, count))
            assert (
                rows == [(1, "BASE"), (2, "ANTES_DO_MARCADOR")] and one(c, count) == 0
            )
            t4 = clock()
        ids = {x[0] for x in rows}
        loss = times[0] - max(times[i] for i in ids)
        print(
            "E7 preparação, cópia/configuração, início/replay, validação (s)",
            t1 - times[0],
            t2 - t1,
            t3 - t2,
            t4 - t3,
        )
        print(
            "RTO",
            t4 - times[0],
            "<600?",
            t4 - times[0] < 600,
            "janela",
            loss,
            "<60?",
            loss < 60,
            "ausentes",
            set(times) - ids - {0},
        )
