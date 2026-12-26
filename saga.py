from lab import *


def abrir(k):
    return [db(name=s + k.lower()) for s in ("pedido", "estoque", "pago")]


def liberar(e, k):
    with e.transaction():
        n = e.execute(
            "update reserva set estado='LIBERADA' where op=%s and estado='ATIVA'", (k,)
        ).rowcount
        if n:
            e.execute("update saldo set qtd=qtd+1 where produto=10")
        else:
            assert one(e, "select estado from reserva where op=%s", (k,)) == "LIBERADA"
    print(k, "liberação, efeitos", n)


def retomar(k, parar=""):
    p, e, b = abrir(k)
    with p, e, b:

        def evento(s):
            p.execute("insert into evento(op,etapa) values(%s,%s)", (k, s))
            print(utc(), k, s)

        def salvar(s):
            with p.transaction():
                p.execute("update saga set estado=%s where op=%s", (s, k))
                evento(s)

        pedido, aprova, estado = p.execute(
            "update saga set tentativas=tentativas+1 where op=%s returning pedido,aprova,estado",
            (k,),
        ).fetchone()
        evento("retoma " + estado)
        while True:
            estado = one(p, "select estado from saga where op=%s", (k,))
            if estado == "PENDENTE":
                with e.transaction():
                    n = e.execute(
                        "insert into reserva values(%s,%s,10,1,'ATIVA') on conflict(op) do nothing",
                        (k, pedido),
                    ).rowcount
                    if (
                        n
                        and not e.execute(
                            "update saldo set qtd=qtd-1 where produto=10 and qtd>=1"
                        ).rowcount
                    ):
                        raise ValueError("Sem estoque")
                    assert (
                        one(e, "select estado from reserva where op=%s", (k,))
                        == "ATIVA"
                    )
                print("efeito reserva", n, "saldo", one(e, "select qtd from saldo"))
                if parar == "reserva":
                    sys.exit(44)
                salvar("RESERVADO")
            elif estado == "RESERVADO":
                with b.transaction():
                    b.execute(
                        "insert into pagamento values(%s,%s,%s) on conflict(op) do nothing",
                        (k, aprova, "lanc-" + k if aprova else None),
                    )
                    ok = one(b, "select aprovado from pagamento where op=%s", (k,))
                salvar("PAGAMENTO_CONFIRMADO" if ok else "COMPENSACAO_PENDENTE")
            elif estado == "PAGAMENTO_CONFIRMADO":
                salvar("CONFIRMADO")
            elif estado == "COMPENSACAO_PENDENTE":
                liberar(e, k)
                if parar == "liberacao":
                    sys.exit(45)
                salvar("CANCELADO")
            else:
                assert estado in ("CONFIRMADO", "CANCELADO")
                return


def main(root, folder):
    for i in range(1, 7):
        k = f"S{i}"
        ok = i in (1, 6)
        with db() as c:
            for s in ("pedido", "estoque", "pago"):
                c.execute("create database " + s + k.lower())
        p, e, b = abrir(k)
        with p, e, b:
            p.execute(
                """create table saga(op text primary key,pedido int unique,aprova boolean,estado text,tentativas int default 0);
            create table evento(id serial primary key,op text,etapa text,instante timestamptz default now())"""
            )
            p.execute(
                "insert into saga values(%s,%s,%s,'PENDENTE',0)", (k, 800 + i, ok)
            )
            e.execute(
                """create table saldo(produto int primary key,qtd int check(qtd>=0));insert into saldo values(10,5);
            create table reserva(op text primary key,pedido int unique,produto int,quantidade int,estado text)"""
            )
            b.execute(
                "create table pagamento(op text primary key,aprovado boolean,referencia text unique)"
            )
            cmd = [sys.executable, "-u", "saga.py", k]
            expected = (
                (4, "ATIVA", 1, "CONFIRMADO") if ok else (5, "LIBERADA", 0, "CANCELADO")
            )
            print(
                k, cmd, "inicial", one(e, "select qtd from saldo"), "esperado", expected
            )
            if i in (4, 5):
                assert sp.call(cmd + ["reserva" if i == 4 else "liberacao"]) == 40 + i
                print(
                    "interrupção",
                    p.execute("select * from saga").fetchall(),
                    e.execute("select * from reserva").fetchall(),
                )
            run(*cmd)
            if i == 3:
                for _ in range(2):
                    liberar(e, k)
            if i == 6:
                run(*cmd)
            result = (
                one(e, "select qtd from saldo"),
                one(e, "select estado from reserva"),
                one(b, "select count(referencia) from pagamento"),
                one(p, "select estado from saga"),
            )
            print(
                k,
                "final",
                result,
                p.execute("select * from saga").fetchall(),
                p.execute("select id,op,etapa from evento order by id").fetchall(),
            )
            assert result == expected and one(e, "select count(*) from reserva") == 1


if __name__ == "__main__":
    retomar(*sys.argv[1:])
