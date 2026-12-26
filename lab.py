from pathlib import Path
import os, sys, subprocess as sp, time, datetime as dt, secrets, tempfile, platform
import psycopg as pg
from time import monotonic as clock, sleep


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def db(port=55431, name="postgres", app="controle"):
    return pg.connect(
        port=port, dbname=name, application_name=app, autocommit=True, connect_timeout=4
    )


def one(c, q, p=None):
    return c.execute(q, p).fetchone()[0]


def until(test):
    start = clock()
    while not test():
        if clock() - start >= 30:
            raise TimeoutError("30s")
        sleep(0.1)


def run(*args):
    sp.run(list(map(str, args)), check=True)


def conf(d, s):
    with (d / "postgresql.conf").open("a") as f:
        print(s, file=f)


running = []


def start(d, port):
    conf(d, f"port={port}\nunix_socket_directories=''")
    log = d.parent / (d.name + ".log")
    try:
        run("pg_ctl", "-D", d, "-l", log, "-w", "start")
    finally:
        if (d / "postmaster.pid").exists():
            running.append(d)


def backup(d, *opts):
    run("pg_basebackup", "-D", d, "-X", "stream", "-c", "fast", *opts)


def setup(task):
    root = Path(tempfile.mkdtemp(prefix="horizonte_"))
    origin = root / "origem"
    pw = root / "chave"
    pw.write_text(secrets.token_hex(20))
    os.environ.update(
        PGUSER="laboratorio",
        PGPASSWORD=pw.read_text(),
        PGHOST="127.0.0.1",
        PGPORT="55431",
    )
    print(
        task,
        utc(),
        root,
        sys.version,
        platform.platform(),
        "psycopg",
        pg.__version__,
        os.getenv("IMAGEM", "nativo, sem imagem"),
    )
    run(
        "initdb",
        "-D",
        origin,
        "-U",
        "laboratorio",
        "--locale=C",
        "-E",
        "UTF8",
        "-A",
        "scram-sha-256",
        "--pwfile",
        pw,
    )
    pw.unlink()
    conf(
        origin, "listen_addresses='127.0.0.1'\nshared_buffers='32MB'\nio_method='sync'"
    )
    if task == "pitr":
        archive = Path(
            tempfile.mkdtemp(dir=os.getenv("ACERVO", "."), prefix="acervo_")
        ).resolve()
        (root / "wal").symlink_to(archive)
        print("acervo", archive)
        conf(
            origin,
            f"archive_mode=on\narchive_command='test ! -f {root}/wal/%f && cp %p {root}/wal/%f'",
        )
    start(origin, 55431)
    with db() as c:
        print(one(c, "select version()"))
        if task in ("basico", "migracao"):
            for s in ("01_schema", "02_seed"):
                c.execute(Path("sql/" + s + ".sql").read_text())
    return root


if __name__ == "__main__":
    sys.modules["lab"] = sys.modules[__name__]
    sys.stdout.reconfigure(line_buffering=True)
    task = sys.argv[1]
    assert task in ["basico", "replica", "migracao", "saga", "pitr", "hashes"]
    folder = Path(os.getenv("OUT", "novas")) / task
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / (dt.datetime.now().strftime("%Y%m%d%H%M%S%f") + ".txt")
    print(log, flush=True)
    f = log.open("x")
    os.dup2(f.fileno(), 1)
    os.dup2(f.fileno(), 2)
    try:
        root = setup(task) if task != "hashes" else None
        __import__(task).main(root, folder)
        print("ACEITE OK", utc())
    finally:
        for d in reversed(running):
            sp.call(["pg_ctl", "-D", d, "-m", "fast", "stop"])
