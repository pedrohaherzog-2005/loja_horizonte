from lab import *


def main(root, folder):
    with db() as c:
        for i in range(2):
            counts = [
                one(c, "select count(*) from " + t)
                for t in "cliente produto estoque pedido item_pedido".split()
            ]
            print("E1 esperado 2 3 3 2 4, obtido", counts)
            assert counts == [2, 3, 3, 2, 4]
            if i:
                break
            for sql, state in [
                ("insert into item_pedido values(701,30,0,50)", "23514"),
                ("insert into pedido values(703,999,1,1)", "23503"),
            ]:
                print(sql, "esperado", state)
                try:
                    with c.transaction():
                        c.execute(sql)
                except pg.Error as e:
                    print("ROLLBACK", e.sqlstate, e.diag.constraint_name)
                    assert e.sqlstate == state
                else:
                    raise AssertionError
        for q, expected in zip(
            Path("sql/03_consultas.sql").read_text().split(";"),
            [[260, 195], [10], [30]],
        ):
            print(q, "esperado", expected)
            cur = c.execute(q)
            print(*(x.name for x in cur.description))
            rows = cur.fetchall()
            for r in rows:
                print(*r)
            assert [r[-1 if len(r) == 4 else 0] for r in rows] == expected
    for a, b, res in [
        (80, 120, "10 |"),
        (40, 60, "30 |"),
        (200, 300, "Sem resultados"),
        (90, 10, "Faixa inválida"),
    ]:
        cmd = [sys.executable, "catalogo.py", "TRILHA", str(a), str(b)]
        print("E4", cmd, "esperado", res)
        out = sp.run(cmd, text=True, capture_output=True)
        print(out.stdout, out.stderr)
        assert res in out.stdout + out.stderr and out.returncode == int(a > b)
